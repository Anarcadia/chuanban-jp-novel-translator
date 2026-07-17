# 翻译小说 Skills 工作流

日语长篇小说翻译、润色、审阅的 Claude Code Skills 工作流。

这个版本面向 Claude Code 以及采用通用 subagent 调度方式的 Agent 环境。它把 `.md`、`.txt`、`.epub` 小说素材准备成可翻译章节，自动处理超长章节拆分，并围绕术语表、章节摘要、断点续翻、最终合并和 Pixiv 风格 ePub 制作，支持从长篇翻译一路走到可发布成品。

新版主流程不再引入二次概括类前置材料。翻译与润色都应优先以日文原文、术语表、当前译文和项目摘要为依据，避免由额外概括产生的名词偏差、剧情误读或概要幻觉干扰后续判断。

建议精翻模型使用 `claude-opus-4.6`，日常翻译模型使用 `DeepSeek-v4-pro`。`DeepSeek-V4-Pro` 必须使用官方 API、官方源的第三方中转 API，或者 OpenRouter 提供的非 SiliconFlow 供应商源；否则容易在翻译过程中撞到审核，出现拒绝翻译的状况。其他模型不保证翻译质量，也不保证长篇串行流程稳定。

## 快速开始

先自检工具包是否完整：

```bash
python3 verify.py
```

初始化翻译项目：

```bash
python3 scripts/init_project.py create ./my_translation 我的小说 日语 中文
```

准备翻译源文件，支持 `.md`、`.markdown`、`.txt`、`.epub`：

```bash
python3 scripts/prepare_source.py ./my_translation ./novel.epub --overwrite
```

然后在 Claude Code 或兼容 Agent 中触发：

```text
翻译小说
```

翻译完成后合并译文：

```bash
python3 scripts/merge_output.py ./my_translation
```

制作 ePub：

```bash
python3 scripts/create_epub.py ./my_translation/final/full_translation.md -i images -o novel.epub
python3 scripts/fix_epub.py novel.epub novel_final.epub
```

## 工作流

```text
prepare_source.py
  识别 md/txt/epub，抽取章节，拆分超长章节，写入 source/ 和 progress.yaml
        ↓
fanyi-xiaoshuo
  主调度严格串行启动单章 subagent
        ↓
fanyi-xiaoshuo-worker
  单章翻译，更新术语表、摘要和进度
        ↓
merge_output.py
  合并完整译文
        ↓
create_epub.py / fix_epub.py
  制作 Pixiv 风格 ePub
```

润色、审阅和术语清理仍可作为可选后处理使用，但不是素材准备或初翻的前置条件。

## 安装

将 `skills/` 目录下的 skill 复制到 Claude Code 可识别的位置：

```bash
cp -r skills/* ~/.claude/skills/
```

也可以复制到某个项目的本地 skill 目录：

```bash
cp -r skills/* /path/to/project/.claude/skills/
```

`scripts/` 目录保留在本工具包内即可。文档或 skill 中提到 `{SCRIPTS_DIR}` 时，将它替换为本工具包 `scripts/` 的绝对路径。

## 素材准备

`prepare_source.py` 会自动完成素材初始化：

- 识别 Markdown、TXT、EPUB
- 抽取章节标题和正文
- 按长度判断是否需要拆分
- 将超长章节实际拆成多个翻译单元
- 写入 `source/`
- 更新 `config/progress.yaml`
- 写入 `config/segment_map.yaml`

默认拆分阈值适合长篇小说翻译。如果需要调整，可以使用：

```bash
python3 scripts/prepare_source.py ./my_translation ./novel.txt --target 3500 --ratio 1.5 --overwrite
```

## Subagent 机制

主对话只负责初始化、素材准备、进度管理、用户交互和章节调度。每一章的实际翻译由单独的 subagent 完成，subagent 按 `fanyi-xiaoshuo-worker` 的规则翻译当前章节，写回术语表、摘要和进度，然后只返回简短确认。

章节必须严格串行执行。后续章节依赖前文已经确认的术语、人物关系和摘要信息，手动并行启动多章翻译容易造成术语污染和剧情理解错位。

如果你在 Claude Code 之外的 Agent 环境使用本包，需要把 skill 中的 `Task(subagent_type, prompt, model)` 调用方式改成对应环境的 subagent 名称和调用机制。

## 项目目录

```text
my_translation/
├── config/
│   ├── terms.yaml
│   ├── term_notes.yaml
│   ├── summary.yaml
│   ├── progress.yaml
│   ├── segment_map.yaml
│   ├── check_config.yaml
│   └── check_log.yaml
├── source/
├── output/
├── review/
├── polished/
└── final/
    └── full_translation.md
```

## 随包脚本

| 脚本 | 功能 |
|------|------|
| `init_project.py` | 初始化翻译项目目录和配置模板 |
| `prepare_source.py` | 自动识别 md/txt/epub，抽取章节并拆分超长章节 |
| `novel_splitter.py` | 旧版章节扫描与拆分工具 |
| `segment_analyzer.py` | 分析超长章节并生成分段映射 |
| `merge_output.py` | 合并章节译文 |
| `create_epub.py` | 从 Markdown/TXT 制作 ePub |
| `fix_epub.py` | 修正 ePub 元信息与结构 |
| `extract_covers.py` | 从页面或素材中提取封面候选 |
| `download_covers.py` | 下载封面图片 |
| `batch_replace.py` | 批量替换术语 |
| `rollback.py` | 回退到指定章节 |
| `init_review.py` | 初始化审阅系统配置和日志 |
| `external_api_check.py` | 外接 API 自检 |

## 可选依赖

```bash
pip install pyyaml chardet requests playwright
playwright install chromium
```

基础翻译流程通常只需要 Python 3.8+、PyYAML 和 chardet。封面下载、网页相关能力或部分 ePub 辅助脚本可能需要 requests / playwright。

## 常用触发语

```text
翻译小说
继续翻译
润色
审阅译文
清理术语
```

## 注意事项

- 翻译主流程必须串行执行，不要手动并发启动多个章节。
- 术语表建议保持精简，避免把临时表达和普通词汇都固化成术语。
- 中断后优先查看 `config/progress.yaml`，再从断点继续。
- 润色和审阅是可选后处理，不是素材准备或初翻的前置条件。
- Windows 用户如果没有 `python3` 命令，可以改用 `python` 或 `py -3`。

## 许可

MIT License
