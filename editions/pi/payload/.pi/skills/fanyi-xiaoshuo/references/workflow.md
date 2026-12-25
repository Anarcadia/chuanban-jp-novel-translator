# 翻译工作流详细步骤（Pi 原生完整独立版）

## 阶段一：项目初始化

1. **创建项目目录**
   ```bash
   python3 {{WORKSPACE_ROOT}}/.pi/skills/fanyi-xiaoshuo/scripts/init_project.py create "<项目路径>" "<项目名>" "<源语言>" "<目标语言>"
   ```
   `init_project.py` 会自动创建标准共享台账目录结构，并将 Pi 专属的 `default_worker_models.yaml` 复制到 `{项目}/config/pi_worker_models.yaml`。

2. **准备或复制章节文件到 `source/`**
   - 若原稿为合集 TXT，可先用 `prepare_source.py` 切分；
   - 若已有分章文件：
     ```bash
     cp -r <章节文件源目录>/*.md "<项目路径>/source/"
     ```

3. **询问用户选择工作模式**：询问模式（默认） / 全自动模式

4. **扫描 `source/` 目录，统计章节总数并初始化 `config/progress.yaml`**

5. **检查断点续传**
   - 检查 `config/progress.yaml` 中的 `最后完成章节`（兼容由 Antigravity 端翻译过的既有项目台账）
   - 存在 → 询问用户是否继续
   - 不存在 → 从头开始

6. **可选：预设风格指南**写入 `config/summary.yaml`

7. **确认内置 Agent Profile 与模型绑定**
   - 默认直接使用固化绑定（无需额外阻塞询问）：
     - 初译 (`fanyi_xiaoshuo_worker`)：`pi-trans-writer` → 主 `{{PI_WRITER_MODEL}}` (`medium`)
     - 一审 (`runse_yishen`)：`pi-trans-reviewer` → 主 `{{PI_REVIEWER_MODEL}}` (`medium`)
     - 二审 (`runse_ershen`)：`pi-trans-applier` → 主 `{{PI_WRITER_MODEL}}` (`medium`)

---

## 阶段 1.5：翻译单元分段（超长章节处理，可选）

**触发条件**：当章节平均 token 数显著超过目标（≥1.5 倍）时。

**分段分析命令**：
```bash
python3 {{WORKSPACE_ROOT}}/.pi/skills/fanyi-xiaoshuo/scripts/segment_analyzer.py "<项目路径>" --save
```
**参数**：`--target 3500` `--max 4500` `--min 1500` `--ratio 1.5` `--overlap 3`

**分段即独立任务单元原则**：分段后的每个翻译单元（Part/Segment，如 `001_a.md`、`001_b.md`）均视为独立任务单元。**每个 Part 必须发起一次全新的 `subagent` 调用，用后即弃，严禁同一个实例连续处理 `001_a` 和 `001_b`！**

---

## 阶段二：三章一轮循环（初译 → 一审 → 二审）

### 主循环流程图（三章一轮）

```
┌────────────────────────────────────────────────────────────────────────┐
│  轮次开始（取下 3 个章节/分段：Ch N, Ch N+1, Ch N+2）                    │
│      ↓                                                                 │
│  ① 初译（严格单章串行，每章调用 1 次全新 subagent: pi-trans-writer）：   │
│      - subagent(pi-trans-writer) 译 Ch N   → 核查无 TRANSLATION_CURSOR │
│      - subagent(pi-trans-writer) 译 Ch N+1 → 核查无 TRANSLATION_CURSOR │
│      - subagent(pi-trans-writer) 译 Ch N+2 → 核查无 TRANSLATION_CURSOR │
│      ↓                                                                 │
│  ② 一审（3 章并行，调用 1 次 subagent tasks 并发池）：                  │
│      - subagent({ tasks: [3 × pi-trans-reviewer] })                    │
│      ↓                                                                 │
│  ③ 二审（3 章并行，调用 1 次 subagent tasks 并发池）：                  │
│      - subagent({ tasks: [3 × pi-trans-applier] }) → 核查无 ERSHEN_CURSOR│
│      ↓                                                                 │
│  ④ 批次检查点 → 更新 progress.yaml & delegations.yaml → 显示进度        │
└────────────────────────────────────────────────────────────────────────┘
```

