# 翻译小说 Skills 工作流

日语长篇小说翻译、润色、审阅的完整 Claude Code Skills 系统。

> ⚠️ **运行环境约束**
> - **仅兼容 Claude Code**：整套工作流依赖 Claude Code 的 `Task(subagent_type, prompt, model)` sub-agent 机制，**不兼容** OpenAI Codex CLI / Cursor / Cline / Continue 等其他 Agent。
> - **Windows 用户**：所有文档命令以 `python3` 书写。若你的 Windows 上 `python3` 不在 PATH，请改用 `python` 或 `py -3`。脚本本身已用 `pathlib`，路径分隔符跨平台无碍。
> - **首次部署后**：建议先跑 `python3 verify.py` 自检，确认包完整且脚本可执行。

本次更新保留原有 Claude Code Skills 架构和 skill 名称，同时补入新版素材准备与 ePub 能力：可以直接读取 `.md`、`.txt`、`.epub` 小说文件，自动抽取章节、判断长度并把超长章节实际拆成翻译单元，然后写入 `source/` 和 `progress.yaml`。后续翻译仍沿用主调度 + 单章 sub-agent 严格串行执行的原有模式。

建议精翻模型使用 `claude-opus-4.6`，日常翻译模型使用 `DeepSeek-v4-pro`。`DeepSeek-V4-Pro` 必须使用官方 API、官方源的第三方中转 API，或者 OpenRouter 提供的非 SiliconFlow 供应商源；否则容易在翻译过程中撞到审核，出现拒绝翻译的状况。其他模型不保证翻译质量，也不保证长篇串行流程稳定。

## 工作流概览

```
1. prepare_source / chai-fen-sao-miao (素材准备 / 拆分章节)
         ↓
2. fanyi-xiaoshuo         (逐章翻译)
         ↓
3. fenbu-gaiyao           (分部概要)
         ↓
4. riyu-xiaoshuo-runse    (批量润色)
         ↓
5. yi-wen-shen-yue        (审阅+自动重译)
         ↓
6. 生成最终文档 (EPUB/TXT)
```

## Skills 清单

### 主入口 Skills

| Skill | 触发词 | 功能 |
|-------|--------|------|
| chai-fen-sao-miao | 拆分扫描、拆分章节 | 扫描小说结构并拆分章节 |
| fanyi-xiaoshuo | 翻译小说、长篇翻译 | 主调度：素材准备、逐章翻译、术语管理、断点续翻 |
| fenbu-gaiyao | 分部概要、生成概要 | 每5段生成500字情节概括 |
| riyu-xiaoshuo-runse | 润色、日语润色 | 主调度：审改分离的两轮润色 |
| yi-wen-shen-yue | 审阅译文、翻译质检 | 主调度：三向比对+自动重译 |
| term-cleanup | 清理术语、术语整理 | 智能清理术语表（≤35条） |

### Worker Skills（由主入口调用，不直接触发）

| Skill | 调用者 | 功能 |
|-------|--------|------|
| fanyi-xiaoshuo-worker | fanyi-xiaoshuo | 单章翻译执行 |
| runse-yishen | riyu-xiaoshuo-runse | 一审：逐段标注问题 |
| runse-ershen | riyu-xiaoshuo-runse | 二审：按标注改写 |
| shenyue-jiance | yi-wen-shen-yue | 三向比对检测问题 |
| shenyue-chongyi | yi-wen-shen-yue | 问题段落重译 |

## 核心架构

### 主调度 + Sub-agent 架构

```
主对话（轻量调度）
    │
    ├─→ 章节1 sub-agent
    ├─→ 章节2 sub-agent
    └─→ ...
```

- **主对话**：仅负责初始化、启动 sub-agent、确认完成、显示进度
- **Sub-agent**：完成实际工作，返回简短确认

**优势**：主线上下文消耗减少 80%+，可支持超长篇翻译

### 新版素材准备

如果小说原文还没有拆成章节，推荐先运行：

```bash
python3 scripts/prepare_source.py "<项目路径>" "<小说文件>" --overwrite
```

支持 `.md`、`.markdown`、`.txt`、`.epub`。脚本会自动抽取章节、估算长度、实际拆分超长章节，并更新 `config/progress.yaml` 与 `config/segment_map.yaml`。如果已经有拆好的章节文件，也可以继续使用旧流程，把章节放入 `source/`。

### 润色：审改分离

这是本工作流最关键的架构创新，把"判断"和"执行"拆成两个独立 agent：

```
原文 + 机译 ──一审 (opus)──> 标注报告（只圈问题+给改写建议，不动正文）
                  ↓
原译文 + 标注报告 ──二审 (sonnet)──> 完整修订版（按建议改写，未标注段原样保留）
```

#### 一审 vs 二审 详细对照

