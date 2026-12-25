---
name: fanyi-xiaoshuo
description: 用户说"翻译小说"、"长篇翻译"、"初始化翻译项目"、"继续翻译"、"术语替换"时触发；长篇小说翻译工作流主入口（Pi 原生完整独立版）。
---

# 长篇小说翻译系统 - 调度层（Pi 原生完整独立版）

> **📌 Pi 工作流专用权威实体**（`{{WORKSPACE_ROOT}}/.pi/skills/fanyi-xiaoshuo/`）。
> 本体系100% 通过 Pi 内置 `subagent` 工具调用 `.pi/agents/` 下的 3 个职能级 Profile（`pi-trans-writer` / `pi-trans-reviewer` / `pi-trans-applier`）。
> 全部 Python 脚本自包含于本 skill 的 `scripts/`（含 `init_project.py`、`prepare_source.py`、`segment_analyzer.py`、`batch_replace.py`、`merge_output.py`、`rollback.py`、`external_api_check.py`）。

采用 **主进程轻量状态机调度 + Pi 原生 Subagent Profile（用后即弃）+ 内部三级容灾** 架构。

---

## ⚠️ 三大核心铁律（必读，最高优先级）

### 铁律一：Worker 用后即弃（One-Shot Ephemeral Worker，零例外）
- ✅ **一任务一全新实例**：每翻译一个章节（或分段 Part）、每审阅一个章节、每整合一个章节，**必须通过内置 `subagent` 工具发起一次全新的子进程调用**（严禁套娃调用 `bash pi`）。
- ❌ **严禁跨章/跨环节复用 Worker**：任何 Worker 实例（`pi-trans-writer` / `pi-trans-reviewer` / `pi-trans-applier`）一旦完成单章/单段任务并返回单行确认，立即销毁弃用。
- 💡 **初译「询问模式」子进程不中断规范**：即使处于「询问模式」，`pi-trans-writer` 遇到存疑专有术语时**也绝不中途暂停返回**，而是先采用最优暂译完成本章全文落盘与术语录入，并在单行返回确认末尾附加 `| ?待确认: 原文={术语}(暂译:{译法A} / 备选:{译法B})`；由主进程事后向用户确认，确认拍板后由主进程为该条目写入 `用户指定: true`，若用户选择备选译法则调用 `batch_replace.py` 批量替换。

### 铁律二：初译严格单章串行，一审/二审批次并发
- 初译阶段（`fanyi-xiaoshuo-worker`）因后章依赖前章追加的 `config/terms.yaml` 及前章译文末尾 200 字，**必须使用 `subagent({ agent: "pi-trans-writer", ... })` 按章严格串行推进**。
- 每完成 3 章初译后，使用 `subagent({ tasks: [...] })` 并行拉起 3 个全新 `pi-trans-reviewer` 完成一审，再并行拉起 3 个全新 `pi-trans-applier` 完成二审。

### 铁律三：主控译名监督责任、返场查重与 `用户指定: true` 保护
- **主控总责**：主对话兼任**译名管理监督责任 Agent**，每轮检查点负责审计 `terms.yaml` 条数与合法性、对照 `term_notes.yaml` 冷归档库执行**返场查重**（一致则复激活回 `terms.yaml`，异译冲突按模式处理）。
- **`用户指定: true` 永久锁定**：凡在交互中由用户明确指定/拍板的译名，主控标注 `用户指定: true`；后续任何自动化 Agent **严禁改动、严禁退役**；遇需变更或矛盾冲突时**只能主动向用户提问核对放行**。
- **双分支术语清理**：每 10 章或常规活跃术语 ≥ 45 条触发——询问模式走「报告 → 确认 → 执行」，**全自动模式走「`auto_execute` 保守自动清理并向用户汇报」**。

---

## 内置 Subagent Profile、分批 `edit` 落盘与纯 Pi 三级容灾矩阵

本体系已在 `{{WORKSPACE_ROOT}}/.pi/agents/` 固化定义 3 个内置 Subagent Profile，默认映射见 [`assets/default_worker_models.yaml`](assets/default_worker_models.yaml)：

