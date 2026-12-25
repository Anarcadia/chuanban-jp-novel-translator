---
name: fanyi-xiaoshuo
description: 用户说"翻译小说"、"长篇翻译"、"初始化翻译项目"、"继续翻译"、"术语替换"时触发；常规长篇小说翻译工作流主入口（Antigravity 无兜底精简版）。
---

# 长篇小说翻译系统 - 调度层（Antigravity 常规无兜底版）

> **📌 Antigravity 常规子集专用实体**（`{{WORKSPACE_ROOT}}/.agents/skills/fanyi-xiaoshuo/`）。
> 本流程采用 **`3+1` 架构**：3 个标准流程角色（初翻 `agy-trans-writer` / 一审 `agy-trans-reviewer` / 二审 `agy-trans-applier`）+ 1 个**隐藏改写角色预留槽位**（面向特种文风与 R18 场景，默认关闭不进入流程；可通过 novel-translate-setup 提供原文与改写样本定制激活，高敏/多级容灾场景建议使用 Pi 版本）。
> 统一通过原生 `invoke_subagent` **精确指定模型 ID**（内置「日语精翻版」默认与「快速翻译版」两套预设，不再依赖主会话 `inherit` 绑定），单通道一次性写入、无重试与外部兜底。
> 全部 Python 脚本自包含于本 skill 的 `scripts/`。

---

## ⚠️ 三大核心铁律

### 铁律一：Worker 用后即弃（One-Shot Ephemeral Worker，零例外）
- ✅ **一任务一全新实例**：每翻译一个章节（或分段 Part）、每审阅一个章节、每整合一个章节，**必须发起一次全新的 `invoke_subagent` 独立会话**（零继承主对话历史）。
- ❌ **严禁跨章/跨环节复用 Worker**：单次任务返回后禁止再向其 `send_message` 复用（批次结束后可按需 `manage_subagents(Action="kill")` 清理）。若遇到异常或安全拦截，**不重试、不硬磨、不调外部兜底**，直接中止并如实汇报用户。
- 💡 **初译「询问模式」子进程不中断规范**：`agy-trans-writer` 遇到存疑专有术语时先采用最优暂译一次性写完本章并追加术语，在单行返回末尾附加 `| ?待确认: 原文={术语}(暂译:{译法A} / 备选:{译法B})`；由主进程事后向用户确认，确认后主进程为该条目打上 `用户指定: true` 并按需用 `batch_replace.py` 批量替换。

### 铁律二：初译严格单章串行，一审/二审并行
- 初译阶段（`fanyi-xiaoshuo-worker`）按章严格串行推进，确保 `config/terms.yaml` 与前章末尾 200 字上下文连续。
- 每完成 3 章初译后，并行发起 3 个 `invoke_subagent`（`agy-trans-reviewer`）完成一审，再并行发起 3 个 `invoke_subagent`（`agy-trans-applier`）完成二审。

### 铁律三：主控译名监督责任、返场查重与 `用户指定: true` 保护
- **主控总责**：主对话兼任**译名管理监督责任 Agent**，每轮检查点负责审计 `terms.yaml` 条数与合法性、对照 `term_notes.yaml` 冷归档库执行**返场查重**（一致则复激活回 `terms.yaml`，异译冲突按模式处理）。
- **`用户指定: true` 永久锁定**：凡在交互中由用户明确指定/拍板的译名，主控标注 `用户指定: true`；后续任何自动化 Agent **严禁改动、严禁退役**；遇需变更或矛盾冲突时**只能主动向用户提问核对放行**。
- **双分支术语清理**：每 10 章或常规活跃术语 ≥ 45 条触发——询问模式走「报告 → 确认 → 执行」，**全自动模式走「`auto_execute` 保守自动清理并向用户汇报」**。

---

## `3+1` Subagent Profile 与精确模型预设（支持口令切换）

### 两套模型预设模板（原生 `invoke_subagent` 精确 `Model` ID）

| 预设名称 | 预设 ID | ① 初翻 / 重译 / 清理<br>(`agy-trans-writer`) | ② 一审（审核）<br>(`agy-trans-reviewer`) | ③ 二审（应用改动）<br>(`agy-trans-applier`) | ④ 隐藏改写角色（+1 预留位） |
|---|---|---|---|---|---|
| **日语精翻版（默认）** | `refined` | `Gemini Helium (High)`<br>（可选：`Gemini Hydrogen (High)`） | `Gemini Carbon (Medium)` | `Gemini Helium (Medium)` | 预留不做定义 / 不进入流程<br>（特种文风/专属文风定制位；默认关闭，可通过 novel-translate-setup 定制激活或使用 Pi 版本） |
| **快速翻译版** | `fast` | `Gemini Helium (High)`<br>（可选：`Gemini Hydrogen (High)`） | `Gemini Neon (High)` | `Gemini Helium (Medium)` | 预留不做定义 / 不进入流程<br>（特种文风/专属文风定制位；默认关闭，可通过 novel-translate-setup 定制激活或使用 Pi 版本） |

