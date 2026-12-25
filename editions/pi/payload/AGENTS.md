# 日语长篇小说翻译工作区总纲（Pi Coding Agent 完整独立版）

> 本工作区是面向 **Pi Coding Agent** 环境的日语长篇轻小说翻译、审改分离润色、分批游标断点续传、三级模型容灾、术语治理、三向比对质检与标准 EPUB 制作独立工作区。
> 若您尚未完成初始化配置，请先让 AI 助手加载并执行引导安装技能：`novel-translate-setup`。

本文件适用于当前翻译工作区根目录（`{{WORKSPACE_ROOT}}`）及其子目录。用户明确指令高于本文件。

---

## 一、工作区三大安全红线

1. **独立上下文沙箱**：专司长篇小说翻译、润色、质检与 EPUB 打包，严禁跨小说项目混读术语表或审查报告。
2. **原稿安全与可恢复铁律**：任何清理/覆盖操作必须移入系统回收站或项目内 `.trash_backup/` 可恢复备份区，严禁永久删除原稿；质检重译前必须生成并保护 `.bak.md` 幂等备份。
3. **Worker 用后即弃铁律（One-Shot Ephemeral Worker）**：所有章节初翻、一审、二审、可选 `+1` 文风改写与质检重译均通过 Pi 原生 `subagent` 工具（`single` / `tasks`）一任务一全新实例执行，完成后立即销毁。

---

## 二、`3+1` Pi 原生编排架构（含游标断点续传与三级容灾）

| 环节 | Subagent Profile (`.pi/agents/`) | 核心机制 | 模型槽位（可在初始化或 `pi_worker_models.yaml` 自由定制） |
| :--- | :--- | :--- | :--- |
| **① 初翻** | `pi-trans-writer` | **1/4 分批 `edit` 落盘** + `TRANSLATION_CURSOR` 游标断点续传；承接初译、术语清理、质检重译 | 主 `{{PI_WRITER_MODEL}}` → 备 `{{PI_WRITER_FALLBACK_MODEL}}` → 兜底 `{{PI_WRITER_EXPLICIT_FALLBACK}}` |
| **② 一审（审核）** | `pi-trans-reviewer` | 5 轮 7 维度逐段审译 + 三向质检检测（物理剥夺 `edit`/`bash` 权限） | 精翻主 `{{PI_REVIEWER_MODEL}}` / 快速主 `{{PI_FAST_REVIEWER_MODEL}}` → 备 `{{PI_REVIEWER_FALLBACK_MODEL}}` → 兜底 `{{PI_REVIEWER_EXPLICIT_FALLBACK}}` |
| **③ 二审（应用改动）** | `pi-trans-applier` | **2 问题单元/批 `edit` 原地整合** + `ERSHEN_CURSOR` 断点续传 | 主 `{{PI_WRITER_MODEL}}` → 备 `{{PI_WRITER_FALLBACK_MODEL}}` → 兜底 `{{PI_WRITER_EXPLICIT_FALLBACK}}` |
| **④ 专属文风改写 (`+1`)** | `pi-trans-rewriter` *(可选定制)* | 默认关闭不进入流程；通过 `novel-translate-setup` 提供「原文 + 用户改写终稿」对比提取后激活 | 默认关闭；定制激活后输出 `final/{segment_base}_final.md` |

> *如需特种题材/成人向 6 步审改分离深度改写流程，请关注统一仓库预留的 `editions/pi-nsfw/` 独立版本位。*

---

## 三、标准小说项目目录结构

```text
<书名>/
├── source/                        # 日文原稿分章/分段 (.md / .txt，只读)
├── output/                        # ① 初译稿 ({segment_base}.md；完稿无游标残留)
├── review/                        # ② 润色一审报告 ({segment_base}_review.md)
├── polished/                      # ③ 标准润色终稿 ({segment_base}_polished.md；完稿无游标残留)
├── final/                         # ④ [仅启用 +1 专属文风改写时] 个性化改写终稿 ({segment_base}_final.md)
├── epub/                          # 成品电子书 (<书名>_final.epub)
├── config/
│   ├── summary.yaml               # 全书概要与风格指南（主进程独占写）
│   ├── terms.yaml                 # 11 类扁平专有术语表（含可选 `用户指定: true` 永久保护字段，保留 `# ═══ 术语表结束 ═══` 哨兵）
│   ├── term_notes.yaml            # 术语关系笔记与退役冷归档库（供主控进程执行返场查重）
│   ├── progress.yaml              # 章节完成进度、默认预设与断点信息（主进程独占写）
│   ├── review_log.yaml            # 三向比对质检分级与重译记录
│   └── pi_worker_models.yaml      # 本项目生效的 Pi 三级容灾模型配置
└── logs/
    ├── delegations.yaml           # One-Shot Worker 派发记录（含 host: "pi"）
    └── check_log.yaml             # 批次检查点与回退操作日志
```
