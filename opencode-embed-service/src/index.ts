/**
 * OpenCode Embed Service — embeds OpenCode in-process via @opencode/sdk
 *
 * Exposes an HTTP API that SoloCorp App (Python) can call.
 * Runs OpenCode in-memory (no network hop, no subprocess).
 *
 * Endpoints:
 *   POST /session          — create session
 *   POST /session/:id/prompt — send prompt
 *   GET  /session/:id/messages — get messages
 *   DELETE /session/:id     — delete session
 *   GET  /events           — SSE event stream
 *   GET  /health           — health check
 *   GET  /models           — list models
 *   GET  /agents           — list agents
 */

import { OpenCode } from "@opencode/sdk"
import { Plugin } from "@opencode/plugin"
import { Hono } from "hono"
import { serve } from "@hono/node-server"

const PORT = parseInt(process.env.OPENCODE_EMBED_PORT || "4097")
const AXIS_PLUGIN_PATH = process.env.AXIS_PLUGIN_PATH || "/data/projects/Lab-solocorp-os2.4/axis-opencode-plugin"

// Load AXIS plugin
let axisPlugin: any = null
try {
  const mod = await import(`${AXIS_PLUGIN_PATH}/src/index.ts`)
  axisPlugin = mod.default
  console.log("[embed] AXIS plugin loaded")
} catch (e) {
  console.warn("[embed] AXIS plugin not loaded:", e)
}

// Create embedded OpenCode host
console.log("[embed] Creating OpenCode host...")
const opencode = await OpenCode.create({
  plugins: axisPlugin ? [axisPlugin] : [],
})
console.log("[embed] OpenCode host created")

const app = new Hono()

// Health check
app.get("/health", (c) => {
  return c.json({ status: "ok", service: "opencode-embed", version: "0.1.0" })
})

// List models
app.get("/models", async (c) => {
  const models = await opencode.models.list()
  return c.json({ data: models })
})

// List agents
app.get("/agents", async (c) => {
  const agents = await opencode.agents.list()
  return c.json({ data: agents })
})

// Create session
app.post("/session", async (c) => {
  const body = await c.req.json().catch(() => ({}))
  const directory = body.location?.directory || body.directory || "/workspace"
  const session = await opencode.sessions.create({
    location: { directory },
  })
  return c.json({ data: { id: session.id, ...session } })
})

// Send prompt
app.post("/session/:id/prompt", async (c) => {
  const sessionId = c.req.param("id")
  const body = await c.req.json()
  const text = body.text || body.prompt || ""
  const model = body.model

  // Send prompt
  await opencode.sessions.prompt({
    sessionID: sessionId,
    text,
    ...(model ? { model } : {}),
  })

  // Wait for completion (poll messages)
  const deadline = Date.now() + 120000
  while (Date.now() < deadline) {
    await new Promise((r) => setTimeout(r, 1000))
    const messages = await opencode.sessions.messages({ sessionID: sessionId })
    const msgList = Array.isArray(messages) ? messages : messages?.data || []
    const lastAssistant = [...msgList].reverse().find((m: any) => m.type === "assistant" && m.finish)
    if (lastAssistant) {
      return c.json({ data: lastAssistant })
    }
  }
  return c.json({ error: "timeout" }, 408)
})

// Get messages
app.get("/session/:id/messages", async (c) => {
  const sessionId = c.req.param("id")
  const messages = await opencode.sessions.messages({ sessionID: sessionId })
  return c.json({ data: messages })
})

// Delete session
app.delete("/session/:id", async (c) => {
  const sessionId = c.req.param("id")
  await opencode.sessions.delete({ sessionID: sessionId })
  return c.json({ status: "deleted" })
})

// SSE events
app.get("/events", async (c) => {
  const stream = new ReadableStream({
    async start(controller) {
      const encoder = new TextEncoder()
      for await (const event of opencode.events.subscribe()) {
        controller.enqueue(encoder.encode(`data: ${JSON.stringify(event)}\n\n`))
      }
    },
  })
  return new Response(stream, {
    headers: {
      "Content-Type": "text/event-stream",
      "Cache-Control": "no-cache",
      "Connection": "keep-alive",
    },
  })
})

// Graceful shutdown
process.on("SIGINT", async () => {
  console.log("[embed] Shutting down...")
  await opencode.close()
  process.exit(0)
})

process.on("SIGTERM", async () => {
  console.log("[embed] Shutting down...")
  await opencode.close()
  process.exit(0)
})

serve({ fetch: app.fetch, port: PORT }, (info) => {
  console.log(`[embed] OpenCode Embed Service running on http://localhost:${info.port}`)
})