| 维度 | 一审 `runse-yishen` | 二审 `runse-ershen` |
|------|---------------------|---------------------|
| **角色 Persona** | 中日双语母语者 + 资深小说编辑 + 写作专家 | 勤奋严谨的翻译员 + 文书整理员 |
| **核心动作** | 审译 + 标注 + 写改写建议 | 整合 + 落实 + 输出完整稿 |
| **判断权** | **有**：自己判定"是否不自然" | **无**：不重新判断，只执行一审建议 |
| **审美标准** | 极严：让母语读者觉得任何不自然就要改 | 不持审美，只看一审报告 |
| **输入** | 原文 + 机译 + 全书概要 + 分部概要 | 机译 + 一审报告（review/） |
| **输出位置** | `review/{seg}_review.md`（仅标注） | `polished/{seg}_polished.md`（完整稿） |
| **输出形态** | 只写有问题的段落（无问题段跳过） | 全段落输出（改写段 + 未改写段拼起来） |
| **段落识别** | 写「**原文定位**」字段（开头5-10字…结尾5-10字） | 通过「原文定位」反查段落，精准命中 |
| **模型** | **必须 opus**（语言敏感性、审美判断） | 默认 sonnet；单独触发时可选 |

#### 主调度的编排节奏

每批 5 段：

```
启动 5 个一审 sub-agent (opus，并行)
  ↓ 等全部完成
启动 5 个二审 sub-agent (sonnet，并行)
  ↓ 等全部完成
检查 polished/{seg}_polished.md 是否生成
  ↓
下一批 5 段
```

**同批内并行，批与批之间串行**——既享受并行加速，又控制并发上限和成本。

#### 为什么要审改分离？

| 问题 | 单 agent 一次做完会怎样 | 审改分离的解法 |
|------|------------------------|---------------|
| 成本 | 全程 opus 烧钱；全程 sonnet 质量不够 | opus 只读一遍写标注，sonnet 跑改写 |
| 过度润色 | LLM 容易"自由发挥"，把本来好的句子也改了 | 二审只动一审圈过的段落，**没圈的保留原文** |
| 不可审计 | 改了哪里、为什么改不知道 | review 报告留底，可逐段追溯 |
| 断点恢复 | 一坏全坏 | 哪段没生成 polished 就重跑哪段 |
| 风格漂移 | 长段连续润色容易飘 | 每段独立处理，互不污染 |

#### 一个隐性约束

二审是**严格执行者**——SKILL.md 里明文规定"逐条执行：一审报告中的每条建议都必须落实"。所以**一审标注质量直接决定终稿质量**。一审挑得越准、改写建议越好，二审就只是抄录。一审挑得不准，二审就会照搬错误。

这也是为什么一审**必须**用 opus、二审可以 sonnet：**赌注全押在一审身上**。

---

## 模型映射与第三方渠道适配

工作流中所有模型声明使用 Claude Code 的**短名**：`opus` / `sonnet` / `haiku`。在官方 Anthropic Claude Code 环境下，短名会自动解析到具体型号（如 sonnet → Sonnet 4.6），无需配置。

### 当你使用第三方模型/渠道时

如果你通过 OpenRouter / 中转 API / 自部署等方式接入非官方 Claude 模型（或混搭其他模型如 DeepSeek、Kimi、GPT），需要在 **Claude Code 环境变量**中显式指定 `opus` 和 `sonnet` 短名映射到的实际模型。

#### 角色定位（按 skill 设计意图）

| 短名 | 在本工作流中的职责 | 推荐选型方向 |
|------|------------------|------------|
| `opus` | **语言敏感性 + 审美判断**：润色一审、审阅检测、严重问题重译 | 选择手头**语言能力最强**的模型 |
| `sonnet` | **执行类工作**：章节翻译、二审改写、轻问题重译 | 选择手头**性价比最高的次一级执行模型** |

#### 推荐映射示例

| 场景 | `opus` 映射 | `sonnet` 映射 |
|------|-----------|-------------|
| 官方 Claude | Claude Opus 系列（最新） | Claude Sonnet 系列（最新） |
| 第三方混搭 | Claude Opus / GPT 顶级 Pro / Gemini Ultra 等语言最强款 | DeepSeek V4 Pro / Kimi K2.6 / Claude Sonnet / Qwen Max 等 |
| 单模型环境 | 同一个模型 | 同一个模型 |

#### 单模型环境的折中

如果你只有一个模型可用（或不想配多个），把 `opus` 和 `sonnet` 都映射到同一个模型即可。整套流程仍然能跑通，但损失审改分离的成本优化收益——所有调用都按你这唯一模型的能力和单价计算。

**强烈建议**：再差也至少给 `opus` 配一个语言能力强的模型，否则一审挑不出问题，整套审改分离机制就退化成"无效经过两遍"。

#### 配置方式

具体的环境变量名以你使用的 Claude Code 发行版/中转方案为准（常见的有 `ANTHROPIC_MODEL` / `ANTHROPIC_SMALL_FAST_MODEL` 等）。请查阅你所用渠道的文档，找到「为 opus/sonnet 短名指定后端模型」的配置项。

---

## 安装方式

将 `skills/` 目录下的所有文件夹复制到你的 `.claude/skills/` 目录：

