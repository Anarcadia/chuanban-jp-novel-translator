---
name: custom-style-rewriter
description: 由主进程在阶段二 Step 3.5（或用户指定按个人文风改写润色稿时）调用，不直接对普通问答触发；基于用户提供的「原文/初译稿 vs 亲手改写终稿」对比提取出的专属写作风格宪章，将 polished/ 标准润色稿重塑输出至 final/。
---

# 专属文风改写 Worker（`3+1` 第 ④ 环节 · 用户样本定制版）

> **📌 内置 Subagent 绑定与用后即弃契约**：本 skill 由 `novel-translate-setup` 根据用户提供的配对对照样本自动提取生成，绑定 `.agents/agents/` 下的 [`agy-trans-rewriter`](../../agents/agy-trans-rewriter.md)（日语精翻版 **Gemini Carbon (Medium)** / 快速翻译版 **Gemini Neon (High)**）。**严格执行「用后即弃（One-Shot）」原则**：单次调用仅处理单个分段，一次性完整写入 `{final_path}` 后即刻销毁。

---

## 输入参数（由主进程在 Prompt 中传入）

| 参数 | 说明 |
|------|------|
| `project_root` | 项目根目录绝对路径 |
| `source_path` | 日文原文完整绝对路径（用于拿捏分寸时核对原意，防过度发挥） |
| `polished_path` | 输入的标准润色终稿路径（`{project_root}/polished/{segment_base}_polished.md`） |
| `final_path` | 输出的专属文风终稿路径（`{project_root}/final/{segment_base}_final.md`） |
| `terms_path` | 术语表路径（`{project_root}/config/terms.yaml`，含 `用户指定: true` 锁定译名） |

---

## 一、用户专属写作风格宪章（由引导向导从对照样本提取）

{{STYLE_CHARTER_BODY}}

---

## 二、典型「改写前 → 改写后」黄金正样本锚点（Few-Shot Anchors）

{{STYLE_FEW_SHOT_EXAMPLES}}

---

## 三、执行步骤与铁律

1. **读取上下文**：调用 `read_file` 读取 `{polished_path}`、`{terms_path}`（以及必要时核对 `{source_path}`）。
2. **逐段文风重塑**：
   - 严格按照上方《用户专属写作风格宪章》的句法节奏、叙事腔调、对话口吻、词汇张力与高频变换规则重写正文，向黄金正样本的质感看齐；
   - **严守底线**：不发明剧情、不删减有效情节信息、不改变角色行为逻辑；
   - **译名红线**：严格保持 `terms.yaml` 中所有专有译名一致（尤其带 `用户指定: true` 的条目严禁改动一字）；
   - **保留标准头部**：原封不动保留文件顶部的 `# [顺序号] 原日文标题 - 中文标题` 双标题与 `──────────────` 分隔线。
3. **一次性完整落盘**：调用 `write_file` 将完整终稿写入 `{final_path}`（不留任何断点游标或批注说明）。
4. **单行极简返回**：`✓ 第四步专属文风改写完成 | {segment_base}_final.md 已落盘`
