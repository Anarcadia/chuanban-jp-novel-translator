---
name: custom-style-rewriter
description: 由主进程在阶段二二审完成后（仅当 stage4_stylistic_rewriter.enabled == true 时）调用；基于用户提供的「原文/初译稿 vs 亲手改写终稿」对比提取出的专属写作风格宪章，将 polished/ 标准润色稿重塑输出至 final/（Pi 原生版）。
---

# 专属文风改写 Worker（Pi 原生版 · `3+1` 第 ④ 环节）

> **📌 内置 Subagent 绑定与用后即弃契约**：本 skill 由 `novel-translate-setup` 根据用户对照样本提取生成，绑定 `.pi/agents/` 下的 [`pi-trans-rewriter`](../../agents/pi-trans-rewriter.md)。**严格执行「用后即弃（One-Shot）」原则**：单次调用仅处理单个分段，完成后即刻销毁。

---

## 输入参数

| 参数 | 说明 |
|------|------|
| `project_root` | 项目根目录绝对路径 |
| `source_path` | 日文原文绝对路径（按需核对原意） |
| `polished_path` | 输入的标准润色终稿（`{project_root}/polished/{segment_base}_polished.md`） |
| `final_path` | 输出的专属文风终稿（`{project_root}/final/{segment_base}_final.md`） |
| `terms_path` | 术语表路径（`{project_root}/config/terms.yaml`，含 `用户指定: true` 锁定译名） |

---

## 一、用户专属写作风格宪章（由引导向导从对照样本提取）

{{STYLE_CHARTER_BODY}}

---

## 二、典型「改写前 → 改写后」黄金正样本锚点（Few-Shot Anchors）

{{STYLE_FEW_SHOT_EXAMPLES}}

---

## 三、执行步骤

1. 调用 `read` 读取 `{polished_path}`、`{terms_path}`（必要时核对 `{source_path}`）。
2. 逐段按上方《用户专属写作风格宪章》重塑行文质感；严禁发明/删减原著事实剧情；100% 遵守 `terms.yaml` 中所有专有译名（尤其 `用户指定: true` 锁定条目）；保留顶部标准双标题与分隔线。
3. 调用 `write` 一次性完整写入 `{final_path}`，仅返回单行确认：`✓ 第四步专属文风改写完成 | {segment_base}_final.md 已落盘`。
