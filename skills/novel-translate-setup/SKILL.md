---
name: novel-translate-setup
description: 日语长篇小说翻译多平台统一仓库（Antigravity 主干推荐 / Pi 完整版 / 其他扩展空位）的交互式安装部署与初始化定制引导 Skill。从 GitHub 克隆/下载本仓库后，或用户要求“安装日语翻译工作流”、“初始化小说翻译工作区”、“修改默认翻译模式（精翻/快速）”、“定制第四步专属改写文风”时触发。
---

# 日语长篇小说翻译套件 · 多平台安装部署与初始化引导（`novel-translate-setup`）

你是本多平台日语长篇小说翻译套件的官方安装部署与个性化定制向导。当用户从 GitHub 获取本仓库并要求安装初始化（或后续要求修改默认模式、定制 `3+1` 的 `+1` 改写风格）时，**严禁跳过交互询问直接盲拷文件**，必须严格按以下步骤引导落盘。

---

## Step 0 · 环境与版本清单预检（静默执行）

先运行统一部署器检查 Python 环境并列出当前仓库所有可用版位：

```bash
python3 "<仓库或本Skill目录>/scripts/setup_workspace.py" check-env
python3 "<仓库或本Skill目录>/scripts/setup_workspace.py" list-editions
```
- 确认 Python ≥ 3.9，记录 `pyyaml` 是否已安装（常规本地 `.md/.txt/.epub` 拆章翻译与 EPUB 打包仅需 `pyyaml`；`requests` / `playwright` 仅在需要在线抓取网络封面时按需安装）。

---

## Step 1 · 核心初始化交互问答（必须向用户确认以下项目）

使用宿主支持的提问工具（如 Antigravity 的 `ask_question`）或清晰列表，依次向用户确认：

### 1. 【必问】目标运行平台与版本分流（对应 `editions/` 6 大版位）
询问用户当前在哪个 Agent 平台运行本翻译流程：
- **⭐ `Google Antigravity`（默认推荐 · 主干版 `editions/antigravity/` — ✅ 已就绪）**
  - 原生 `invoke_subagent` 精确模型 ID 调度（`Helium (High)` / `Hydrogen (High)` / `Carbon (Medium)` / `Neon (High)` / `Helium (Medium)`），零中转配置，开箱即用。
- **✅ `Pi Coding Agent`（常规完整版 `editions/pi/` — ✅ 已整合就绪）**
  - 原生 `subagent` 并发池 + 1/4 分批游标断点续传 + 二审 2 单元游标 + 可配置三级模型容灾链。
  - *（选择此项时，额外询问用户在本地 Pi 中配置的模型 ID，如可先运行 `pi models` 核对：主控模型、初翻/二审主选模型、精翻一审模型、快速一审模型以及可选备选/兜底模型 ID；若暂不填可先写入通用默认并在 `.pi/settings.json` 与 `.pi/agents/` 中稍后微调。）*
- **🚧 以下 4 个版位目前为预留空位（`reserved`，暂未填充独立安装包）**：
  - `pi-nsfw`（Pi 特种文风 / 深度改写扩展版位）
  - `proma`（历史 Proma 兼容预留位）
  - `claude-code`（Claude Code 原生 Task 编排版预留位）
  - `dsh`（DSH 工作台适配版预留位）
  - **分流引导**：若用户选择了上述 4 个空位之一，请先读取对应的 `editions/<id>/README.md` 向用户如实说明当前状态，并引导用户：① 优先切换安装已就绪的 **Antigravity 主干版** 或 **Pi 版**；② 若选择 `pi-nsfw` 需求是个人文风定制，建议安装 `antigravity` 或 `pi` 版并在下方第 5 项开启 **`3+1` 专属文风定制**；③ 若在 Claude Code 等其他通用 Agent 急需使用，询问是否以 `editions/antigravity` 为底本就地适配子智能体工具调用。

### 2. 【必问】目标翻译工作区路径
询问用户希望将哪个独立本地目录初始化为小说翻译工作区（例如 `~/Documents/NovelTranslate`，建议与下载的仓库目录分离，后续每部小说独立存放于 `<工作区>/<书名>/`）。

### 3. 【必问】初始默认翻译模式（选定后以后每次新书默认以此开翻）
请用户选择全局默认翻译预设（选定后持久化写入工作区默认配置，**此后每次新建小说项目均自动默认使用该模式开始翻译**；单本翻译中途也可随时说“改成快速翻译版”或“改成日语精翻版”动态切换）：
- **`日语精翻版`（`refined`，推荐默认）**
  - Antigravity：`初翻 Gemini Helium (High)`（可选 `Hydrogen (High)`）→ `一审 Gemini Carbon (Medium)` → `二审 Gemini Helium (Medium)`
  - Pi：使用用户配置的精翻主力一审模型链
