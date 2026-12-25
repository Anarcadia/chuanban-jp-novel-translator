# 日语长篇轻小说 AI 翻译工作流套件（`3+1` 编排架构）

> ⭐ **主干推荐版本：Google Antigravity 版（[`editions/antigravity/`](editions/antigravity/README.md)）** — 零复杂中转配置、原生精确模型 ID 调度、开箱即用。
> ✅ **同时已整合：Pi Coding Agent 完整独立版（[`editions/pi/`](editions/pi/README.md)）** — 面向进阶用户，内置 1/4 分批游标断点续传与三级模型容灾链。

这是一套面向长篇日语轻小说翻译的多平台 Agent 编排套件。它完整覆盖 **`.md` / `.txt` / `.epub` 格式自动拆章分段 → 单章串行初翻 → 5 轮 7 维并行一审 → 批量整合二审 → 可选 `+1` 个人专属文风改写 → 三向比对质检 → 标准 EPUB 电子书打包修复** 全流程，并由主控模型担任**译名监督责任 Agent**（支持冷库返场查重、`用户指定: true` 永久锁定保护及全自动模式保守清理汇报）。

---

## 🤖 从 GitHub 安装必读（AI Agent 一键引导初始化）

> **⚠️ 强烈建议通过内置引导 Skill 完成初始化**（勿手动散拷文件）：引导向导会自动帮你完成**平台分流、工作区路径注入、默认翻译模式锁定（精翻/快速）以及可选的 `3+1` 个人文风样本提取定制**。

克隆或下载本仓库后，直接复制下面这段指令发给你的 AI 助手：

```text
请先把本仓库下的引导安装技能 skills/novel-translate-setup 安装到我的技能目录并完整读取 skills/novel-translate-setup/SKILL.md，按其中的交互引导向我依次确认：
1. 我当前使用的宿主平台（默认推荐 Google Antigravity 主干版，或 Pi 版 / 其他预留版位分流）；
2. 我的目标小说翻译工作区目录与初始默认翻译模式（日语精翻版 / 快速翻译版，选定后以后每次新书默认用此模式开翻）；
3. 是否需要我提供「一份小说原文 + 一份我改写的最终版」来对比提取写作风格、定制 3+1 中的 +1 专属改写环节；
确认后请调用 setup_workspace.py 完成一键部署并执行 verify 验收。
```

详细 AI 执行协议见：[AGENT_INSTALL_GUIDE.md](AGENT_INSTALL_GUIDE.md)。

---

## ⭐ 主干推荐：Antigravity 版（`editions/antigravity/`）`3+1` 模型架构

Antigravity 主干版采用原生 `invoke_subagent` **精确模型 ID 调度**，一章一全新独立实例（One-Shot 用后即弃），不再强绑主会话模型：

| 环节 | Subagent Profile | 核心职责 | 日语精翻版（默认 `refined`） | 快速翻译版（`fast`） |
| :--- | :--- | :--- | :--- | :--- |
| **① 初翻** | `agy-trans-writer` | 单章串行初译、术语清理、质检重译 | `Gemini Helium (High)`<br>*(可选 `Gemini Hydrogen (High)`)* | `Gemini Helium (High)`<br>*(可选 `Gemini Hydrogen (High)`)* |
| **② 一审（审核）** | `agy-trans-reviewer` | 5 轮 7 维文学审译、三向质检检测 | `Gemini Carbon (Medium)` | `Gemini Neon (High)` |
| **③ 二审（应用改动）** | `agy-trans-applier` | 按一审报告一次性落盘 `polished/` | `Gemini Helium (Medium)` | `Gemini Helium (Medium)` |
| **④ 专属改写 (`+1`)** | `agy-trans-rewriter` | *(可选定制)* 按用户对照样本提取文风输出 `final/` | **默认关闭（不进入流程）**<br>定制激活后：`Gemini Carbon (Medium)` | **默认关闭（不进入流程）**<br>定制激活后：`Gemini Neon (High)` |

- **全局默认持久化**：在初始化引导中选定「日语精翻版」或「快速翻译版」后，**此后新建每部小说均默认沿用该模式**；翻译途中也可随时口令输入 **“改成快速翻译版”** 或 **“改成日语精翻版”** 即时切换。
- **长篇术语防遗忘防误改**：
  - 交互中用户拍板指定的译名自动标记 **`用户指定: true`**，后续任何自动化 Agent **不可改动、永不退役**，遇矛盾冲突必停下向用户提问放行；
  - 主控在每轮检查点对照冷归档库 `term_notes.yaml` 执行**返场查重**；
  - 每 10 章或常规活跃术语 ≥ 45 条自动触发清理（询问模式报告确认，全自动模式 `auto_execute` 保守清理并汇报明细）。

---

## 📦 多平台版本矩阵（`main` 单主干 + `editions/` 目录）

| 目录 | 平台版本 | 状态 | 定位与特点 |
| :--- | :--- | :---: | :--- |
| [`editions/antigravity/`](editions/antigravity/README.md) | **Google Antigravity 版** | ⭐ **主干推荐 · 已就绪** | **首选版本**：原生精确模型锁模、零中转门槛、`3+1` 编排与完整格式导入导出 |
| [`editions/pi/`](editions/pi/README.md) | **Pi Coding Agent 版** | ✅ **已整合 · 已就绪** | **进阶容灾版**：原生 `subagent` 并发池、1/4 分批游标断点续传、二审 2 单元游标、可配置三级容灾链 |
| [`editions/pi-nsfw/`](editions/pi-nsfw/README.md) | **Pi NSFW 版** | 🚧 **空位预留** | 特种题材 / 深度风格 6 步审改分离扩展位（公开总仓不含敏感提示词） |
| [`editions/proma/`](editions/proma/README.md) | **Proma 版** | 🚧 **空位预留** | 历史 Proma 工作区兼容预留位（建议新用户直接使用 Antigravity 或 Pi 版） |
| [`editions/claude-code/`](editions/claude-code/README.md) | **Claude Code 版** | 🚧 **空位预留** | Claude Code 原生 `Task` 子智能体编排适配版预留位 |
| [`editions/dsh/`](editions/dsh/README.md) | **DSH 版** | 🚧 **空位预留** | DSH 工作台适配版预留位 |

---

## 🛠️ 内置必备格式导入导出工具（零本地私有联动）

完成部署后，在目标工作区根目录可直接调用全套离线格式工具（Antigravity 在 `.agents/skills/`，Pi 在 `.pi/skills/`）：

```bash
# 1. 创建小说项目（自动继承全局默认精翻/快速预设、工作模式与 +1 改写开关）
python3 .agents/skills/fanyi-xiaoshuo/scripts/init_project.py create ./我的小说 我的小说 日语 中文

# 2. 原稿格式导入与自动拆章（支持 .epub / .txt / .md，自动切分超长章节）
python3 .agents/skills/fanyi-xiaoshuo/scripts/prepare_source.py ./我的小说 ./novel.epub --overwrite

# 3. 合并全文 Markdown（自动按 final/ > polished/ > output/ 优先级合并）
python3 .agents/skills/fanyi-xiaoshuo/scripts/merge_output.py ./我的小说

# 4. 一键打包并修复验证标准 EPUB 电子书（输出至 ./我的小说/epub/我的小说_final.epub）
python3 .agents/skills/runse-to-epub/scripts/build_epub.py ./我的小说
```

## 环境依赖

核心流程仅依赖 Python 3.9+ 与 `pyyaml`：

```bash
pip install pyyaml
```
