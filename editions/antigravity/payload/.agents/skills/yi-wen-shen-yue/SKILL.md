---
name: yi-wen-shen-yue
description: 小说翻译流程专用；用户针对小说项目说"审阅译文"、"检查小说翻译"、"小说翻译质检"时触发，批量三向比对检测编造、篡改、删减问题并自动修复（Antigravity 无兜底精简版）。
metadata:
  version: 3.0.0-agy
---

# 译文审阅系统 - 调度层（Antigravity 常规无兜底版）

> **📌 Antigravity 常规子集专用实体**（`{{WORKSPACE_ROOT}}/.agents/skills/yi-wen-shen-yue/`）。

---

## ⚠️ Worker 用后即弃铁律（One-Shot Ephemeral Worker）

- 每个分段（Segment/Part）的三向比对检测（`shenyue-jiance`）和问题重译（`shenyue-chongyi`），**必须各自发起一次全新的原生 `invoke_subagent` 独立会话**（零继承主对话历史），单次任务返回后禁止复用。

---

## 内置 Subagent Profile 与精确模型预设（支持口令切换）

| 阶段 | 下属 Worker Skill | 绑定 Subagent (`TypeName`) | 日语精翻版（默认 `refined`） | 快速翻译版（`fast`） |
|---|---|---|---|---|
| **阶段1：三向比对检测** | [`shenyue-jiance`](../shenyue-jiance/SKILL.md) | [`agy-trans-reviewer`](../../agents/agy-trans-reviewer.md) | `Gemini Carbon (Medium)` | `Gemini Neon (High)` |
| **阶段3：问题段落重译** | [`shenyue-chongyi`](../shenyue-chongyi/SKILL.md) | [`agy-trans-writer`](../../agents/agy-trans-writer.md) | `Gemini Helium (High)`（可选 `Gemini Hydrogen (High)`） | `Gemini Helium (High)`（可选 `Gemini Hydrogen (High)`） |

> **🔀 预设切换识别规则**：沿用 `config/agy_worker_models.yaml` 中的 `active_preset`（默认 `refined`）。当用户说出 **“改成快速翻译版” / “切换快速翻译版” / “用快速翻译版”** 时切换为 `fast`（检测切为 `"Gemini Neon (High)"`）；说出 **“改成日语精翻版” / “切回精翻版”** 时切回 `refined`（`"Gemini Carbon (Medium)"`）。

---

## 核心流程与问题分级

| 级别 | 说明 | 决策 |
|------|------|------|
| CRITICAL | 发明/篡改/删减剧情 | 必须重译 |
| MEDIUM | 术语不一致、单句漏译 | 必须重译 |
| LOW | 细微翻译偏差 | ≤2个接受，≥3个重译 |

**不算问题**：主语补全、句式调整、修辞转换、语气优化

⚠️ 执行前必读：
- [references/workflow.md](references/workflow.md) - 三阶段详细流程
- [references/problem-levels.md](references/problem-levels.md) - 问题分级标准与决策规则
