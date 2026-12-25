# 译文审阅详细工作流（Pi 原生完整独立版）

## 阶段一：批量三向检测（`pi-trans-reviewer`，用后即弃）

### 1. 初始化
```bash
python3 {{WORKSPACE_ROOT}}/.pi/skills/yi-wen-shen-yue/scripts/init_review.py "<项目路径>"
```

### 2. 检测流程与 One-Shot 派发
1. **扫描段落与对齐文件名**：
   - 读取 `polished/` 目录下的 `*_polished.md`（兼容 `*_polished.txt`），得到分段基础名 `segment_base`（去掉 `_polished.md` 后缀）。
   - 在 `source/` 目录下匹配对应的源文件 `segment`（`{segment_base}.md` 或 `{segment_base}.txt`）。
   - 在 `output/` 目录下匹配对应的初译文件（优先 `{segment_base}.md`，兼容旧版 `{segment_base}_translated.md`）。
2. **分批并发审阅**：每批最多 4～5 个分段，通过 `subagent` 的 `tasks` 并发池调用 `pi-trans-reviewer`：
   ```json
   {
     "tasks": [
       {
         "agent": "pi-trans-reviewer",
         "cwd": "{ROOT}",
         "task": "请先调用 read 读取 {{WORKSPACE_ROOT}}/.pi/skills/shenyue-jiance/SKILL.md，按规则对分段 {segment_base} 执行三向比对（用后即弃）：segment={segment}，segment_base={segment_base}，source_path={ROOT}/source/{segment}，translated_path={ROOT}/output/{segment_base}.md，polished_path={ROOT}/polished/{segment_base}_polished.md，terms_path={ROOT}/config/terms.yaml。按规范直接返回本分段的 YAML 检测结果。"
       }
     ]
   }
   ```
   *(若某分段经 `#1` 与 `#2` 自动互备仍失败，显式指定 `model: "{{PI_REVIEWER_EXPLICIT_FALLBACK}}"` 补测 1 次。)*
3. **收集结果**：主进程收集返回的 YAML 检测报告，写入 `config/review_log.yaml` 与 `logs/delegations.yaml`（`host: "pi"`）。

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

## 阶段三：自动重译修复（`pi-trans-writer`，用后即弃）

对 `retranslate_list` 中的每个问题分段 `segment_base`，**各自拉起 1 个全新的 `pi-trans-writer` 实例**：

```json
{
  "agent": "pi-trans-writer",
  "cwd": "{ROOT}",
  "task": "请先调用 read 读取 {{WORKSPACE_ROOT}}/.pi/skills/shenyue-chongyi/SKILL.md，按规则重译修复分段 {segment_base}（用后即弃）：先检查 {ROOT}/polished/{segment_base}_polished.bak.md 是否存在（不存在则备份原润色稿，已存在则不覆盖并以此作为原润色稿参照），再对照 source_path={ROOT}/source/{segment}、translated_path={ROOT}/output/{segment_base}.md、terms_path={ROOT}/config/terms.yaml 修复问题（{问题详情}）并调用 write 写入 output_path={ROOT}/polished/{segment_base}_polished.md，完成后仅返回单行修复确认。"
}
```
*(若经 `#1` 与 `#2` 自动互备仍因通道阻断或异常失败，显式传入 `model: "{{PI_WRITER_EXPLICIT_FALLBACK}}", thinking: "low"` 完成修复。)*

每个重译实例完成后立即更新 `config/review_log.yaml` 与 `logs/delegations.yaml`。
