# Translate 工作区 · Antigravity 常规翻译子集调度规程

当前规则适用于 **Antigravity** 环境下的 `{{WORKSPACE_ROOT}}` 常规轻小说翻译工作流（`.agents/` 体系）。

## 1. 职能定位与物理隔离原则
- **轻量无兜底常规子集（`3+1` 架构）**：Antigravity 标准版专司无敏感内容审查风险的常规轻小说翻译（初翻 → 一审审核 → 二审应用改动）、术语精简、三向比对质检与 EPUB 打包，**不设**多轮重试或外部 Pi 兜底机制。
- **+1 隐藏改写角色预留位（已解耦至 Pi）**：早期流程中的第 4 环节隐藏改写角色（专为特种文风与 R18 场景设计，面向特种文风或个人专属笔触定制；默认不做定义、不进入流程，可通过安装引导提供对照样本提取定制，高敏多级容灾场景建议使用 Pi 版本）**仅在本标准版中预留架构栏位与说明，当前版本不做具体 Profile 定义、不进入标准版执行流程**。若涉及特种文风、成人高敏内容改写或需要多级容灾，直接提示用户切换至本工作区的 Pi 独立工作流（`.pi/` 体系）处理。
- **过程与工具零共用**：Antigravity 端仅使用 `.agents/agents/` 与 `.agents/skills/` 下的专属 Profile、Skill 与脚本，**严禁读取、调用或引用 `.pi/` 目录及 `pi` CLI**。仅小说项目目录 `<书名>/` 下的原文、译稿与工作台账作为共享成果读写。

## 2. `3+1` 环节 Subagent Profile 与精确模型预设模板

主调度进程统一通过原生 **`invoke_subagent`** 工具派发 `.agents/agents/` 下的三大专属 Subagent（不再依赖主会话 `inherit` 绑定，亦不再经由外部 `agy` CLI 拉起子进程）。每次 `invoke_subagent` 均开启独立上下文会话、零继承主会话聊天历史，严格遵循 **One-Shot 用后即弃原则**（一章/一分段一全新实例，严禁跨章或跨环节 `send_message` 复用）。

### 2.1 两套精确模型预设模板（`Model` 精确枚举 ID）

| 预设模板 | `preset` ID | ① 初翻（及重译/术语清理）<br>`agy-trans-writer` | ② 一审 / 审核（及三向检测）<br>`agy-trans-reviewer` | ③ 二审 / 应用改动<br>`agy-trans-applier` | ④ 隐藏改写角色（预留位）<br>`stage4_stylistic_rewriter` |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **日语精翻版（默认）** | `refined` | `Gemini Helium (High)`<br>（可选：`Gemini Hydrogen (High)`） | `Gemini Carbon (Medium)` | `Gemini Helium (Medium)` | **预留不定义 / 不进入流程**<br>（特种文风/专属文风定制位；默认关闭，可通过 novel-translate-setup 定制激活或使用 Pi 版本） |
| **快速翻译版** | `fast` | `Gemini Helium (High)`<br>（可选：`Gemini Hydrogen (High)`） | `Gemini Neon (High)` | `Gemini Helium (Medium)` | **预留不定义 / 不进入流程**<br>（特种文风/专属文风定制位；默认关闭，可通过 novel-translate-setup 定制激活或使用 Pi 版本） |

### 2.2 预设切换与覆盖识别规则（主调度必遵）
1. **默认生效**：未收到用户显式切换指令时，优先读取 `{project_root}/config/agy_worker_models.yaml` 中的 `active_preset`；若缺失或为旧版文件，默认启用 **`日语精翻版`（`refined`）**。
2. **切换为「快速翻译版」**：当用户说出 **“改成快速翻译版” / “切换快速翻译版” / “用快速翻译版” / “快速翻译版” / “快速版”** 时：
   - 将 `{project_root}/config/agy_worker_models.yaml` 的 `active_preset` 更新为 `fast`（无项目配置时直接按 `fast` 生效）；
   - 后续 `invoke_subagent` 派发的 `Model` 精确切换为：`agy-trans-writer` → `"Gemini Helium (High)"`（可选 `"Gemini Hydrogen (High)"`）、`agy-trans-reviewer` → `"Gemini Neon (High)"`、`agy-trans-applier` → `"Gemini Helium (Medium)"`。
3. **切回「日语精翻版」**：当用户说出 **“改成日语精翻版” / “切回精翻版” / “用日语精翻版” / “日语精翻版” / “精翻版”** 时，将 `active_preset` 切回 `refined`，`agy-trans-reviewer` 恢复为 `"Gemini Carbon (Medium)"`。
4. **初翻可选 Hydrogen 覆盖**：在两个预设下，若用户明确要求 **“初翻用 Hydrogen” / “writer 用 Hydrogen”**，可将 `agy-trans-writer` 的 `Model` 精确指定为 `"Gemini Hydrogen (High)"`（默认仍为 `"Gemini Helium (High)"`）。

### 2.3 三大活跃 Profile 职责与标准原生派发模板