```bash
cp -r skills/* /path/to/your/project/.claude/skills/
```

`scripts/` 目录保留在本工具包内即可。使用文档中的 `{SCRIPTS_DIR}` 时，将它替换为本工具包的 `scripts/` 绝对路径。

初始化翻译项目：

```bash
python3 scripts/init_project.py create "<项目路径>" "<项目名>" "日语" "中文"
```

## 配置占位符

以下占位符需要根据你的实际环境替换：

| 占位符 | 说明 |
|--------|------|
| `{SCRIPTS_DIR}` | 本工具包 `scripts/` 的绝对路径 |
| `{OUTPUT_DIR}` | 拆分章节的输出根目录 |
| `{SOURCE_DIR}` | 源文件目录路径 |
| `{ROOT}` | 翻译项目根目录（即 `init_project.py` 创建的目录） |

> 外接 API 密钥不通过占位符传入。如需使用外接 API 自检，在项目 `config/check_config.yaml` 中填写 `api_key` 字段，由 `external_api_check.py` 读取。

## 项目目录结构

翻译项目的标准目录结构：

```
{项目名}/
├── config/
│   ├── terms.yaml           # 术语表
│   ├── term_notes.yaml      # 术语笔记
│   ├── summary.yaml         # 摘要笔记
│   ├── progress.yaml        # 进度追踪
│   └── parts/               # 分部概要
├── source/                  # 日文原文
├── output/                  # 翻译输出
├── review/                  # 一审标注
├── polished/                # 最终润色版
└── final/
    └── full_translation.md  # 合并后完整译文
```

## 依赖

- Claude Code CLI
- Python 3.8+
- PyYAML、chardet (`pip install pyyaml chardet`)

## 随包脚本

| 脚本 | 功能 |
|------|------|
| `init_project.py` | 初始化翻译项目目录和配置模板 |
| `novel_splitter.py` | 扫描并拆分小说章节 |
| `segment_analyzer.py` | 分析超长章节并生成分段映射 |
| `merge_output.py` | 合并章节译文 |
| `batch_replace.py` | 批量替换术语 |
| `rollback.py` | 回退到指定章节 |
| `init_review.py` | 初始化审阅系统配置和日志 |
| `external_api_check.py` | 外接 API 自检 |

## 使用示例

```
# 1. 拆分小说
用户："拆分扫描 /path/to/novel.txt"

# 2. 初始化翻译项目并开始翻译
用户："翻译小说"

# 3. 翻译完成后润色
用户："润色"

# 4. 审阅译文
用户："审阅译文"

# 5. 清理术语表（可选）
用户："清理术语"
```

## 注意事项

1. **串行执行**：翻译必须严格串行（后章依赖前章术语表）
2. **模型选择**：一审/检测用 opus，其他用 sonnet
3. **断点续传**：支持中断后继续翻译/润色
4. **术语表上限**：建议保持在 35 条以内

## 故障速查（FAQ）

### Q1. `python3 verify.py` 报错 `command not found: python3`

Windows 系统通常把 Python 装成 `python` 或 `py -3`。请替换文档中所有 `python3` 为本机可用命令，或在 Claude Code 中告知 Agent："本机用 `py -3` 替代 `python3`"。

### Q2. Agent 调用 `{SCRIPTS_DIR}/init_review.py` 报 FileNotFoundError

确认 `{SCRIPTS_DIR}` 解析为本工具包顶层 `scripts/` 的**绝对路径**，不是项目内的 `scripts/`，也不是 `skills/yi-wen-shen-yue/` 下的子目录（旧版本曾误放，已修复）。

### Q3. 翻译卡在某一章不动 / 上下文爆掉

检查 `progress.yaml` 看当前章节号；用 `rollback.py <项目路径> <章节号> --confirm` 回退到该章之前，让主 Agent 重新启动 sub-agent。**严禁手动并行启动多章 sub-agent**，会污染术语表。

### Q4. 术语表越滚越大，影响翻译稳定性

每翻完 10 / 20 / 30 章主进程会提议触发 `term-cleanup`，也可主动说"清理术语"。清理后 `terms.yaml` 只保留 ≤35 条核心术语。

### Q5. 润色后文本和原文严重偏离

走 `审阅译文` 流程，由 `shenyue-jiance` 三向比对（原文 / 翻译 / 润色），自动启动 `shenyue-chongyi` 修复。

### Q6. 自检通过但 Agent 找不到 Skill

Skill 必须复制到 Claude Code 能识别的位置：
- 项目级：`<项目根>/.claude/skills/<skill-name>/SKILL.md`
- 全局：`~/.claude/skills/<skill-name>/SKILL.md`

复制后重启 Claude Code 或新开 session。

### Q7. Windows 上路径里的反斜杠 `\` 问题

所有脚本内部使用 `pathlib`，不受影响。但在 Claude Code 命令行传参时建议用正斜杠 `/` 或双反斜杠 `\\`，避免 shell 转义问题。

## 许可

MIT License