### Step ①：启动单章初译子进程（`pi-trans-writer`，1/4 分批 `edit` + 纯 Pi 三级容灾）

#### A. 分批落盘与完成判定准则
- 初译 Worker 按**当章（最终被派发的任务分片）总字数的 1/4** 划分为 4 批（Batch 1/4 首轮 `write` 建档并带 `<!-- TRANSLATION_CURSOR: ... -->`，Batch 2/4 ～ 4/4 调用 `edit` 推进游标，最后一批完成时移除游标）。
- **主进程完成判定**：`subagent` 返回后，主进程必须检查 `{项目路径}/output/{章节文件stem}.md`：
  1. 文件存在且非空；
  2. 文件中**不包含** `<!-- TRANSLATION_CURSOR` 残留标记。
  - 若文件不存在、为空，或仍残留 `<!-- TRANSLATION_CURSOR` 标记，保留磁盘半成品文件，立即按下方「初译纯 Pi 三级容灾链路」执行断点续传！

#### B. 初译纯 Pi 三级容灾链路（严格按序推进，保留半成品断点续传）

1. **【尝试 #1 + 扩展内自动 #2：调用默认 `pi-trans-writer`】**
   调用 `subagent` 工具（`pi-trans-writer` 已开启 `pi_cursor_resumable: true`，当 `#1` `{{PI_WRITER_MODEL}}` 因进程报错/Filter 非零退出时，`subagent` 扩展会自动拉起 `#2` `{{PI_WRITER_FALLBACK_MODEL}}` 7 渠道顺序池从磁盘 `TRANSLATION_CURSOR` 断点续传）：
   ```json
   {
     "agent": "pi-trans-writer",
     "cwd": "{项目绝对路径}",
     "task": "请执行单章初译任务（One-Shot 用后即弃模式，仅处理本章，按 1/4 字数分 4 批落盘）：\n1. 首先调用 read 读取权威规则文件：{{WORKSPACE_ROOT}}/.pi/skills/fanyi-xiaoshuo-worker/SKILL.md\n2. 严格按该规则执行以下章节初译（先检查 output_path 是否含 TRANSLATION_CURSOR 断点游标；首轮用 write 写入第 1/4 批与游标，后续 3 批用 edit 推进游标，第 4/4 批完成时移除游标并更新 terms.yaml）：\n   - project_root: {项目绝对路径}\n   - chapter_num: {N}\n   - source_path: {原文完整绝对路径}\n   - output_path: {译文输出完整绝对路径}\n   - prev_output_path: {上一章译文完整绝对路径（如有）}\n   - mode: {询问模式 | 全自动模式}\n3. 完成后仅返回单行确认：✓ 第{N}章 完成 | 术语+{X} | 进度 {N}/{总数}"
   }
   ```
2. **【显式补救 #2：针对 `exit=0` 但仍残留 `TRANSLATION_CURSOR` 的软中断】**
   若上一步子进程以 `exit=0` 正常结束（未触发扩展内 `fallbackUsed: true`），但主进程检查发现 `output_path` 仍残留 `<!-- TRANSLATION_CURSOR` 或缺失：
   - 显式传入 `model: "{{PI_WRITER_FALLBACK_MODEL}}"` 再调 1 次 `subagent` 从断点续传。
