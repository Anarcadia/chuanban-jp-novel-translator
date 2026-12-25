# 翻译工作流详细步骤（Antigravity 常规无兜底版）

## 阶段一：项目初始化

1. **创建项目目录**
   ```bash
   python3 {{WORKSPACE_ROOT}}/.agents/skills/fanyi-xiaoshuo/scripts/init_project.py create "<项目路径>" "<项目名>" "<源语言>" "<目标语言>"
   ```
2. **导入与切分小说原稿至 `source/`**
   - 若输入是单本 `.epub`、整本 `.txt` 或 `.md`，优先调用内置格式导入拆章脚本（自动拆章、识别超过 ~5250 tokens 的超长章节并写入 `source/` 与 `config/progress.yaml`）：
     ```bash
     python3 "{{WORKSPACE_ROOT}}/.agents/skills/fanyi-xiaoshuo/scripts/prepare_source.py" "<项目路径>" "<原始小说文件.epub/.txt/.md>" --overwrite
     ```
   - 若已是切分好的分章文件，直接复制到 `<项目路径>/source/`。
3. **加载工作区默认模式与预设（初始化向导已预设，无需重复追问）**：
   - `init_project.py` 已自动从 `assets/workspace_defaults.yaml` 将用户初始化时选定的**默认翻译预设**（`refined` 日语精翻版 或 `fast` 快速翻译版）、**默认工作模式**（询问模式 / 全自动模式）以及 **`+1` 第四步专属文风改写开关**写入 `<项目路径>/config/agy_worker_models.yaml` 与 `config/progress.yaml`。
   - 仅当用户在本轮对话中显式要求切换（如“改成快速翻译版”、“初翻用 Hydrogen”或“全自动模式”）时才覆写该项目的配置。
4. **扫描 `source/` 目录，统计章节总数并初始化 `config/progress.yaml`**
5. **检查断点续传**：检查 `config/progress.yaml` 中的 `最后完成章节`（有则询问是否继续，无则从头开始）
6. **可选：预设风格指南**写入 `config/summary.yaml`

---

## 阶段 1.5：翻译单元分段（超长章节处理，可选）

当章节平均 token 数显著超过目标（≥1.5 倍）时运行：
```bash
python3 {{WORKSPACE_ROOT}}/.agents/skills/fanyi-xiaoshuo/scripts/segment_analyzer.py "<项目路径>" --save
```
分段后的每个翻译单元（Part/Segment，如 `001_a.md`、`001_b.md`）均视为独立任务单元，每个 Part 必须发起一次全新的 `invoke_subagent` 独立会话。

---

## 阶段二：三章一轮循环（初译 → 一审 → 二审）

### Step ①：单章串行初译（`agy-trans-writer`，精确模型 ID，一次性完整写入）

