# 润色工作流详细步骤（Pi 原生完整独立版）

## 阶段A: 上下文与模型配置确认

1. 检查 `{项目}/config/pi_worker_models.yaml` 是否存在；若不存在，从 `{{WORKSPACE_ROOT}}/.pi/skills/riyu-xiaoshuo-runse/assets/default_worker_models.yaml` 复制。
2. 默认采用固化绑定（通过内置 `subagent` 工具调用）：
   - **一审（`runse_yishen`）**：`pi-trans-reviewer` → 主 `{{PI_REVIEWER_MODEL}}` (`medium`)
   - **二审（`runse_ershen`）**：`pi-trans-applier` → 主 `{{PI_WRITER_MODEL}}` (`medium`)

---

## 阶段B: 批量润色（审改分离 + Worker 用后即弃）

### 调度流程（每批 4～5 个分段，批次内 `subagent({ tasks })` 并发，批次间串行）

1. **扫描待处理分段（严查半成品游标，防止误跳过）**：
   - 检查 `output/` 目录：若某初译稿仍含 `<!-- TRANSLATION_CURSOR` 标记，说明初译未完成，先告警或补完初译，**严禁将半截初译稿送入润色**。
   - 对比 `output/` 与 `polished/`：凡尚未生成 `{segment_base}_polished.md`，或虽已存在但文件内**仍含 `<!-- ERSHEN_CURSOR` 标记**的分段，均归入 `todo`（若对应 `review/{segment_base}_review.md` 已完整存在则无需重跑一审，直接进入二审断点续传）。
   - 将 `todo` 按每批最多 4～5 个分段切分（Pi `subagent` 并发池 `MAX_CONCURRENCY = 4`）。

2. **第一轮：并发启动本批一审（`pi-trans-reviewer`，零自我阉割 + 三级容灾）**
   - **【#1 + 自动 #2】**：调用 `subagent` 并发执行本批分段一审：
     ```json
     {
       "tasks": [
         {
           "agent": "pi-trans-reviewer",
           "cwd": "{ROOT}",
           "task": "请执行单分段润色一审任务（One-Shot 用后即弃模式，仅审阅本分段，严禁搜索其他项目）：\n1. 首先调用 read 读取权威规则文件：{{WORKSPACE_ROOT}}/.pi/skills/runse-yishen/SKILL.md\n2. 仅允许读取当前项目 {ROOT} 下的以下文件：\n   - project_root: {ROOT}\n   - source_path: {原文完整绝对路径}\n   - output_path: {初译稿完整绝对路径}\n   - review_path: {审查报告输出完整绝对路径}\n   - summary: {ROOT}/config/summary.yaml\n   - terms: {ROOT}/config/terms.yaml\n3. 完成 5 轮 7 维度逐段审译（完整忠实还原原著语义），调用 write 将完整审译报告写入 review_path，仅返回单行确认：一审完成（5轮），标注{N}处 | D1=..."
         }
       ]
     }
     ```
   - **【#3 第三级兜底】**：若个别分段未生成 `review/{segment_base}_review.md` 或因复读截断失败，对该分段单独调用 `subagent({ agent: "pi-trans-reviewer", cwd: "{ROOT}", model: "{{PI_REVIEWER_EXPLICIT_FALLBACK}}", thinking: "medium", task: "..." })`（若此前未走 `#2`，先试 `{{PI_REVIEWER_FALLBACK_MODEL}}`）；仍失败则中止回报。
   - 记录至 `logs/delegations.yaml`（`host: "pi"`, `task_type: pass1`, `agent_profile: "pi-trans-reviewer"`）。

3. **第二轮：并发启动本批二审（`pi-trans-applier`，2 个问题单元/批 `edit` + 三级容灾）**
   - **【#1 + 自动 #2】**：确认本批所有 `review/{segment_base}_review.md` 均落盘后，调用 `subagent` 并发执行二审：
     ```json
     {
       "tasks": [
         {
           "agent": "pi-trans-applier",
           "cwd": "{ROOT}",
           "task": "请执行单分段润色二审整合任务（One-Shot 用后即弃模式，仅处理本分段，按 2 个问题单元为 1 批调用 edit 原地改写）：\n1. 首先调用 read 读取权威规则文件：{{WORKSPACE_ROOT}}/.pi/skills/runse-ershen/SKILL.md\n2. 读取 output_path 原译文与 review_path 一审报告，检查或初始化 polished_path 底本与 ERSHEN_CURSOR 游标，按每 2 个问题单元为 1 批调用 edit(path, edits: [...]) 原地替换并在全部完成时移除 ERSHEN_CURSOR：\n   - project_root: {ROOT}\n   - output_path: {初译稿完整绝对路径}\n   - review_path: {一审报告完整绝对路径}\n   - polished_path: {二审输出完整绝对路径}\n3. 完成后仅返回单行确认：二审完成，改写{N}处"
         }
       ]
     }
     ```
   - **【游标复核与 #2 / #3 异构兜底】**：检查本批 `{ROOT}/polished/{segment_base}_polished.md` 均存在且**不含 `<!-- ERSHEN_CURSOR` 残留**：
     - 若某分段 `exit=0` 提前结束且未触发 `#2`，显式传 `model: "{{PI_WRITER_FALLBACK_MODEL}}"` 续传；
     - 若仍残留 `ERSHEN_CURSOR` 或遭 Google 同源拦截，显式切换 **`{{PI_WRITER_EXPLICIT_FALLBACK}}`**从断点续传；仍失败则中止回报。
   - 记录至 `logs/delegations.yaml`（`host: "pi"`, `task_type: pass2`, `agent_profile: "pi-trans-applier"`），再进入下一批。

---

## 批次检查（每批完成后执行）

| 检查项 | 方法 | 异常处理 |
|--------|------|----------|
| 源文件存在且完整 | 检查 `output/{seg}` 存在且**不含 `TRANSLATION_CURSOR`** | 停止，先补齐初译 |
| 输出文件存在且游标清零 | 检查 `polished/{segment_base}_polished.md` 存在且**不含 `ERSHEN_CURSOR`** | 按三级容灾链路断点续传二审 |
| 文件配对 | `review/` 和 `polished/` 一一对应 | 补充处理 |