3. **【尝试 #3：异构模型兜底（转 DeepSeek V4.1 Flash 路由池，突破 Google 同源过滤）】**
   若经 `google-vertex` 与 `{{PI_WRITER_FALLBACK_MODEL}}` 后仍因极端敏感内容中断或残留 `TRANSLATION_CURSOR`：
   - 主进程显式切换至异构模型 **`{{PI_WRITER_EXPLICIT_FALLBACK}}`**，基于磁盘 `TRANSLATION_CURSOR` 完成剩余批次：
     ```json
     {
       "agent": "pi-trans-writer",
       "cwd": "{项目绝对路径}",
       "model": "{{PI_WRITER_EXPLICIT_FALLBACK}}",
       "thinking": "low",
       "task": "请先调用 read 读取 {{WORKSPACE_ROOT}}/.pi/skills/fanyi-xiaoshuo-worker/SKILL.md，基于磁盘 TRANSLATION_CURSOR 断点继续完成本章剩余初译并移除游标、更新 terms.yaml：project_root={项目绝对路径}，chapter_num={N}，source_path={原文完整绝对路径}，output_path={译文输出完整绝对路径}，prev_output_path={上一章译文完整绝对路径（如有）}，mode={工作模式}。完成后仅返回单行确认。"
     }
     ```
4. **【全部耗尽仍失败：任务中止并回报用户】**
   - 若 `#3` 完成后仍残留 `TRANSLATION_CURSOR` 或未能完成，立即中止主循环（保留磁盘半成品与游标），向用户汇报具体卡死章节与当前 `TRANSLATION_CURSOR` 位置。

#### C. 事后处理存疑术语与 `用户指定: true` 打标（子进程不中断）
- 若返回的确认行末尾含 `| ?待确认: 原文={术语}(暂译:{译法A} / 备选:{译法B})`：
  1. 主进程向用户展示存疑术语及暂译 A / 备选 B；
  2. 用户确认拍板后，由**主控进程**立即在 `config/terms.yaml` 该条目写入 `用户指定: true`（无论选择暂译还是新译法）；若选择备选 B（或自定义译法），同时运行：
     ```bash
     python3 {{WORKSPACE_ROOT}}/.pi/skills/fanyi-xiaoshuo/scripts/batch_replace.py "{项目绝对路径}" "{译法A}" "{选定译法}"
     ```
- 任何时候用户在对话中主动指定某译名时，主控同样直接写入/更新 `config/terms.yaml` 并标注 `用户指定: true`（若该术语在 `term_notes.yaml` 冷库中，同步复激活回 `terms.yaml` 并加标）。
- 若 Worker 返回末尾含 `| !用户指定冲突: ...`，主控必须暂停并向用户主动提问核对，获明确放行前严禁擅自改动。

---

### Step ②：启动润色一审子进程（`pi-trans-reviewer`，3 章并发 + 纯 Pi 三级容灾）

1. **【尝试 #1 + 扩展内自动 #2：3 章并发启动 `pi-trans-reviewer`】**
   本轮 3 章初译全部完成后，调用 1 次 `subagent` 的 `tasks` 并发池同时审阅 3 章（主选 `{{PI_REVIEWER_MODEL}}`，异常时自动互备 `{{PI_REVIEWER_FALLBACK_MODEL}}`）：
   ```json
   {
     "tasks": [
       {
         "agent": "pi-trans-reviewer",
         "cwd": "{项目绝对路径}",
         "task": "请执行单章润色一审任务（One-Shot 用后即弃模式，仅审阅本章，严禁访问其他项目目录）：\n1. 首先调用 read 读取权威规则文件：{{WORKSPACE_ROOT}}/.pi/skills/runse-yishen/SKILL.md\n2. 读取当前项目文件并严格执行 5 轮 7 维度逐段审译（完整忠实还原原著语义）：\n   - project_root: {项目绝对路径}\n   - source_path: {原文完整绝对路径}\n   - output_path: {初译稿完整绝对路径}\n   - review_path: {审查报告输出完整绝对路径}\n   - summary: {项目绝对路径}/config/summary.yaml\n   - terms: {项目绝对路径}/config/terms.yaml\n3. 调用 write 将完整报告写入 review_path，完成后仅返回单行确认：一审完成（5轮），标注{N}处 | D1=..."
       }
     ]
   }
   ```
