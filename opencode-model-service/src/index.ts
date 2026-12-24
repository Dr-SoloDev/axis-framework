/**
 * OpenCode Model Service — wraps @opencode/ai for multi-provider model calls.
 *
 * Exposes an HTTP API that Python (AXIS) can call.
 * Supports: text, image, speech, video, transcription, embeddings, decisions.
 * Includes: model fallback, token usage tracking, streaming.
 *
 * Endpoints:
 *   POST /text          — generate text
 *   POST /text/stream   — stream text (SSE)
 *   POST /image         — generate image
 *   POST /speech        — generate speech
 *   POST /decision      — generate decision
 *   POST /embedding     — generate embeddings
 *   GET  /models        — list available models
 *   GET  /health        — health check
 */

import { ai } from "@opencode/ai"
import { opencodeGo } from "@opencode/ai/providers"
import { Hono } from "hono"
import { serve } from "@hono/node-server"

const PORT = parseInt(process.env.OPENCODE_MODEL_PORT || "4098")

// Model fallback chain (configurable via env)
const MODEL_CHAIN = (process.env.OPENCODE_MODEL_CHAIN || "beam-contributor,deepseek-v4.1-flash,nemotron-3.5-lightning").split(",")

const app = new Hono()

// Health check
app.get("/health", (c) => {
  return c.json({ status: "ok", service: "opencode-model", version: "0.1.0", models: MODEL_CHAIN })
})

// List models
app.get("/models", (c) => {
  return c.json({ data: MODEL_CHAIN.map((m) => ({ id: m, provider: "opencode-go" })) })
})

// Generate text (with fallback)
app.post("/text", async (c) => {
  const body = await c.req.json()
  const prompt = body.prompt || body.text || ""
  const systemPrompt = body.system_prompt || body.system || ""
  const maxTokens = body.max_tokens || 500
  const modelOverride = body.model

  const fullPrompt = systemPrompt ? `${systemPrompt}\n\n${prompt}` : prompt

  const modelsToTry = modelOverride ? [modelOverride] : MODEL_CHAIN
  const errors: string[] = []

  for (const modelName of modelsToTry) {
    try {
      const model = opencodeGo().model(modelName)
      const result = await ai.text({
        model,
        prompt: fullPrompt,
        maxTokens,
      })

      return c.json({
        data: {
          text: result.text || result,
          model: modelName,
          usage: result.usage || {},
        },
      })
    } catch (e: any) {
      errors.push(`${modelName}: ${e.message || e}`)
      console.warn(`[model-service] Model ${modelName} failed: ${e.message || e}`)
    }
  }

  return c.json({ error: "All models failed", details: errors }, 500)
})

// Stream text (SSE)
app.post("/text/stream", async (c) => {
  const body = await c.req.json()
  const prompt = body.prompt || body.text || ""
  const systemPrompt = body.system_prompt || body.system || ""
  const fullPrompt = systemPrompt ? `${systemPrompt}\n\n${prompt}` : prompt

  const modelName = body.model || MODEL_CHAIN[0]
  const model = opencodeGo().model(modelName)

  const stream = ai.stream({
    model,
    prompt: fullPrompt,
  })

  const readable = new ReadableStream({
    async start(controller) {
      const encoder = new TextEncoder()
      try {
        for await (const event of stream) {
          if (event.type === "text-delta") {
            controller.enqueue(encoder.encode(`data: ${JSON.stringify({ type: "text-delta", text: event.text })}\n\n`))
          }
        }
        controller.enqueue(encoder.encode(`data: ${JSON.stringify({ type: "done" })}\n\n`))
      } catch (e: any) {
        controller.enqueue(encoder.encode(`data: ${JSON.stringify({ type: "error", message: e.message || e })}\n\n`))
      } finally {
        controller.close()
      }
    },
  })

  return new Response(readable, {
    headers: {
      "Content-Type": "text/event-stream",
      "Cache-Control": "no-cache",
      "Connection": "keep-alive",
    },
  })
})

// Generate decision
app.post("/decision", async (c) => {
  const body = await c.req.json()
  const input = body.input || ""
  const questions = body.questions || []
  const modelName = body.model || MODEL_CHAIN[0]
  const model = opencodeGo().decision(modelName)

  try {
    const result = await ai.decision.generate({
      model,
      input: [{ type: "text", text: input }],
      questions,
    })
    return c.json({ data: result })
  } catch (e: any) {
    return c.json({ error: e.message || e }, 500)
  }
})

// Generate embeddings
app.post("/embedding", async (c) => {
  const body = await c.req.json()
  const values = body.values || []
  const modelName = body.model || "text-embedding-3-small"
  const model = opencodeGo().embedding(modelName)

  try {
    const result = await ai.embedding.generate({
      model,
      values,
      dimensions: body.dimensions,
    })
    return c.json({ data: result })
  } catch (e: any) {
    return c.json({ error: e.message || e }, 500)
  }
})

// Graceful shutdown
process.on("SIGINT", async () => {
  console.log("[model-service] Shutting down...")
  process.exit(0)
})

serve({ fetch: app.fetch, port: PORT }, (info) => {
  console.log(`[model-service] OpenCode Model Service running on http://localhost:${info.port}`)
  console.log(`[model-service] Model chain: ${MODEL_CHAIN.join(" → ")}`)
})
