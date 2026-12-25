---
name: yi-wen-shen-yue
description: 小说翻译流程专用；用户针对小说项目说"审阅译文"、"检查小说翻译"、"小说翻译质检"时触发，批量三向比对检测编造、篡改、删减问题并自动修复（Pi 原生完整独立版）。
metadata:
  version: 3.0.0-pi
---

# 译文审阅系统 - 调度层（Pi 原生完整独立版）

> **📌 Pi 工作流专用权威实体**（`{{WORKSPACE_ROOT}}/.pi/skills/yi-wen-shen-yue/`）。

---

## ⚠️ Worker 用后即弃铁律（One-Shot Ephemeral Worker）

- 每个分段（Segment/Part）的三向比对检测（`shenyue-jiance`）和问题重译（`shenyue-chongyi`），**必须各自通过内置 `subagent` 工具发起一次全新的独立子进程调用**。
- 严禁让同一个 `pi-trans-reviewer` 或 `pi-trans-writer` 实例跨分段连续检测或连续重译！

---

## 内置 Subagent Profile 与模型固化映射

| 阶段 | 下属 Worker Skill | 绑定 Subagent (`agent`) | `#1` 主选 → `#2` 自动互备 | `#3` 显式兜底 |
|---|---|---|---|---|
| **阶段1：三向比对检测** | [`shenyue-jiance`](../shenyue-jiance/SKILL.md) | [`pi-trans-reviewer`](../../agents/pi-trans-reviewer.md) | `{{PI_REVIEWER_MODEL}}` → `{{PI_REVIEWER_FALLBACK_MODEL}}` (`medium`) | `{{PI_REVIEWER_EXPLICIT_FALLBACK}}` (`medium`) |
| **阶段3：问题段落重译** | [`shenyue-chongyi`](../shenyue-chongyi/SKILL.md) | [`pi-trans-writer`](../../agents/pi-trans-writer.md) | `{{PI_WRITER_MODEL}}` → `{{PI_WRITER_FALLBACK_MODEL}}` (`medium`) | `{{PI_WRITER_EXPLICIT_FALLBACK}}` (`low`) |

---

## 核心流程与问题分级

```
阶段1: 批量三向检测（每批 4~5 个分段通过 subagent tasks 并发拉起 pi-trans-reviewer，用后即弃）
    ↓
阶段2: 主进程自动分级决策（CRITICAL/MEDIUM 或 ≥3 LOW → 重译；≤2 LOW → 接受）
    ↓
阶段3: 自动重译修复（对需重译的每个分段各调用 1 次 subagent: pi-trans-writer 备份并修复，用后即弃）
```

| 级别 | 说明 | 决策 |
|------|------|------|
| CRITICAL | 发明/篡改/删减剧情 | 必须重译 |
| MEDIUM | 术语不一致、单句漏译 | 必须重译 |
| LOW | 细微翻译偏差 | ≤2个接受，≥3个重译 |

**不算问题**：主语补全、句式调整、修辞转换、语气优化

---

## 详细执行

⚠️ 执行前必读：
- [references/workflow.md](references/workflow.md) - 三阶段详细流程（纯 Pi `subagent` 调用）
- [references/problem-levels.md](references/problem-levels.md) - 问题分级标准与决策规则
