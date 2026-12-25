# 日语长篇小说翻译工作区总纲（Antigravity `3+1` 编排标准版）

> 本工作区是面向 **Google Antigravity** 环境的长篇轻小说翻译、审改分离润色、术语治理、三向比对质检与标准 EPUB 制作独立工作区。
> 若您尚未完成初始化配置，请先让 AI 助手加载并执行安装部署引导技能：`novel-translate-setup`。

本文件适用于当前翻译工作区根目录（`{{WORKSPACE_ROOT}}`）及其子目录。用户明确指令高于本文件。

---

## 一、工作区三大安全红线

1. **独立上下文沙箱（0 污染边界）**：
   - 本工作区专司长篇小说素材拆章准备、翻译、多维润色、术语管理、质检与 EPUB 打包；严禁跨小说项目混读术语表或审查报告。
2. **原稿安全与可恢复铁律**：
   - 任何覆盖或清理操作必须移入系统回收站或项目内 `.trash_backup/` 可恢复备份区，**严禁对小说原稿与译稿调用永久删除路径**；质检重译前必须生成 `.bak.md` 可恢复副本。
3. **Worker 用后即弃铁律（One-Shot Ephemeral Worker）**：
   - 所有章节初翻、润色一审、润色二审、可选文风改写及质检重译子智能体，均严格执行 **「一任务一全新实例、完成后立即销毁」** 纪律，严禁跨章节或跨环节通过 `send_message` 复用同一子会话。

---

## 二、`3+1` 编排架构与版本边界

| 环节 | Subagent Profile (`.agents/agents/`) | 职责与承接 Skill | 默认状态与模型预设（`日语精翻版` / `快速翻译版`） |
| :--- | :--- | :--- | :--- |
| **① 初翻** | `agy-trans-writer` | 章节初译 `fanyi-xiaoshuo-worker`<br>术语清理 `term-cleanup`<br>质检重译 `shenyue-chongyi` | **默认启用** · 双模式统一 `Gemini Helium (High)`（可选 `Gemini Hydrogen (High)`） |
| **② 一审（审核）** | `agy-trans-reviewer` | 5 轮 7 维一审 `runse-yishen`<br>三向比对检测 `shenyue-jiance` | **默认启用** · 精翻版 `Gemini Carbon (Medium)` / 快速版 `Gemini Neon (High)` |
| **③ 二审（应用改动）** | `agy-trans-applier` | 按一审报告整合 `runse-ershen` | **默认启用** · 双模式统一 `Gemini Helium (Medium)` |
| **④ 专属文风改写（`+1`）** | `agy-trans-rewriter` *(可选定制生成)* | 个人文风改写 `custom-style-rewriter` *(可选定制生成)* | **默认关闭（预留槽位，不进入流程）** · 可在 `novel-translate-setup` 中提供「原文/初译 + 用户改写终稿」样本提取个人文风后激活；若涉及高敏题材或多级异构模型容灾续传，请切换使用 **Pi 独立工作流版** |

- **全局默认预设**：初始化时选定的默认翻译模式（`refined` 日语精翻版 或 `fast` 快速翻译版）保存在 `.agents/skills/fanyi-xiaoshuo/assets/workspace_defaults.yaml`，**每次新建小说项目均自动默认沿用该模式开始翻译**；翻译途中也可随时说出 **“改成快速翻译版”** 或 **“改成日语精翻版”** 即时切换。

---

## 三、标准小说项目工作台账结构（Artifact Schema）

每部小说独立存放于 `{{WORKSPACE_ROOT}}/<书名>/`：

```text
<书名>/
├── source/                        # 日文原稿分章/分段 (.md / .txt，只读，可由 prepare_source.py 从 md/txt/epub 自动拆章生成)
├── output/                        # ① 初翻稿 ({segment_base}.md)
├── review/                        # ② 润色一审报告 ({segment_base}_review.md)
├── polished/                      # ③ 标准润色终稿 ({segment_base}_polished.md)
├── final/                         # ④ [仅启用 +1 专属文风改写时] 个性化改写终稿 ({segment_base}_final.md)
├── epub/                          # 打包产出的成品电子书 (<书名>_final.epub)
├── config/
│   ├── summary.yaml               # 全书概要与风格指南（主进程独占写）
│   ├── terms.yaml                 # 11 类扁平专有术语表（含可选 `用户指定: true` 永久保护字段，保留 `# ═══ 术语表结束 ═══` 哨兵）
│   ├── term_notes.yaml            # 术语关系笔记与退役冷归档库（供主控进程执行返场查重）
│   ├── progress.yaml              # 章节完成进度、默认预设与断点信息（主进程独占写）
│   ├── review_log.yaml            # 三向比对质检分级与重译记录
│   └── agy_worker_models.yaml     # 本项目生效的 Subagent 精确模型预设配置
└── logs/
    ├── delegations.yaml           # One-Shot Worker 派发记录
    └── check_log.yaml             # 批次检查点与回退操作日志
```