> **🔀 预设切换识别规则**：
> - **默认**：未指定时读取 `{项目}/config/agy_worker_models.yaml` 中的 `active_preset`（缺失则默认 `refined` 日语精翻版）。
> - **切至快速翻译版**：用户说出 **“改成快速翻译版” / “切换快速翻译版” / “用快速翻译版” / “快速翻译版” / “快速版”** 时，立即将 `active_preset` 切为 `fast`（同步更新 `agy_worker_models.yaml`），并把后续 `invoke_subagent` 的 `Model` 精确切为：`writer`=`"Gemini Helium (High)"`（可选 `"Gemini Hydrogen (High)"`）、`reviewer`=`"Gemini Neon (High)"`、`applier`=`"Gemini Helium (Medium)"`。
> - **切回日语精翻版**：用户说出 **“改成日语精翻版” / “切回精翻版” / “日语精翻版” / “精翻版”** 时切回 `refined`（`reviewer` 恢复 `"Gemini Carbon (Medium)"`）。
> - **初翻可选 Hydrogen**：在两个预设下，用户说出 **“初翻用 Hydrogen”** 时将 `agy-trans-writer` 精确切换为 `"Gemini Hydrogen (High)"`。

### 环节与写入方式映射

| 任务类型 | 绑定 Subagent (`TypeName`) | 精确 `Model`（精翻版 / 快速版） | 写入方式 | 规则权威源 (`SKILL.md`) |
|---|---|---|---|---|
| **① 章节初译** | [`agy-trans-writer`](../../agents/agy-trans-writer.md) | 双模式统一 `Gemini Helium (High)`（均可选 `Gemini Hydrogen (High)`） | `write_file` 一次性完整写入 `output/` + `edit_file` 追加 `terms.yaml` | `fanyi-xiaoshuo-worker/SKILL.md` |
| **① 术语清理** | [`agy-trans-writer`](../../agents/agy-trans-writer.md) | 双模式统一 `Gemini Helium (High)`（均可选 `Gemini Hydrogen (High)`） | `edit_file` / `write_file` 精简 `terms.yaml` | `term-cleanup/SKILL.md` |
| **② 润色一审** | [`agy-trans-reviewer`](../../agents/agy-trans-reviewer.md) | `Gemini Carbon (Medium)` / `Gemini Neon (High)` | `write_file` 一次性输出 5 轮 7 维报告至 `review/` | `runse-yishen/SKILL.md` |
| **③ 润色二审** | [`agy-trans-applier`](../../agents/agy-trans-applier.md) | `Gemini Helium (Medium)` / `Gemini Helium (Medium)` | `write_file` 一次性完整写入修订版至 `polished/` | `runse-ershen/SKILL.md` |
| **④ 隐藏改写（预留）** | *未定义（解耦至 Pi）* | *不进入当前流程* | *仅预留架构栏位（默认关闭，可通过引导提取个人文风后开启）* | *custom-style-rewriter/SKILL.md（定制激活后生效）* |

---

## 架构与工作流概览

```
主对话（轻量状态机调度 + 译名管理监督责任 Agent）
    │
    ├─→ 阶段一：项目初始化（init_project.py 生成目录与 config/agy_worker_models.yaml）
    ├─→ 阶段 1.5：超长章节分段分析（segment_analyzer.py，可选）
    │
    ├─→ 阶段二：三章一轮循环
    │     ├─ 1. 逐章串行初译（每章拉起 1 个全新 agy-trans-writer，一次性写入）
    │     ├─ 2. 批量并行一审（3 章同时拉起 3 个全新 agy-trans-reviewer）
    │     ├─ 3. 批量并行二审（3 章同时拉起 3 个全新 agy-trans-applier，一次性写入）
    │     └─ 4. 批次检查点：主控译名监督与返场查重（对照 term_notes.yaml）+ 核验用户指定锁定 + 更新 progress.yaml / delegations.yaml
    │
    ├─→ 阶段 2.6：术语自检与清理（每 10 章或常规活跃术语 ≥ 45 条触发：询问模式提议确认 / 全自动模式 auto_execute 自动清理并汇报）
    └─→ 阶段三：后处理合并（merge_output.py）或打包 EPUB（runse-to-epub）
```

**⚠️ 执行前必读**：[references/workflow.md](references/workflow.md) - 详细执行步骤

---

## 主对话职责与 `logs/delegations.yaml` 规范

每次子进程完成后，更新 `{项目路径}/logs/delegations.yaml`：
```yaml
  - id: "{task_id}"
    host: "antigravity"
    chapter: {章节号}
    segment_id: "{segment_base}"
    task_type: translate  # translate | pass1 | pass2 | term_cleanup
    agent_profile: "agy-trans-writer"  # agy-trans-writer | agy-trans-reviewer | agy-trans-applier
    ephemeral_one_shot: true
    runner: "invoke_subagent"
    preset: "refined"     # refined（日语精翻版） | fast（快速翻译版）
    status: completed     # running | completed | failed
    model: "Gemini Helium (High)"  # 记录实际传入 invoke_subagent 的精确模型 ID
    started_at: "YYYY-MM-DD HH:MM"
    completed_at: "YYYY-MM-DD HH:MM"
    result: "单行确认或错误摘要"
```

---

## References

- [workflow.md](references/workflow.md) - 完整工作流步骤
- [formats.md](references/formats.md) - 文件格式规范
- [troubleshooting.md](references/troubleshooting.md) - 常见问题排查
- [assets/default_worker_models.yaml](assets/default_worker_models.yaml) - 内置 Agent Profile 配置模板
- [../runse-to-epub/SKILL.md](../runse-to-epub/SKILL.md) - 润色终稿一键打包 EPUB
