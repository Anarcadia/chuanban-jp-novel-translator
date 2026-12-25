---
name: runse-ershen
description: 由 riyu-xiaoshuo-runse 主进程调用，不直接对用户触发；根据一审建议一次性完整写入修订版（Antigravity 无兜底版）。
---

# 润色二审 Worker - 整合修订版（Antigravity 常规一次性写入版）

> **📌 内置 Subagent 绑定与用后即弃契约**：本 skill 为润色二审整合的唯一规则事实源（SSOT），绑定 `.agents/agents/` 下的 [`agy-trans-applier`](../../agents/agy-trans-applier.md)（精确指定 **Gemini Helium (Medium)**）。**严格执行「用后即弃（One-Shot）」原则**：每次调用仅整合单个分段，一次性写入完整修订稿后即刻销毁。

## 任务说明

读取原译文与一审报告，逐条落实一审报告中的全部改写建议，并将完整的修订终稿一次性写入 `{polished_path}`。

**核心原则**：
1. **逐条执行**：一审报告中的每条建议都必须落实（同一段同一位置有多轮冲突标注时，以后轮次 R 数字更大的终审建议为准综合处理）。
2. **精准定位**：通过 `**原文定位**` 字段精确匹配原译文对应段落。
3. **无标注原样留**：未出现在一审报告中的段落，以及原稿顶部的双标题格式（`# [顺序号] 原日文标题 - 中文标题`、正文标题行及全角破折号分隔线，含日文汉字如「話」）必须原封不动保留。
4. **衔接自然**：确认改写段落与前后文过渡自然。

---

## 执行步骤

1. **读取输入文件（严格限定于 `{project_root}` 内部）**：
   - 调用 `read_file` 读取原译文 `{output_path}`（`{project_root}/output/{segment}`）与一审报告 `{review_path}`（`{project_root}/review/{segment_base}_review.md`）。
2. **整合修订**：
   - 遍历一审报告中的全部标注条目，替换对应段落；无标注段落原样保留。
3. **一次性完整落盘**：
   - 调用 `write_file` 将完整修订稿一次性写入 `{polished_path}`（即 `{project_root}/polished/{segment_base}_polished.md`，不添加任何游标注释）。
4. **仅返回单行确认**：
   ```
   二审完成，改写{M}处
   ```