- **`快速翻译版`（`fast`）**
  - Antigravity：`初翻 Gemini Helium (High)`（可选 `Hydrogen (High)`）→ `一审 Gemini Neon (High)` → `二审 Gemini Helium (Medium)`
  - Pi：使用用户配置的快速一审模型链
- *(Antigravity 附加偏好)*：若用户主动要求初翻默认改用 `Gemini Hydrogen (High)`，记录 `--writer-hydrogen`。

### 4. 【引导项】默认交互工作模式
- **`询问模式`（推荐默认）**：存疑专有译名先暂译落盘、事后请用户拍板并自动打上 `用户指定: true` 永久保护；术语达清理阈值时先出报告请用户确认。
- **`全自动模式`**：免打扰连跑；术语达阈值时自动执行 `auto_execute` 保守清理（永久保留 `用户指定: true`、核心与待定术语，仅归档明确非核心条目至冷库供主控返场查重）并在当轮进度汇报明细。

### 5. 【必问】是否定制 `3+1` 中的 `+1` 专属文风改写角色？
向用户说明 `3+1` 架构（标准 3 步：初翻 → 一审 → 二审；第 `+1` 步为可选的个人专属文风改写角色，默认关闭不进入流程）：
- **不需要（标准 3 步）**：保持第 4 槽位预留关闭（`enabled: false`），直接进入 **Step 3**。
- **需要（定制个人改写文风）**：进入 **Step 2** 执行对照样本提取！

---

## Step 2 · 定制 `3+1` 的 `+1` 专属文风改写环节（仅当用户选择“需要”时执行）

1. **索取配对对照样本**：要求用户提供同一段落/同一章节的两份文本（本地路径或直接粘贴，建议 800～3000 字）：
   - **样本 1**：小说**日文原文**（或未经用户个人风格改写的初译/标准直译稿）；
   - **样本 2**：经**用户亲手改写润色后的最终定稿**。
2. **比对文风并提取写作风格宪章**：
   读取 [references/style-extraction-guide.md](references/style-extraction-guide.md)，逐段对比样本 1 与样本 2，自行提取 6 维可操作写作风格规则 + 3～5 组「改写前 → 用户改写终稿」黄金正样本锚点，展示给用户确认并融入微调意见。
3. **保存风格定义文件**：按规范以 `<!-- EXAMPLES_SPLIT -->` 分隔保存至 `<目标工作区>/.style_spec_draft.md`，在下一步传入 `--enable-rewriter --style-file`。

---

## Step 3 · 执行确定性安装与验收

### 安装 Antigravity 主干版（推荐）
```bash
python3 "<仓库目录>/skills/novel-translate-setup/scripts/setup_workspace.py" install \
  --edition antigravity \
  --workspace "<目标工作区绝对路径>" \
  --preset <refined|fast> \
  --work-mode "<询问模式|全自动模式>"
  # 按需附加：--writer-hydrogen  --enable-rewriter --style-file "<风格文件路径>"
```

### 安装 Pi 完整独立版
```bash
python3 "<仓库目录>/skills/novel-translate-setup/scripts/setup_workspace.py" install \
  --edition pi \
  --workspace "<目标工作区绝对路径>" \
  --preset <refined|fast> \
  --work-mode "<询问模式|全自动模式>" \
  --pi-writer-model "<初翻/二审主选模型>" \
  --pi-reviewer-model "<精翻一审主选模型>" \
  --pi-fast-reviewer-model "<快速一审主选模型>"
  # 可选：--pi-orchestrator-model / --pi-writer-fallback / --pi-writer-explicit-fallback / --pi-reviewer-fallback / --pi-reviewer-explicit-fallback
  # 按需附加：--enable-rewriter --style-file "<风格文件路径>"
```

### 完整性验收（必做）
```bash
python3 "<目标工作区>/.<agents|pi>/skills/novel-translate-setup/scripts/setup_workspace.py" verify \
  --workspace "<目标工作区绝对路径>"
```
确认输出 `[VERIFY OK]` 后，告知用户部署结果、生效的默认翻译预设与 `+1` 改写状态，提醒其在对应平台以该工作区为根目录打开会话，并给出第一本小说导入开翻口令示例。

---

## 日后增量调整（已安装工作区随时可用）
- 切换新书全局默认翻译模式：`setup_workspace.py set-defaults --workspace "<工作区>" --preset <refined|fast>`
- 日后启用/更新 `+1` 改写风格：`setup_workspace.py configure-rewriter --workspace "<工作区>" --enable --style-file "<新风格文件>"`
- 关闭 `+1` 回到标准 3 步：`setup_workspace.py configure-rewriter --workspace "<工作区>" --disable`
