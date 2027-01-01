# cto-workflow-mcp — 独立 CTO 工作流 MCP 服务器

[English](README.md) · [ไทย](README.th.md) · **中文**

> 结构 > 模型 · **没有证据，不部署** · fail-closed（失败即关闭）

一个轻量 MCP 服务器（stdio），为任何编码/技术 agent 提供 CTO 工作流：
交接契约 → 确认 → 证据 → 关卡（gate）。不调用 LLM，不联网，
不收集遥测。仅一个依赖（`mcp`）+ Python 标准库。

**状态：** P1 脚手架（D1 设计：`docs/plans/CTO-MCP-STANDALONE-v0.1.md`，位于源码仓库）。

## 快速开始

```bash
# 1) 配置（必需 — 不会静默采用默认值）
cp cto.config.example.json cto.config.json   # 按你的仓库修改 suites / gates
export CTO_MCP_CONFIG=$PWD/cto.config.json

# 2) 运行（stdio）
python -m cto_mcp.server
```

MCP 客户端配置示例：

```json
{
  "mcpServers": {
    "cto-mcp": {
      "command": "python",
      "args": ["-m", "cto_mcp.server"],
      "env": {"CTO_MCP_CONFIG": "/path/to/cto.config.json"}
    }
  }
}
```

## 工具

| 工具 | 用途 |
|:--|:--|
| `handoff_validate(handoff)` | 校验交接契约（必填字段、验收标准、截止时间、优先级）。不通过则不写入任何状态。 |
| `handoff_confirm(handoff_id, status, by, note?)` | `acknowledged` \| `need_clarify` \| `rejected` — 仅限已校验的交接。 |
| `handoff_get(task_id)` | 读取某个交接/任务的账本时间线。 |
| `evidence_record(task_id, status, suite_id?, note?, artifact_paths?)` | 记录证据；对产物计算哈希；证据文件按内容寻址。 |
| `artifact_register(path, project_id?)` | 对 root 内真实文件计算哈希并登记。 |
| `test_run(suite_id, project_id?, task_id?)` | 运行白名单内的 pytest 套件（真实退出码 + 证据）。 |
| `gate_check(task_id)` | 按配置规则 + 证据哈希判定 → `PASS` \| `BLOCKED`。 |
| `cto_playbook(kind)` | 返回手册文本（`cto_soul`、`routing_matrix`、`checklist_review`、`checklist_release`、`team/<slug>`）。 |
| `cto_health()` | 实测健康状态：配置、存储可写、账本链、套件。 |

## 工作流

```
handoff_validate ──ok──▶ handoff_confirm(acknowledged) ──▶ evidence_record / test_run / artifact_register
        │ no (violations)                                   │
        └─▶ violations only (no state)                      ▼
                                                     gate_check ── PASS ─▶ done
                                                          └─ BLOCKED ─▶ fix → new evidence → gate_check again
```

- `BLOCKED` 是终态，直到出现新的证据为止 — **没有 override 工具**。
- 每次工具调用都会向 `<storage>/ledger.jsonl` 追加一行 `tool_call`
  （哈希链：`prev` = 上一行的 sha；`sha` = 该行的 sha）。

## 安全性

- **路径限制** — 所有路径必须解析在 `root` 之内（拒绝 `..`、绝对路径、符号链接逃逸）。
- **套件白名单** — `test_run` 只接受配置中的 suite id；不接受任意路径。
- **无 shell** — subprocess 使用 argv，带超时与输出上限。
- **Fail-closed** — 配置损坏/缺失、未知套件、非法状态、文件不存在 → 明确报错，绝不"算通过"。
- **服务器内部无网络 / 无 LLM / 无遥测**。

## 目录结构

```
cto_mcp/
  config.py      # cto.config.json 加载器（fail-closed）
  paths.py       # 路径限制
  ledger.py      # 仅追加的哈希链 JSONL
  context.py     # Ctx = config + storage + ledger
  recorder.py    # 每次调用记录一行 tool_call
  tools/         # handoff.py · evidence.py · testrunner.py · gate.py · playbook.py
  prompts/       # 通用 5 层 SOUL、路由矩阵、检查清单、8 个团队角色
  server.py      # MCPServer（9 个工具）
```