2. **【尝试 #3：针对个别失败/复读截断分段的第三级兜底】**
   若某章未生成 `review_path`（或因长报告复读触及 `stopReason="length"` 失败）：
   - 若尚未走过 `#2`（例如 `exit=0` 但未写文件），先用 `model: "{{PI_REVIEWER_FALLBACK_MODEL}}"` 补调 1 次；
   - 仍失败或遇复读截断，对该章单独调用 `subagent({ agent: "pi-trans-reviewer", cwd: "{项目绝对路径}", model: "{{PI_REVIEWER_EXPLICIT_FALLBACK}}", thinking: "medium", task: "..." })`；再失败则中止汇报。

---

### Step ③：启动润色二审子进程（`pi-trans-applier`，2 问题单元/批 `edit` + 纯 Pi 三级容灾）

1. **【尝试 #1 + 扩展内自动 #2：3 章并发启动 `pi-trans-applier`】**
   确认本轮 3 章 `review/*_review.md` 均落盘后，通过 `subagent` 的 `tasks` 并发池同时启动 3 个 `pi-trans-applier`（主选 `{{PI_WRITER_MODEL}}`，异常时自动互备 `{{PI_WRITER_FALLBACK_MODEL}}` 从 `ERSHEN_CURSOR` 续传）：
   ```json
   {
     "tasks": [
       {
         "agent": "pi-trans-applier",
         "cwd": "{项目绝对路径}",
         "task": "请执行单章润色二审整合任务（One-Shot 用后即弃模式，仅处理本章，按 2 个问题单元为 1 批调用 edit 多点局部替换）：\n1. 首先调用 read 读取权威规则文件：{{WORKSPACE_ROOT}}/.pi/skills/runse-ershen/SKILL.md\n2. 读取 output_path 原译文与 review_path 一审报告，检查或初始化 polished_path 底本与 ERSHEN_CURSOR 游标，按每 2 个问题单元为 1 批调用 edit(path, edits: [...]) 原地替换并在全部完成时移除 ERSHEN_CURSOR：\n   - project_root: {项目绝对路径}\n   - output_path: {初译稿完整绝对路径}\n   - review_path: {一审报告完整绝对路径}\n   - polished_path: {二审输出完整绝对路径}\n3. 完成后仅返回单行确认：二审完成，改写{N}处"
       }
     ]
   }
   ```
2. **【主进程游标复核与 #2 / #3 异构兜底】**
   检查 3 章的 `polished/*_polished.md` 是否存在且**不含 `<!-- ERSHEN_CURSOR` 残留**：
   - 若某章 `exit=0` 提前收尾且未跑过 `#2`，先显式传 `model: "{{PI_WRITER_FALLBACK_MODEL}}"` 续传；
   - 若仍残留 `ERSHEN_CURSOR` 或被同源拦截，对该章显式切换异构模型 **`{{PI_WRITER_EXPLICIT_FALLBACK}}`**从 `ERSHEN_CURSOR` 续传；再失败则保留进度中止汇报。

---

### Step ④：写入权责表与每轮收口

| 文件 | 写入者 | 方式 |
|------|--------|------|
| `output/*.md` | `pi-trans-writer`（初译） | 首轮 `write`（第 1/4 批+游标）+ 3 轮 `edit`（按 1/4 字数推进并清除游标） |
| `review/*_review.md` | `pi-trans-reviewer`（一审） | `write` 新文件 |
| `polished/*_polished.md` | `pi-trans-applier`（二审） | 首轮 `write` 拷贝底本+游标 + 多轮 `edit`（每 2 个问题单元 1 批替换并清除游标） |
| `config/terms.yaml` | `pi-trans-writer`（常规追加/清理）+ **主进程**（监督修复、`用户指定: true` 标记、返场复激活） | `edit` 追加或精简；带 `用户指定: true` 条目严禁自动化修改或退役 |
| `config/progress.yaml` | **主进程独占** | `write` / `edit` |
| `config/summary.yaml` | **主进程独占** | `write` / `edit` |
| `logs/delegations.yaml` | **主进程独占** | `edit` 追加（标注 `host: "pi"`） |

---

## 阶段 2.5：批次检查点（含主控译名监督与返场查重）

