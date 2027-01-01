/**
 * AXIS Plugin RPC Contract — typed methods for cross-component communication.
 */

import { defineRpc } from "@opencode/plugin/rpc"
import { z } from "zod"

export const AxisRpc = defineRpc({
  id: "axis",

  methods: {
    handoff: {
      input: z.object({
        from: z.string(),
        to: z.string(),
        task: z.string(),
        priority: z.enum(["P0", "P1", "P2", "P3"]).default("P2"),
      }),
      output: z.object({
        status: z.string(),
        handoff_id: z.string().optional(),
      }),
    },

    audit: {
      input: z.object({
        type: z.string(),
        department: z.string(),
        action: z.string(),
        details: z.record(z.any()).optional(),
      }),
      output: z.object({
        status: z.string(),
      }),
    },

    status: {
      input: z.object({}),
      output: z.object({
        health: z.any(),
        queue: z.any(),
        timestamp: z.string(),
      }),
    },

    memoryRead: {
      input: z.object({
        file: z.enum(["session-log", "learnt", "ceo-memory", "mission"]),
      }),
      output: z.object({
        file: z.string(),
        content: z.string(),
      }),
    },

    memoryWrite: {
      input: z.object({
        file: z.enum(["session-log", "learnt"]),
        content: z.string(),
      }),
      output: z.object({
        status: z.string(),
      }),
    },
  },

  events: {
    handoffCreated: z.object({
      from: z.string(),
      to: z.string(),
      task: z.string(),
      priority: z.string(),
    }),
    auditLogged: z.object({
      type: z.string(),
      department: z.string(),
      action: z.string(),
    }),
    sessionClosed: z.object({
      session_id: z.string(),
      agent: z.string(),
      model: z.string(),
    }),
  },
})