| 环节 / Subagent (`TypeName`) | 承接 Worker Skill | 写入方式与异常处理 |
| :--- | :--- | :--- |
| **① 初翻 · `agy-trans-writer`** | `fanyi-xiaoshuo-worker`（初译）<br>`shenyue-chongyi`（质检重译）<br>`term-cleanup`（术语精简） | 一次性 `write_file` 完整落盘；异常直接中止回报用户，不重试、不兜底 |
| **② 一审 · `agy-trans-reviewer`** | `runse-yishen`（5 轮 7 维一审）<br>`shenyue-jiance`（三向检测） | 只读原稿 + `write_file` 输出报告（`edit_file` 仅限后置自查局部更新 `review/`）；异常直接中止回报 |
| **③ 二审 · `agy-trans-applier`** | `runse-ershen`（二审整合） | 一次性 `write_file` 完整写入 `polished/`；异常直接中止回报 |
| **④ 改写 · `[预留槽位 #4]`** | *无（当前版本不做定义，不进入流程）* | 默认关闭；通过 novel-translate-setup 提取用户样本后可激活 agy-trans-rewriter，高敏场景请使用 Pi 版本 |

**标准原生派发模板（`invoke_subagent`）**：
```json
{
  "TypeName": "<agy-trans-writer|agy-trans-reviewer|agy-trans-applier>",
  "Model": "<按当前 active_preset 解析出的精确模型 ID，如 Gemini Helium (High) / Gemini Hydrogen (High) / Gemini Carbon (Medium) / Gemini Neon (High) / Gemini Helium (Medium)>",
  "Role": "<例如: Chapter 01 Translator / Chapter 01 Reviewer / Chapter 01 Applier>",
  "Prompt": "<指明要读取的 .agents/skills/<skill>/SKILL.md 绝对路径 + 本章输入输出完整绝对路径参数>"
}
```
- 初译严格按章串行（每章发起 1 次 `invoke_subagent`，等待回报落盘后再发起下一章）；一审、二审、三向检测可在同一轮并行发起 3～5 个 `invoke_subagent`，由系统 Reactive Wakeup 自动唤醒主进程更新 `{project_root}/logs/delegations.yaml`（记录 `host: "antigravity"`, `runner: "invoke_subagent"`, `preset: "refined"|"fast"` 与实际精确 `model` 名称）。
- 每批任务收口后，严禁对已完成子 Agent 再次 `send_message`；可按需调用 `manage_subagents(Action="kill", ConversationIds=[...])` 清理已完成实例。

## 3. 主控译名监督责任、返场查重与 `用户指定` 永久保护铁律

1. **主控模型为译名管理监督责任 Agent**：
   - 主调度进程对 `{project_root}/config/terms.yaml` 与 `{project_root}/config/term_notes.yaml` 承担全链路监督责任，于每轮检查点核查术语表完整性、条数水位、11 类扁平 Schema 与 `# ═══ 术语表结束 ═══` 哨兵。
2. **主控负责返场查重机制（冷库召回）**：
   - 每轮检查点由主控将本轮新增术语（或新章出现译名）对照冷归档库 `config/term_notes.yaml` 执行返场查重：
     - **一致返场**：若已退役旧术语再次登场且译名一致，主控将其复激活回 `terms.yaml`；
     - **异译冲突**：若与历史归档译名冲突——凡牵涉 `用户指定: true` 条目**必须主动向用户提问核对放行**；普通自动条目在询问模式下请用户拍板，在全自动模式下以历史首次定译自动回流并调用 `batch_replace.py` 统一译文，同时在轮次汇报中明示。
3. **译名可选保护字段 `用户指定: true`（绝对不可改・永不退役）**：
   - 凡在交互中由用户明确指定或拍板确认的译名，由主控在 `config/terms.yaml` 对应条目写入 `用户指定: true`（常规自动提取条目省略该字段）。
   - **后续任何自动化 Agent 行为**（初翻、一审、二审、质检、自动清理、返场查重）均**严禁修改该条目的译文/类型/标记，严禁删除或退役**；该类条目始终锁定留在 `terms.yaml` 中（不占常规 35 条清理压减配额）。
   - 若因新剧情、语境变化或同名碰撞出现需要改动或矛盾冲突，**只能由主控主动向用户提问核对并获明确放行后方可变更**。
4. **术语清理双分支（含全自动模式自动清理并汇报）**：
   - 触发条件：每完成 **10 章（10/20/30…）**，或主控自检发现常规活跃术语总数 **≥ 45 条**（且非 `用户指定` 条目 ≥ 10 条）。
   - **询问模式**：`mode: "report_only"` 生成报告 → 用户确认 → `mode: "execute"` 归档重写。
   - **全自动模式**：免停等直接调用 `agy-trans-writer`（`mode: "auto_execute"`）执行保守清理（`用户指定: true` 与核心/待定条目全保留，仅将明确非核心条目带时间戳归档至 `term_notes.yaml` 供后续返场查重），主控校验无误后在轮次进度中**强制汇报清理前后条数、受保护条数及归档清单**；若遇任何 `用户指定` 冲突，立即挂起该冲突项并向用户提问放行。
