/**
 * AXIS Plugin TUI Part — Terminal UI additions.
 */

import { Plugin } from "@opencode/plugin/tui"

export default Plugin.define({
  id: "axis-tui",

  async setup(ctx) {
    // Register AXIS slash commands
    ctx.command.register("axis-status", {
      description: "Show AXIS system status",
      execute: async () => {
        const result = await ctx.rpc("axis", "status", {})
        ctx.toast.show(`AXIS: ${JSON.stringify(result)}`)
      },
    })

    ctx.command.register("axis-handoff", {
      description: "Create an AXIS handoff: /axis-handoff <from> <to> <task>",
      execute: async (args) => {
        const parts = args.split(" ")
        if (parts.length < 3) {
          ctx.toast.show("Usage: /axis-handoff <from> <to> <task>")
          return
        }
        const [from, to, ...taskParts] = parts
        const task = taskParts.join(" ")
        const result = await ctx.rpc("axis", "handoff", { from, to, task, priority: "P2" })
        ctx.toast.show(`Handoff created: ${from} → ${to}`)
      },
    })

    console.log("[AXIS TUI] Plugin loaded")
  },
})