按章串行调用 `invoke_subagent`（每次仅启动 1 章，等待该子会话完成回报并确认落盘后再启动下一章；双模式 `Model` 统一默认 `"Gemini Helium (High)"`，若指定 Hydrogen 则传 `"Gemini Hydrogen (High)"`）：
```json
{
  "TypeName": "agy-trans-writer",
  "Model": "Gemini Helium (High)",
  "Role": "Chapter {N} Translator",
  "Prompt": "请执行单章初译任务（One-Shot 用后即弃模式，仅处理本章，一次性完整落盘）：\n1. 首先调用 read_file 读取权威规则文件：{{WORKSPACE_ROOT}}/.agents/skills/fanyi-xiaoshuo-worker/SKILL.md\n2. 严格按规则完成全章翻译，调用 write_file 一次性完整写入 output_path，并按规范查重更新 terms.yaml：\n   - project_root: {项目绝对路径}\n   - chapter_num: {N}\n   - source_path: {原文完整绝对路径}\n   - output_path: {译文输出完整绝对路径}\n   - prev_output_path: {上一章译文完整绝对路径（如有）}\n   - mode: {询问模式 | 全自动模式}\n3. 完成后仅返回单行确认：✓ 第{N}章 完成 | 术语+{X} | 进度 {N}/{总数}"
}
```
- **完成判定**：检查 `{output_path}` 存在且非空；若失败或被拦截，不重试，立即停止循环并向用户汇报。
- **询问模式存疑术语后处理与 `用户指定: true` 打标**：
  - 若返回末尾含 `| ?待确认: 原文={术语}(暂译:{译法A} / 备选:{译法B})`，向用户确认；确认拍板后由**主控进程**立即在 `config/terms.yaml` 该条目写入 `用户指定: true`（无论用户选择了暂译还是新译法）；若改选其他译法，同时运行：
    ```bash
    python3 {{WORKSPACE_ROOT}}/.agents/skills/fanyi-xiaoshuo/scripts/batch_replace.py "{项目绝对路径}" "{译法A}" "{选定译法}"
    ```
  - 任何时候用户在对话中主动指定某译名时，主控同样直接写入/更新 `config/terms.yaml` 并标注 `用户指定: true`（若该术语在 `term_notes.yaml` 冷库中，则将其复激活回 `terms.yaml` 并加标）。
  - 若 Worker 返回末尾含 `| !用户指定冲突: ...`，主控必须暂停并向用户主动提问核对，获明确放行前严禁擅自改动。

---

### Step ②：批量并行一审（`agy-trans-reviewer`，精确模型 ID，3 章并行）

本轮 3 章初译全部完成后，在同一轮工具调用中并行发起 **3 个 `invoke_subagent`**（**日语精翻版**传 `"Gemini Carbon (Medium)"`；若已切至**快速翻译版**则传 `"Gemini Neon (High)"`）：
```json
{
  "TypeName": "agy-trans-reviewer",
  "Model": "Gemini Carbon (Medium)",
  "Role": "Chapter {N} Reviewer",
  "Prompt": "请执行单章润色一审任务（One-Shot 用后即弃模式，仅审阅本章）：\n1. 首先调用 read_file 读取权威规则文件：{{WORKSPACE_ROOT}}/.agents/skills/runse-yishen/SKILL.md\n2. 读取以下文件并完成 5 轮 7 维度逐段审译：\n   - project_root: {项目绝对路径}\n   - source_path: {原文完整绝对路径}\n   - output_path: {初译稿完整绝对路径}\n   - review_path: {审查报告输出完整绝对路径}\n   - summary: {项目绝对路径}/config/summary.yaml\n   - terms: {项目绝对路径}/config/terms.yaml\n3. 调用 write_file 将完整审译报告写入 review_path，完成后仅返回单行确认：一审完成（5轮），标注{N}处 | D1=..."
}
```
- **完成判定**：确认 3 章 `review/*_review.md` 均生成非空；如有失败直接中止并汇报用户。

---

### Step ③：批量并行二审（`agy-trans-applier`，精确模型 ID，3 章并行，一次性完整写入）

确认本轮 3 章一审报告均落盘后，在同一轮工具调用中并行发起 **3 个 `invoke_subagent`**（精翻版与快速版均锁定 `"Gemini Helium (Medium)"`）：
```json
{
  "TypeName": "agy-trans-applier",
  "Model": "Gemini Helium (Medium)",
  "Role": "Chapter {N} Applier",
  "Prompt": "请执行单章润色二审整合任务（One-Shot 用后即弃模式，仅处理本章，一次性完整落盘）：\n1. 首先调用 read_file 读取权威规则文件：{{WORKSPACE_ROOT}}/.agents/skills/runse-ershen/SKILL.md\n2. 读取 output_path 原译文与 review_path 一审报告，逐条落实全部改写建议（无标注段落与顶部标准双标题行原封不动保留），调用 write_file 一次性完整写入 polished_path：\n   - project_root: {项目绝对路径}\n   - output_path: {初译稿完整绝对路径}\n   - review_path: {一审报告完整绝对路径}\n   - polished_path: {二审输出完整绝对路径}\n3. 完成后仅返回单行确认：二审完成，改写{N}处"
}
```
- **完成判定**：确认 3 章 `polished/*_polished.md` 均生成非空；如有失败直接中止并汇报用户。

