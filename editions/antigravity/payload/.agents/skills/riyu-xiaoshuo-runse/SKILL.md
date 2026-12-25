---
name: riyu-xiaoshuo-runse
description: 用户说"润色"、"日语润色"、"优化翻译"时触发；对已翻译中文译文进行全文可读性重写，审改分离架构（Antigravity 无兜底精简版）。
---

# 日语小说润色流程 - 调度层（Antigravity 常规无兜底版）

> **📌 Antigravity 常规子集专用实体**（`{{WORKSPACE_ROOT}}/.agents/skills/riyu-xiaoshuo-runse/`）。
> 通过原生 `invoke_subagent` **精确指定模型 ID** 挂载 `.agents/agents/` 下的 `agy-trans-reviewer`（一审：日语精翻版 `Gemini Carbon (Medium)` / 快速翻译版 `Gemini Neon (High)`）与 `agy-trans-applier`（二审：`Gemini Helium (Medium)`），单通道一次性写入，不设重试与外部兜底。
> *注：早期流程中面向特种文风 / R18 的隐藏改写角色（+1 预留槽位，面向特种文风与个人专属文风定制）已解耦至 `.pi/` 独立工作流，当前 Antigravity 标准版仅预留栏位、不做定义、不进入流程。*

---

## ⚠️ 核心运行铁律：Worker 用后即弃（One-Shot Ephemeral Worker）

- ✅ **一分段一全新实例**：每个待润色分段（Segment/Part）的一审（`runse-yishen`）和二审（`runse-ershen`），**必须各自发起一次全新的 `invoke_subagent` 独立会话**（零继承主对话历史）。
- ❌ **严禁跨分段/跨轮次复用 Worker**：一审固定使用 `agy-trans-reviewer`，二审固定使用 `agy-trans-applier`；单次任务完成后严禁 `send_message` 复用；若遇异常直接中止汇报用户。

---

## 内置 Subagent Profile 与精确模型预设（支持口令切换）

| 润色环节 | 下属 Worker Skill | 绑定 Subagent (`TypeName`) | 日语精翻版（默认 `refined`） | 快速翻译版（`fast`） | 写入方式 |
|---|---|---|---|---|---|
| **② 一审（5轮7维度审译）** | [`runse-yishen`](../runse-yishen/SKILL.md) | [`agy-trans-reviewer`](../../agents/agy-trans-reviewer.md) | `Gemini Carbon (Medium)` | `Gemini Neon (High)` | `write_file` 一次性输出报告至 `review/` |
| **③ 二审（按标注整合改写）** | [`runse-ershen`](../runse-ershen/SKILL.md) | [`agy-trans-applier`](../../agents/agy-trans-applier.md) | `Gemini Helium (Medium)` | `Gemini Helium (Medium)` | `write_file` 一次性输出完整修订稿至 `polished/` |
| **④ 隐藏改写（+1 预留位）** | *未定义（默认未激活·可定制）* | *未定义* | *不进入流程* | *不进入流程* | *默认关闭；可通过引导定制激活或切换 Pi 版本* |

> **🔀 预设切换识别规则**：当用户说出 **“改成快速翻译版” / “切换快速翻译版” / “用快速翻译版” / “快速版”** 时，将 `config/agy_worker_models.yaml` 的 `active_preset` 切为 `fast`，一审 `Model` 精确切为 `"Gemini Neon (High)"`；说出 **“改成日语精翻版” / “切回精翻版”** 时切回 `refined`（`"Gemini Carbon (Medium)"`）。

---

## 架构设计

```
主进程（轻量调度，独立于一审模型，按 active_preset 精确派发）：
├── 扫描待处理文件列表 (对比 output/ 与 polished/，筛出尚未生成 *_polished.md 的分段)，按每批 3~5 个分段切批
├── 第一批一审：并行发起 N 个 invoke_subagent（agy-trans-reviewer, Model: 精翻版 "Gemini Carbon (Medium)" / 快速版 "Gemini Neon (High)"）写入 review/
├── 第一批二审：等本批一审全部完成后，并行发起 N 个 invoke_subagent（agy-trans-applier, Model: "Gemini Helium (Medium)"）一次性写入 polished/
└── 检查输出文件存在性 + 更新 logs/delegations.yaml → 进入下一批
```

**⚠️ 执行前必读**：[references/workflow.md](references/workflow.md) - 详细执行步骤

---

## References

- [workflow.md](references/workflow.md) - 完整工作流步骤
- [formats.md](references/formats.md) - 文件格式规范
- [common_issues.md](references/common_issues.md) - 常见问题与标注类型
- [prompts.md](references/prompts.md) - 风格适配与错误日志模板
- [assets/default_worker_models.yaml](assets/default_worker_models.yaml) - 子进程模型配置模板