| 任务类型 | 绑定 Subagent (`agent`) | 分批 `edit` 落盘粒度与游标 | 纯 Pi 内部三级容灾链路（均基于磁盘游标断点续传） | 规则权威源 (`SKILL.md`) |
|---|---|---|---|---|
| **章节初译** | [`pi-trans-writer`](../../agents/pi-trans-writer.md) | **当章/分片字数的 1/4 为一批（共 4 批）**<br>首轮 `write` 建档 + 后续 3 轮 `edit` 推进 `<!-- TRANSLATION_CURSOR -->`，完工移除游标 | **#1** `{{PI_WRITER_MODEL}}` (`medium`)<br>**#2** `{{PI_WRITER_FALLBACK_MODEL}}` (`medium`，进程异常时扩展自动互备；`exit=0` 残留游标时主进程显式传 `model` 续传)<br>**#3** 异构兜底 `{{PI_WRITER_EXPLICIT_FALLBACK}}` <br>→ *再失败则中止任务并回报用户* | `fanyi-xiaoshuo-worker/SKILL.md` |
| **术语清理** | [`pi-trans-writer`](../../agents/pi-trans-writer.md) | `edit` / `write` 精简 `terms.yaml` | 主 `{{PI_WRITER_MODEL}}` → 备 `{{PI_WRITER_FALLBACK_MODEL}}` | `term-cleanup/SKILL.md` |
| **润色一审** | [`pi-trans-reviewer`](../../agents/pi-trans-reviewer.md) | `write` 输出审查报告（**零自我阉割**） | **#1** `{{PI_REVIEWER_MODEL}}` (`medium`)<br>**#2** `{{PI_REVIEWER_FALLBACK_MODEL}}` (`medium`，7 渠道顺序池)<br>**#3** 第三级兜底 `{{PI_REVIEWER_EXPLICIT_FALLBACK}}` (`medium`)<br>→ *再失败则中止任务并回报用户* | `runse-yishen/SKILL.md` |
| **润色二审** | [`pi-trans-applier`](../../agents/pi-trans-applier.md) | **2 个问题单元为一批（不限字数）**<br>首轮拷贝原译文建底本 + 每 2 个一审问题单元调用 `edit` 多块替换并更新 `<!-- ERSHEN_CURSOR -->`，完工移除游标 | **#1** `{{PI_WRITER_MODEL}}` (`medium`)<br>**#2** `{{PI_WRITER_FALLBACK_MODEL}}` (`medium`，断点续传)<br>**#3** 异构兜底 `{{PI_WRITER_EXPLICIT_FALLBACK}}` <br>→ *再失败则中止任务并回报用户* | `runse-ershen/SKILL.md` |

> **模型覆盖规则**：默认直接使用上述固化配置与三级容灾链路，无需每次阻塞询问；仅当用户明确说出「让我选模型」或修改了 `{项目}/config/pi_worker_models.yaml` 时按自定义配置执行。

---

## 架构与工作流概览

```
主对话（Pi 轻量状态机调度 + 译名管理监督责任 Agent）
    │
    ├─→ 阶段一：项目初始化（init_project.py 生成共享台账目录与 config/pi_worker_models.yaml）
    ├─→ 阶段 1.5：超长章节分段分析（segment_analyzer.py，可选）
    │
    ├─→ 阶段二：三章一轮循环
    │     ├─ 1. 逐章串行初译（每章 subagent 单调 pi-trans-writer，共 3 次独立调用）
    │     ├─ 2. 批量并行一审（subagent tasks 并发调 3 个 pi-trans-reviewer）
    │     ├─ 3. 批量并行二审（subagent tasks 并发调 3 个 pi-trans-applier）
    │     └─ 4. 批次检查点（游标清零 + 主控译名监督与返场查重 + 核验用户指定锁定）+ 更新 progress.yaml / delegations.yaml
    │
    ├─→ 阶段 2.6：术语自检与清理（每 10 章或常规活跃术语 ≥ 45 条触发：询问模式提议确认 / 全自动模式 auto_execute 自动清理并汇报）
    └─→ 阶段三：后处理合并（merge_output.py）或打包 EPUB（runse-to-epub）

────── 以下为独立后置子系统，不自动触发 ──────
    └─→ 可选阶段四（`+1`）：当已通过 `novel-translate-setup` 启用专属文风改写时，调用 `pi-trans-rewriter` 输出至 `final/`
```

**⚠️ 执行前必读**：[references/workflow.md](references/workflow.md) - 详细执行步骤

---

## 主对话职责与 `logs/delegations.yaml` 规范

- **主对话**：仅负责初始化、调用 `subagent` 派发全新一次性子智能体、复核磁盘游标状态、担任**译名管理监督责任 Agent**（每轮返场查重、守护 `用户指定: true` 标记与触发双分支术语清理）、更新 `config/progress.yaml` / `config/summary.yaml` 与 `logs/delegations.yaml`，不亲自读取章节长原文或执行翻译。
- **子进程分配记录（`{项目路径}/logs/delegations.yaml`）**：
  每次子进程完成后，根据返回的 `<!-- subagent-meta {...} -->` 追加记录：
  ```yaml
    - id: "pi-{timestamp_or_step}"
      host: "pi"
      chapter: {章节号}
      segment_id: "{segment_base}"
      task_type: translate  # translate | pass1 | pass2 | term_cleanup
      agent_profile: "pi-trans-writer"  # pi-trans-writer | pi-trans-reviewer | pi-trans-applier
      ephemeral_one_shot: true
      status: completed     # completed | failed | stopped
      model: "{{PI_WRITER_MODEL}}:medium"
      fallback_used: false
      started_at: "YYYY-MM-DD HH:MM"
      completed_at: "YYYY-MM-DD HH:MM"
      result: "单行确认或错误摘要"
  ```

---

## References

- [workflow.md](references/workflow.md) - 完整工作流步骤（纯 Pi `subagent` 规范）
- [formats.md](references/formats.md) - 文件格式规范
- [troubleshooting.md](references/troubleshooting.md) - 常见问题排查
- [assets/default_worker_models.yaml](assets/default_worker_models.yaml) - Pi 内置 Agent Profile 与模型配置模板
- [../runse-to-epub/SKILL.md](../runse-to-epub/SKILL.md) - 润色/改写终稿一键打包 EPUB