| 检查 | 方法 | 异常判定 |
|------|------|----------|
| T1-文件完整性与游标清零 | 检查 `output/`、`review/`、`polished/` 对应文件存在，且 **`output/*.md` 不含 `TRANSLATION_CURSOR`、`polished/*_polished.md` 不含 `ERSHEN_CURSOR`** | 缺失或残留断点游标（触发三级容灾续传） |
| T2-长度对齐 | 原文/译文字节数比值 | <0.8 或 >2.2 |
| T3-路径验证 | `summary.yaml` 项目名匹配目录名 | 不一致 |
| T4-主控译名监督与 `用户指定` 核验 | 核对 `config/terms.yaml` 中所有 `用户指定: true` 条目 100% 完整未改、11 类扁平 Schema 与 `# ═══ 术语表结束 ═══` 哨兵完好，并统计常规活跃条数水位 | 受保护条目被改动/缺失（立即恢复并告警）或常规活跃 ≥ 45 条（触发阶段 2.6） |
| T5-主控冷库返场查重 | 将本轮新增术语（或新章专名）对照 `config/term_notes.yaml` 历史归档库比对：一致返场则复激活回 `terms.yaml`；异译冲突按模式处理 | 涉 `用户指定: true` 冲突必须向用户提问放行；普通异译在询问模式提问确认、全自动模式以历史首次定译自动回流并 `batch_replace.py` 统一后明示汇报 |

---

## 阶段 2.6：术语自检与双分支清理（每 10 章或常规活跃术语 ≥ 45 条）

**触发条件**（满足任一即触发）：
- 已完成第 **10、20、30… 章**；或
- 主控在阶段 2.5 检查点发现 `config/terms.yaml` 活跃术语总数 **≥ 45 条**（且非 `用户指定` 常规条目 ≥ 10 条）。

按当前项目 `config/progress.yaml` 中的 `工作模式` 分支执行：

### 分支 A：询问模式（默认）
1. 调用 `subagent({ agent: "pi-trans-writer", cwd: "{项目绝对路径}", task: "请先调用 read 读取 {{WORKSPACE_ROOT}}/.pi/skills/term-cleanup/SKILL.md，按 mode=\"report_only\" 分析 {项目绝对路径}/config/terms.yaml 并返回术语清理报告。" })`；
2. 将报告展示给用户确认（A 按建议执行 / B 调整后执行 / C 取消；报告中单列 `用户指定: true` 锁定条数，不列入移除池）；
3. 用户确认后，再次调用全新的 `subagent({ agent: "pi-trans-writer", ... })` 传入 `mode="execute"` 完成 `term_notes.yaml` 备份与 `terms.yaml` 扁平 11 类结构重写。

### 分支 B：全自动模式（自动清理并汇报）
1. 无需暂停等待确认，主控直接调用全新 `subagent({ agent: "pi-trans-writer", cwd: "{项目绝对路径}", task: "请先调用 read 读取 {{WORKSPACE_ROOT}}/.pi/skills/term-cleanup/SKILL.md，按 mode=\"auto_execute\" 对 {项目绝对路径}/config/terms.yaml 执行保守自动清理（永久保留用户指定与核心/待定条目，仅将明确非核心归档至 term_notes.yaml）并返回清理汇报摘要。" })`；
2. **主控复核与冲突拦截**：核对清理后所有 `用户指定: true` 条目零改动、零缺失且哨兵完好；若子进程回报 `| !用户指定冲突: ...`，立即挂起该冲突项并主动向用户提问核对放行；
3. **强制汇报**：更新 `logs/delegations.yaml`，并在本轮进度播报中**主动附带自动清理摘要**（清理前→清理后条数、受保护条数、本次归档至 `term_notes.yaml` 的条目清单）。

---

## 阶段三：后处理与打包

- **合并纯文本初译稿**：
  ```bash
  python3 {{WORKSPACE_ROOT}}/.pi/skills/fanyi-xiaoshuo/scripts/merge_output.py "<项目路径>"
  ```
- **打包润色稿或改写终稿为 EPUB**：直接衔接 `.pi/skills/runse-to-epub/`（运行 `build_epub.py`）。
