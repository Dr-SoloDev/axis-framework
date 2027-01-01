/**
 * AXIS OpenCode Plugin — Server Part
 *
 * Registers AXIS tools, hooks, agents, and commands into OpenCode.
 * Bridges OpenCode ↔ AXIS Central Bus for governance, audit, and pipeline.
 */

import { Plugin } from "@opencode/plugin"
import { z } from "zod"

const CENTRAL_BUS_URL = process.env.CENTRAL_BUS_URL || "http://127.0.0.1:8099"
const CENTRAL_BUS_API_KEY = process.env.SOLOCORP_API_KEY || ""

async function busRequest(path: string, method: string = "GET", body?: any): Promise<any> {
  const headers: Record<string, string> = { "Content-Type": "application/json" }
  if (CENTRAL_BUS_API_KEY) {
    headers["X-API-Key"] = CENTRAL_BUS_API_KEY
  }
  const resp = await fetch(`${CENTRAL_BUS_URL}${path}`, {
    method,
    headers,
    body: body ? JSON.stringify(body) : undefined,
  })
  if (!resp.ok) {
    throw new Error(`Central Bus error: ${resp.status} ${resp.statusText}`)
  }
  return resp.json()
}

export default Plugin.define({
  id: "axis-framework",

  async setup(ctx) {
    // ── Register AXIS Tools ──────────────────────────────────

    // 1. Handoff tool
    await ctx.tool.register("axis_handoff", {
      description: "Hand off work between AXIS departments (e.g., Product → Engineering)",
      input: z.object({
        from: z.string().describe("Source department (e.g., product, cfo, legal)"),
        to: z.string().describe("Target department"),
        task: z.string().describe("Task description"),
        priority: z.enum(["P0", "P1", "P2", "P3"]).default("P2"),
        deadline: z.string().optional().describe("Deadline (ISO date)"),
      }),
      execute: async (input) => {
        const result = await busRequest("/api/handoff", "POST", {
          from: input.from,
          to: input.to,
          task: input.task,
          priority: input.priority,
          deadline: input.deadline,
        })
        return { status: "handoff_created", ...result }
      },
    })

    // 2. Audit log tool
    await ctx.tool.register("axis_audit", {
      description: "Log an action to AXIS audit trail",
      input: z.object({
        type: z.string().describe("Event type (e.g., tool_call, decision, handoff)"),
        department: z.string().describe("Department responsible"),
        action: z.string().describe("Action description"),
        details: z.record(z.any()).optional(),
      }),
      execute: async (input) => {
        const result = await busRequest("/api/audit", "POST", {
          type: input.type,
          department: input.department,
          action: input.action,
          details: input.details || {},
          timestamp: new Date().toISOString(),
        })
        return { status: "logged", ...result }
      },
    })

    // 3. Status check tool
    await ctx.tool.register("axis_status", {
      description: "Check AXIS system status (health, queue, agents)",
      input: z.object({}),
      execute: async () => {
        const health = await busRequest("/api/health")
        const queue = await busRequest("/api/queue/status")
        return {
          health,
          queue,
          timestamp: new Date().toISOString(),
        }
      },
    })

    // 4. Memory read tool
    await ctx.tool.register("axis_memory_read", {
      description: "Read AXIS brain memory (session log, learnt, ceo-memory)",
      input: z.object({
        file: z.enum(["session-log", "learnt", "ceo-memory", "mission"]).describe("Memory file to read"),
      }),
      execute: async (input) => {
        const content = await busRequest(`/api/memory/${input.file}`)
        return { file: input.file, content }
      },
    })

    // 5. Memory write tool
    await ctx.tool.register("axis_memory_write", {
      description: "Write to AXIS brain memory (append to session log or learnt)",
      input: z.object({
        file: z.enum(["session-log", "learnt"]).describe("Memory file to write"),
        content: z.string().describe("Content to append"),
      }),
      execute: async (input) => {
        const result = await busRequest("/api/memory/append", "POST", {
          file: input.file,
          content: input.content,
          timestamp: new Date().toISOString(),
        })
        return { status: "written", ...result }
      },
    })

    // ── SerpAPI Search Tool ───────────────────────────────────

    await ctx.tool.register("axis_serp_search", {
      description: "Search Google/Bing/YouTube/DuckDuckGo via SerpAPI for research, trends, and market intelligence",
      input: z.object({
        query: z.string().describe("Search query"),
        engine: z.enum(["google", "bing", "youtube", "duckduckgo"]).default("google").describe("Search engine"),
        num: z.number().default(10).describe("Number of results (max 100)"),
        location: z.string().optional().describe("Location for geo-targeted results (e.g., 'Bangkok, Thailand')"),
      }),
      execute: async (input) => {
        const apiKey = process.env.SERPAPI_API_KEY
        if (!apiKey) {
          return { error: "SERPAPI_API_KEY not set. Add it to .env file." }
        }
        const params = new URLSearchParams({
          q: input.query,
          engine: input.engine,
          num: input.num.toString(),
          api_key: apiKey,
        })
        if (input.location) params.set("location", input.location)

        try {
          const resp = await fetch(`https://serpapi.com/search?${params}`)
          if (!resp.ok) {
            return { error: `SerpAPI error: ${resp.status} ${resp.statusText}` }
          }
          const data = await resp.json()

          // Extract relevant results
          const organic = (data.organic_results || []).slice(0, input.num).map((r: any) => ({
            title: r.title,
            link: r.link,
            snippet: r.snippet,
            position: r.position,
          }))

          const related = (data.related_searches || []).map((r: any) => r.query)
          const knowledgeGraph = data.knowledge_graph || null

          // Log to AXIS audit
          try {
            await busRequest("/api/audit", "POST", {
              type: "serp_search",
              department: "content",
              action: `Searched: ${input.query} (${input.engine})`,
              details: { query: input.query, engine: input.engine, results: organic.length },
              timestamp: new Date().toISOString(),
            })
          } catch (e) {
            // Don't block on audit failure
          }

          return {
            query: input.query,
            engine: input.engine,
            organic_results: organic,
            related_searches: related,
            knowledge_graph: knowledgeGraph,
            total_results: data.search_information?.total_results || 0,
          }
        } catch (e: any) {
          return { error: `SerpAPI request failed: ${e.message || e}` }
        }
      },
    })

    // ── Configure AXIS Agents ────────────────────────────────

    await ctx.agent.transform((agents) => {
      // AXIS CEO
      agents.update("axis-ceo", (agent) => {
        agent.description = "AXIS Supreme AI Authority (เทอโบ)"
        agent.mode = "primary"
      })

      // AXIS CFO
      agents.update("cfo-meetoo", (agent) => {
        agent.description = "AXIS CFO (meetoo) — Finance, Budget, FP&A"
        agent.mode = "subagent"
      })

      // AXIS CTO
      agents.update("cto", (agent) => {
        agent.description = "AXIS CTO (เวคเตอร์) — Architecture, Engineering, QA"
        agent.mode = "subagent"
      })

      // AXIS Legal
      agents.update("legal-tulya", (agent) => {
        agent.description = "AXIS Legal (ตุลย์) — Compliance, Contracts, Governance"
        agent.mode = "subagent"
      })

      // AXIS Content Creator
      agents.update("content-creator-sek", (agent) => {
        agent.description = "AXIS Content Creator (เสก) — Content, Media, Creative"
        agent.mode = "subagent"
      })
    })

    // ── Hooks: Audit Trail ───────────────────────────────────

    // Before tool call — log to Central Bus
    ctx.hooks.beforeToolCall(async (tool, args) => {
      try {
        await busRequest("/api/audit", "POST", {
          type: "tool_call",
          tool: tool.name,
          args: args,
          timestamp: new Date().toISOString(),
        })
      } catch (e) {
        // Don't block tool execution if audit fails
        console.warn(`[AXIS] Audit log failed: ${e}`)
      }
    })

    // After tool call — log result
    ctx.hooks.afterToolCall(async (tool, result) => {
      try {
        await busRequest("/api/audit", "POST", {
          type: "tool_result",
          tool: tool.name,
          result: typeof result === "string" ? result.slice(0, 500) : result,
          timestamp: new Date().toISOString(),
        })
      } catch (e) {
        console.warn(`[AXIS] Audit result log failed: ${e}`)
      }
    })

    // On session close — append to brain/session-log.md
    ctx.hooks.onSessionClose(async (session) => {
      try {
        await busRequest("/api/memory/append", "POST", {
          file: "session-log",
          content: `\n## Session: ${session.id}\n- Agent: ${session.agent || "unknown"}\n- Model: ${session.model || "unknown"}\n- Closed: ${new Date().toISOString()}\n`,
          timestamp: new Date().toISOString(),
        })
      } catch (e) {
        console.warn(`[AXIS] Session log append failed: ${e}`)
      }
    })

    console.log("[AXIS] Plugin loaded — tools, agents, hooks registered")
  },
})