---

### Step ③.5（条件执行）：专属文风个性化改写（仅当 `stage4_stylistic_rewriter.enabled == true` 时执行）

- 检查本项目 `config/agy_worker_models.yaml` 中的 `stage4_stylistic_rewriter.enabled`：
  - 若为 **`false`（标准版默认）**：**直接跳过本步**，不进入流程。
  - 若为 **`true`（用户已通过 `novel-translate-setup` 提供对照样本定制激活了 `+1` 环节）**：在本轮 3 章 `polished/*_polished.md` 落盘后，同一轮并行发起 **3 个 `invoke_subagent`**（`Model` 精翻版传 `"Gemini Carbon (Medium)"` / 快速版传 `"Gemini Neon (High)"`）：
    ```json
    {
      "TypeName": "agy-trans-rewriter",
      "Model": "Gemini Carbon (Medium)",
      "Role": "Chapter {N} Custom Style Rewriter",
      "Prompt": "请执行单章专属文风个性化改写任务（One-Shot 用后即弃模式，仅处理本章，一次性完整落盘）：\n1. 首先调用 read_file 读取用户专属文风规则文件：{{WORKSPACE_ROOT}}/.agents/skills/custom-style-rewriter/SKILL.md\n2. 读取 polished_path 标准润色稿与 terms_path 术语表（必要时核对 source_path 原意），严格按专属风格宪章与正样本质感重塑文风，保持全部专有译名（尤其 用户指定: true 条目）与顶部双标题不变，调用 write_file 一次性写入 final_path：\n   - project_root: {项目绝对路径}\n   - source_path: {原文完整绝对路径}\n   - polished_path: {二审润色稿完整绝对路径}\n   - final_path: {项目绝对路径}/final/{segment_base}_final.md\n   - terms_path: {项目绝对路径}/config/terms.yaml\n3. 完成后仅返回单行确认：✓ 第四步专属文风改写完成 | {segment_base}_final.md 已落盘"
    }
    ```
  - **完成判定**：确认 3 章 `final/*_final.md` 均生成非空。

---

### Step ④：写入权责表、主控译名监督（返场查重）与每轮收口

| 文件 | 写入者 | 方式 |
|------|--------|------|
| `output/*.md` | `agy-trans-writer`（初译） | `write_file` 一次性完整写入 |
| `review/*_review.md` | `agy-trans-reviewer`（一审） | `write_file` 一次性完整写入 |
| `polished/*_polished.md` | `agy-trans-applier`（二审） | `write_file` 一次性完整写入 |
| `final/*_final.md` | `agy-trans-rewriter`（④ 专属改写，仅 `enabled: true` 时） | `write_file` 一次性完整写入 |
| `config/terms.yaml` | `agy-trans-writer`（常规追加/清理）+ **主进程**（监督修复、`用户指定: true` 标记、返场复激活） | `edit_file` 追加或精简；带 `用户指定: true` 条目严禁自动化修改或退役 |
| `config/progress.yaml` | **主进程独占** | `write_file` / `edit_file` |
| `config/summary.yaml` | **主进程独占** | `write_file` / `edit_file` |
| `logs/delegations.yaml` | **主进程独占** | `edit_file` 追加（`host: "antigravity"`, `runner: "invoke_subagent"`） |

