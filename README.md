# 翻译小说 Skills 工作流

日语长篇小说翻译、润色、审阅的完整 Claude Code Skills 系统。

> ⚠️ **运行环境约束**
> - **仅兼容 Claude Code**：整套工作流依赖 Claude Code 的 `Task(subagent_type, prompt, model)` sub-agent 机制，**不兼容** OpenAI Codex CLI / Cursor / Cline / Continue 等其他 Agent。
> - **Windows 用户**：所有文档命令以 `python3` 书写。若你的 Windows 上 `python3` 不在 PATH，请改用 `python` 或 `py -3`。脚本本身已用 `pathlib`，路径分隔符跨平台无碍。
> - **首次部署后**：建议先跑 `python3 verify.py` 自检，确认包完整且脚本可执行。

## 工作流概览

```
1. chai-fen-sao-miao      (拆分章节)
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
| fanyi-xiaoshuo | 翻译小说、长篇翻译 | 主调度：逐章翻译+术语管理 |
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

### 润色：审改分离

```
一审"逐段审译+标注" → 二审"按标注改写" → 未标注段落原样保留
```

- 一审使用 model="opus"（高语言敏感性）
- 二审使用 model="sonnet"（执行改写）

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
