# 润色工作流详细步骤（Antigravity 常规无兜底版）

## 阶段A: 上下文与模型预设确认

1.  若 `{项目}/config/agy_worker_models.yaml` 不存在，从 `{{WORKSPACE_ROOT}}/.agents/skills/riyu-xiaoshuo-runse/assets/default_worker_models.yaml` 复制。
2.  按 `active_preset`（或用户当前切换指令）解析原生 `invoke_subagent` 精确模型 ID：
    
    -   **日语精翻版（**`refined`**，默认）**：
        
        -   一审（`runse_yishen`）：`agy-trans-reviewer` → `"Gemini Carbon (Medium)"`
        -   二审（`runse_ershen`）：`agy-trans-applier` → `"Gemini Helium (Medium)"`
    -   **快速翻译版（**`fast`**，用户说“改成快速翻译版”时切换并写回** `agy_worker_models.yaml`**）**：
        
        -   一审（`runse_yishen`）：`agy-trans-reviewer` → `"Gemini Neon (High)"`
        -   二审（`runse_ershen`）：`agy-trans-applier` → `"Gemini Helium (Medium)"`

---

## 阶段B: 批量润色（每批最多 5 个分段，批次内并行，批次间串行）

1.  **扫描待处理分段**：对比 `output/` 与 `polished/`，将尚未生成 `{segment_base}_polished.md` 的分段归入 `todo`，按每批最多 5 个切分。
2.  **第一轮：并行启动本批一审（**`agy-trans-reviewer`**，精确模型 ID）**
    在同一轮工具调用中，对本批每个分段发起一次原生 `invoke_subagent`（`Model`：日语精翻版传 `"Gemini Carbon (Medium)"`，快速翻译版传 `"Gemini Neon (High)"`）：
    
    ```json
    {
      "TypeName": "agy-trans-reviewer",
      "Model": "Gemini Carbon (Medium)",
      "Role": "Segment {segment_base} Reviewer",
      "Prompt": "请执行单分段润色一审任务（One-Shot 用后即弃模式，仅审阅本分段）：\n1. 首先调用 read_file 读取权威规则文件：{{WORKSPACE_ROOT}}/.agents/skills/runse-yishen/SKILL.md\n2. 仅允许读取当前项目 {ROOT} 下的以下文件：\n   - project_root: {ROOT}\n   - source_path: {原文完整绝对路径}\n   - output_path: {初译稿完整绝对路径}\n   - review_path: {审查报告输出完整绝对路径}\n   - summary: {ROOT}/config/summary.yaml\n   - terms: {ROOT}/config/terms.yaml\n3. 完成 5 轮 7 维度逐段审译，调用 write_file 将完整审译报告写入 review_path，仅返回单行确认：一审完成（5轮），标注{N}处 | D1=..."
    }
    ```
    
    确认本批所有 `review/{segment_base}_review.md` 均生成非空（若有失败不重试，直接中止汇报），记录 `logs/delegations.yaml`（`host: "antigravity"`, `runner: "invoke_subagent"`, `preset: "refined"|"fast"`, `agent_profile: "agy-trans-reviewer"`, `model: "<实际精确模型ID>"`）。
3.  **第二轮：并行启动本批二审（**`agy-trans-applier`**，**`"Gemini Helium (Medium)"`**，一次性完整写入）**
    在同一轮工具调用中，对本批每个分段发起一次原生 `invoke_subagent`：
    
    ```json
    {
      "TypeName": "agy-trans-applier",
      "Model": "Gemini Helium (Medium)",
      "Role": "Segment {segment_base} Applier",
      "Prompt": "请执行单分段润色二审整合任务（One-Shot 用后即弃模式，仅处理本分段，一次性完整写入）：\n1. 首先调用 read_file 读取权威规则文件：{{WORKSPACE_ROOT}}/.agents/skills/runse-ershen/SKILL.md\n2. 读取 output_path 原译文与 review_path 一审报告，逐条落实全部改写建议（无标注段落与顶部标准双标题行原封不动保留），调用 write_file 一次性完整写入 polished_path：\n   - project_root: {ROOT}\n   - output_path: {初译稿完整绝对路径}\n   - review_path: {一审报告完整绝对路径}\n   - polished_path: {二审输出完整绝对路径}\n3. 完成后仅返回单行确认：二审完成，改写{N}处"
    }
    ```
    
    确认本批所有 `polished/{segment_base}_polished.md` 均生成非空（失败则中止汇报），记录 `logs/delegations.yaml`（`host: "antigravity"`, `runner: "invoke_subagent"`, `preset: "refined"|"fast"`, `agent_profile: "agy-trans-applier"`, `model: "Gemini Helium (Medium)"`），按需清理本批已完成子会话后再进入下一批。