每轮 3 章完成后，主控进程必须依次完成以下收口监督动作：
1. **成品校验**：检查文件存在性与原文/译文字节比（0.8～2.2）。
2. **主控译名监督与返场查重**：
   - **受保护条目校验**：核对 `config/terms.yaml` 中所有带 `用户指定: true` 的条目 100% 完整留存且未被任何子 Agent 修改；核对 11 类扁平 Schema 与 `# ═══ 术语表结束 ═══` 哨兵完好。
   - **冷库返场查重**：将本轮新增术语（或新章出现专名）对照 `config/term_notes.yaml` 中的历史归档/退役术语执行检索比对：
     - 命中且译名一致 → 若该术语此前被退役，由主控将其**复激活回流**到 `config/terms.yaml`；
     - 命中但译名冲突 → 若牵涉 `用户指定: true` 条目，**严禁擅自改动，立即向用户提问核对放行**；若为普通自动条目，**询问模式**交用户确认后用 `batch_replace.py` 统一，**全自动模式**以历史首次定译（`term_notes.yaml` 原译名）为准自动回流至 `terms.yaml`、调用 `batch_replace.py` 统一本章译文，并在本轮进度汇报中明示。
   - **条数水位检查**：统计 `config/terms.yaml` 中常规（非 `用户指定`）条目数与总条目数，判断是否触发阶段 2.6 术语清理。
3. **更新台账与实例清理**：更新 `delegations.yaml` 与 `progress.yaml`（可按需调用 `manage_subagents(Action="kill", ConversationIds=[...])` 清理本轮已完成实例，严禁复用）。

---

## 阶段 2.6：术语自检与双分支清理（每 10 章或常规活跃术语 ≥ 45 条）

**触发条件**（满足任一即触发）：
- 已完成第 **10、20、30… 章**；或
- 主控在 Step ④ 检查点发现 `config/terms.yaml` 活跃术语总数 **≥ 45 条**（且其中非 `用户指定` 常规条目 ≥ 10 条）。

按当前项目 `config/progress.yaml` 中的 `工作模式` 分支执行：

### 分支 A：询问模式（默认）
1. 发起全新 `invoke_subagent(TypeName="agy-trans-writer", Model="Gemini Helium (High)", Role="Term Cleanup Reporter", ...)` 传入 `mode: "report_only"` 读取 `{{WORKSPACE_ROOT}}/.agents/skills/term-cleanup/SKILL.md` 生成清理报告（报告中单列受 `用户指定: true` 锁定的豁免条数，绝不列入移除池）；
2. 向用户展示清理报告并确认（A 按建议执行 / B 调整后执行 / C 取消）；
3. 用户确认后，发起全新 `invoke_subagent(TypeName="agy-trans-writer", Model="Gemini Helium (High)", Role="Term Cleanup Executor", ...)` 传入 `mode: "execute"` 备份移除项至 `term_notes.yaml` 并重写 `terms.yaml`。

### 分支 B：全自动模式（自动清理并汇报）
1. 无需暂停等待确认，主控直接发起全新 `invoke_subagent(TypeName="agy-trans-writer", Model="Gemini Helium (High)", Role="Term Cleanup Auto Executor", ...)` 传入 **`mode: "auto_execute"`** 读取 `{{WORKSPACE_ROOT}}/.agents/skills/term-cleanup/SKILL.md` 执行**保守自动清理**：
   - 所有带 `用户指定: true` 条目**绝对豁免、原样保留（不改动、不退役、不计入常规 35 条压减配额）**；
   - 核心术语与待定术语全部保留（宁留勿错删）；仅将明确非核心条目带时间戳归档至 `config/term_notes.yaml`（供主控后续返场查重使用）。
2. **主控复核与冲突拦截**：
   - 主控核查清理后的 `terms.yaml`：确认全部 `用户指定: true` 条目零缺失、零改动，且哨兵标记完好；
   - 若子 Agent 回报 `| !用户指定冲突: ...`，主控**必须立即暂停该冲突项并向用户主动提问核对放行**，不得自行覆盖。
3. **强制汇报**：更新 `logs/delegations.yaml`，并在本轮进度播报中**主动附带自动清理汇报**（清理前→清理后条数、受保护的 `用户指定` 条数、本次归档入 `term_notes.yaml` 的条目清单），确保全自动过程完全可审计、随时可回滚。

---

## 阶段三：后处理合并

```bash
python3 {{WORKSPACE_ROOT}}/.agents/skills/fanyi-xiaoshuo/scripts/merge_output.py "<项目路径>"
```
