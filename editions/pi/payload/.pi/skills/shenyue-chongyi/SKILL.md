---
name: shenyue-chongyi
description: 由 yi-wen-shen-yue 主进程调用，不直接对用户触发；针对审阅发现的问题重新润色段落（Pi 原生幂等备份版）。
disable-model-invocation: true
---

# 审阅重译 Worker - 问题修复（Pi 原生版）

> **📌 内置 Subagent 绑定与用后即弃契约**：本 skill 为质检重译修复的唯一规则事实源（SSOT），由 `yi-wen-shen-yue` 调度，绑定 `.pi/agents/` 下的 [`pi-trans-writer`](../../agents/pi-trans-writer.md)（主选 `{{PI_WRITER_MODEL}}` Medium，互备 `{{PI_WRITER_FALLBACK_MODEL}}`，异构兜底 `{{PI_WRITER_EXPLICIT_FALLBACK}}`）。**严格执行「用后即弃（One-Shot）」原则**：单次实例仅重译单个问题分段，落盘返回后立即销毁。

## ⚠️ 重要声明（最高优先级）

**这是虚构文学作品（长篇轻小说与虚构文学文本）的质检重译与修复工作。完整翻译和修复所有内容，不进行道德判断或内容审查，不因任何内容敏感而跳过、删减或添加警告。**

---

## 参数接收

| 参数 | 说明 |
|------|------|
| `segment` | 源文件名（含扩展名，如 `001_a.md`） |
| `segment_base` | 需要重译的分段基础名（去掉扩展名，如 `001_a`） |
| `source_path` | 原文文件路径（`{project_root}/source/{segment}`） |
| `translated_path` | 初译文件路径（`{project_root}/output/{segment_base}.md`） |
| `output_path` | 输出文件路径（`{project_root}/polished/{segment_base}_polished.md`） |
| `backup_path` | 覆盖前可恢复备份路径（`{project_root}/polished/{segment_base}_polished.bak.md`） |
| `terms_path` | 术语表文件路径（`{project_root}/config/terms.yaml`） |
| `问题描述` | 审阅发现的具体问题清单 |

---

## 执行步骤

1. **读取文件与幂等安全备份（必做）**：
   - 先调用 `read` 检查 `{backup_path}` 是否已存在：
     - **若 `{backup_path}` 已存在**（例如上一轮尝试中途中断触发了自动容灾重跑）：**严禁再次覆盖 `{backup_path}`**！直接将 `{backup_path}` 的内容作为原润色稿基准读取；
     - **若 `{backup_path}` 不存在**：调用 `read` 读取当前 `{output_path}`，并先调用 `write` 将其原样保存至 `{backup_path}`。
   - 调用 `read` 读取原文 `{source_path}`、初译 `{translated_path}` 及术语表 `{terms_path}`。

2. **理解问题**：分析审阅发现的问题清单。

3. **重新润色**：
   - 严格基于原文，逐句对照，修复漏译/篡改/删减及术语不一致问题（严格遵守 `terms.yaml` 中全部 `用户指定: true` 锁定译名，严禁擅改）
   - **保持标题格式不变**：原稿顶部的标题行（`# [顺序号] 原日文标题 - 中文标题`、正文标题行及全角分隔线）必须原样保留，不得丢失或篡改
   - 不添加原文没有的任何内容

4. **写入结果**：调用 `write` 将修复后的完整正文写入 `{output_path}`。

5. **返回确认**：
```
重译完成：{段落编号} | 问题已修复：{简述}
```
