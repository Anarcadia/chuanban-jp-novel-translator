# 译文审阅详细工作流（Antigravity 常规无兜底版）

## 阶段一：批量三向检测（`agy-trans-reviewer`，精确模型 ID，用后即弃）

### 1. 初始化
```bash
python3 {{WORKSPACE_ROOT}}/.agents/skills/yi-wen-shen-yue/scripts/init_review.py "<项目路径>"
```

### 2. 检测流程与 One-Shot 派发
1. 扫描 `polished/` 目录下的 `*_polished.md`（兼容 `*_polished.txt`），得到分段基础名 `segment_base`，匹配 `source/` 与 `output/` 对应文件。
2. 每批最多 5 个分段并行，在同一轮发起原生 `invoke_subagent`（`Model` 按当前 `active_preset` 精确传入：日语精翻版 `"Gemini Carbon (Medium)"` / 快速翻译版 `"Gemini Neon (High)"`）：
   ```json
   {
     "TypeName": "agy-trans-reviewer",
     "Model": "Gemini Carbon (Medium)",
     "Role": "Segment {segment_base} QA Reviewer",
     "Prompt": "请执行单分段三向比对质检任务（One-Shot 用后即弃模式，仅检测本分段）：\n1. 首先调用 read_file 读取权威规则文件：{{WORKSPACE_ROOT}}/.agents/skills/shenyue-jiance/SKILL.md\n2. 严格对照以下文件执行三向比对：\n   - segment: {segment}\n   - segment_base: {segment_base}\n   - source_path: {ROOT}/source/{segment}\n   - translated_path: {ROOT}/output/{segment_base}.md\n   - polished_path: {ROOT}/polished/{segment_base}_polished.md\n   - terms_path: {ROOT}/config/terms.yaml\n3. 按规范格式直接返回本分段的 YAML 检测结果。"
   }
   ```
3. 收集检测报告写入 `config/review_log.yaml` 与 `logs/delegations.yaml`（`host: "antigravity"`, `runner: "invoke_subagent"`, `preset: "refined"|"fast"`, `model: "<实际精确模型ID>"`）。

---

## 阶段二：主进程自动决策

```python
for segment_base in all_segments:
    if has_critical or has_medium:
        需要重译
    elif low_count >= 3:
        需要重译
    elif low_count <= 2:
        接受（跳过重译）
```

---

## 阶段三：自动重译修复（`agy-trans-writer`，精确模型 ID，用后即弃）

对 `retranslate_list` 中的每个问题分段 `segment_base`，各自发起 1 个全新的原生 `invoke_subagent`（双模式统一默认 `"Gemini Helium (High)"`，若指定 Hydrogen 则传 `"Gemini Hydrogen (High)"`）：

```json
{
  "TypeName": "agy-trans-writer",
  "Model": "Gemini Helium (High)",
  "Role": "Segment {segment_base} Retranslator",
  "Prompt": "请执行单分段质检重译修复任务（One-Shot 用后即弃模式，仅重译本分段）：\n1. 首先调用 read_file 读取权威规则文件：{{WORKSPACE_ROOT}}/.agents/skills/shenyue-chongyi/SKILL.md\n2. 先将原润色稿备份至 backup_path（若尚未存在），再针对审阅发现的问题重新润色并调用 write_file 一次性写入 output_path：\n   - segment: {segment}\n   - segment_base: {segment_base}\n   - source_path: {ROOT}/source/{segment}\n   - translated_path: {ROOT}/output/{segment_base}.md\n   - output_path: {ROOT}/polished/{segment_base}_polished.md\n   - backup_path: {ROOT}/polished/{segment_base}_polished.bak.md\n   - terms_path: {ROOT}/config/terms.yaml\n   - 问题描述: {问题详情}\n3. 完成后仅返回单行修复确认。"
}
```

每个重译实例完成后立即更新 `config/review_log.yaml` 与 `logs/delegations.yaml`（`runner: "invoke_subagent"`, `preset: "refined"|"fast"`, `model: "<实际精确模型ID>"`），严禁复用已完成实例。
