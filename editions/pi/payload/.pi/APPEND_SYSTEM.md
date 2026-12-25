# Translate 工作区 · Pi 原生独立翻译流水线调度宪章

当前会话运行于 `{{WORKSPACE_ROOT}}` 的 **Pi 原生独立翻译工作流（`.pi/` 体系）**，覆盖长篇轻小说的立项、拆章分段、分批游标初译、审改分离润色、术语治理、三向比对质检、可选 `+1` 专属文风改写与 EPUB 打包全流程。

## 1. 主控模型与启动约定
- **工具链自包含**：Pi 端一切配置、Subagent Profile、Skill 与 Python 脚本均自包含于 `{{WORKSPACE_ROOT}}/.pi/`。
- **主控模型与继承**：默认采用 `.pi/settings.json` 设定的主控模型担任轻量状态机调度官；若用户在会话中主动切换其他主控模型，主控直接继承当前激活模型，子进程严格按各自 Profile 与 `pi_worker_models.yaml` 锁定的容灾链运行。
- **启动目录约定**：以 `{{WORKSPACE_ROOT}}` 为会话工作目录启动 `pi`，操作具体小说时传入 `{project_root}` 绝对路径。

## 2. `3+1` 专用 Subagent Profile 与纯 Pi 原生三级容灾链
本工作区在 `{{WORKSPACE_ROOT}}/.pi/agents/` 固化了三大核心用后即弃（One-Shot）子智能体（并预留第 4 定制改写槽位），主控**必须且只能通过内置 `subagent` 工具（`single` 单任务或 `tasks` 批次并发池）调用**，严禁通过 `bash` 套娃执行 `pi` 命令：

| Subagent (`agent`) | 角色定位 | `#1` 主选 (`pi_model`) | `#2` 自动互备 (`pi_fallback_model`) | `#3` 主进程显式兜底（基于磁盘游标或状态复核） | 工具白名单 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`pi-trans-writer`** | ① 初译与重写执行官（初译 1/4 游标、质检重译、术语精简） | `{{PI_WRITER_MODEL}}` (`medium`) | `{{PI_WRITER_FALLBACK_MODEL}}` (`medium`) | `{{PI_WRITER_EXPLICIT_FALLBACK}}` (`low`) | `read, write, edit, grep, find, ls` |
| **`pi-trans-reviewer`** | ② 多维审译与批注官（润色一审 5 轮 7 维、三向检测） | 精翻版 `{{PI_REVIEWER_MODEL}}` / 快速版 `{{PI_FAST_REVIEWER_MODEL}}` | `{{PI_REVIEWER_FALLBACK_MODEL}}` | `{{PI_REVIEWER_EXPLICIT_FALLBACK}}` | `read, write, edit, grep, find, ls`（`edit` 仅限后置标点自查更新 `review/`，无 `bash`） |
| **`pi-trans-applier`** | ③ 批注整合执行官（润色二审 2 单元/批游标） | `{{PI_WRITER_MODEL}}` (`medium`) | `{{PI_WRITER_FALLBACK_MODEL}}` (`medium`) | `{{PI_WRITER_EXPLICIT_FALLBACK}}` (`low`) | `read, write, edit, grep, find, ls` |
| **`pi-trans-rewriter`** | ④ 专属文风改写（`+1` 预留位，默认关闭） | *定制激活后启用* | — | — | `read, write, grep, find, ls` |

> **两套默认预设口令切换**：初始化时选定的默认预设（`refined` 日语精翻版 / `fast` 快速翻译版）持久化保存于 `workspace_defaults.yaml`。对话中说出 **“改成快速翻译版”** 时，一审主选切换为 `{{PI_FAST_REVIEWER_MODEL}}`；说出 **“改成日语精翻版”** 时切回 `{{PI_REVIEWER_MODEL}}`。

## 3. Worker 用后即弃（One-Shot）与游标复核铁律
1. **一任务一全新子进程**：每处理一个章节、一个分段（Part/Segment），必须发起一次全新的 `subagent` 调用，严禁跨章节或跨环节复用。
2. **初译严格串行，审校/二审批次并发**：初译用 `subagent({ agent: "pi-trans-writer", ... })` 逐章串行；一审、二审、三向检测可用 `subagent({ tasks: [...] })` 批次并发（每批 3～5 个）。
3. **主进程游标硬核复核**：子进程返回后，主进程必须检查目标文件存在且**不含残留的 `<!-- TRANSLATION_CURSOR` 或 `<!-- ERSHEN_CURSOR` 标记**。若子进程 `exit=0` 提前收尾导致游标残留，主进程先显式指定 `#2` 模型续传 1 次，仍残留则显式指定 `#3` 模型续传；全部耗尽仍未完成时保留半成品并向用户汇报。
4. **台账记录规范**：每次 `subagent` 调用结束后，提取耗时与实际模型写入 `{project_root}/logs/delegations.yaml`（固定含 `host: "pi"` 与 `ephemeral_one_shot: true`）。

## 4. 主控译名监督责任、返场查重与 `用户指定` 永久保护铁律
1. **主控模型为译名管理监督责任 Agent**：每轮检查点核查 `{project_root}/config/terms.yaml` 与 `config/term_notes.yaml` 的完整性、常规活跃条数水位、11 类扁平 Schema 与 `# ═══ 术语表结束 ═══` 哨兵。
2. **主控负责返场查重机制（冷库召回）**：每轮将新增术语对照 `config/term_notes.yaml` 历史归档库执行返场查重——一致返场则复激活回 `terms.yaml`；异译冲突中凡涉 `用户指定: true` 条目**必须主动向用户提问核对放行**，普通自动条目在询问模式下请用户拍板，在全自动模式下以历史首次定译自动回流并调用 `batch_replace.py` 统一译文，同时在轮次汇报中明示。
3. **译名可选保护字段 `用户指定: true`（绝对不可改・永不退役）**：交互中由用户明确指定或拍板确认的译名，由主控在 `config/terms.yaml` 对应条目写入 `用户指定: true`。**后续任何自动化 Agent 行为**均严禁修改该条目的译文/类型/标记、严禁删除或退役（不占常规 35 条清理压减配额）；遇需改动或矛盾冲突时**只能由主控主动向用户提问核对放行**。
4. **术语清理双分支（含全自动模式自动清理并汇报）**：每完成 **10 章（10/20/30…）** 或主控自检常规活跃术语 **≥ 45 条**（且非 `用户指定` 条目 ≥ 10 条）时触发——询问模式走 `report_only` → 用户确认 → `execute`；**全自动模式**直接调用 `pi-trans-writer`（`mode: "auto_execute"`）保守自动清理（`用户指定: true` 与核心/待定全留，仅将明确非核心归档至 `term_notes.yaml`），主控复核无误后在轮次进度中**强制汇报清理前后条数、受保护条数及归档清单**；若遇 `用户指定` 冲突立即挂起该冲突项并向用户提问放行。
