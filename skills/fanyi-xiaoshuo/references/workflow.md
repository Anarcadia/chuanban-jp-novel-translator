# 翻译工作流详细步骤

## 阶段一：项目初始化

创建项目目录：

```bash
python3 {SCRIPTS_DIR}/init_project.py create "<项目路径>" "<项目名>" "日语" "中文"
```

生成结构：

```text
{项目名}/
├── config/
│   ├── terms.yaml
│   ├── term_notes.yaml
│   ├── summary.yaml
│   ├── progress.yaml
│   └── segment_map.yaml
├── source/
├── output/
├── review/
├── polished/
├── logs/
└── final/
```

首次开始前确认：

- 工作模式：询问模式 / 全自动模式
- 风格指南：写入 `config/summary.yaml`
- 是否已有断点：读取 `config/progress.yaml`

## 阶段 1.2：准备源文件

推荐用自动准备脚本读取原始小说文件：

```bash
python3 {SCRIPTS_DIR}/prepare_source.py "<项目路径>" "<小说文件>"
```

支持格式：

- `.md`
- `.markdown`
- `.txt`
- `.epub`

脚本会自动抽取章节、估算章节长度、对超长章节实际拆分、写入 `source/`、更新 `config/progress.yaml`，并保存 `config/segment_map.yaml`。

常用参数：

```bash
--target 3500 --max 4500 --min 1500 --ratio 1.5 --overlap 3 --overwrite
```

如果已经有切好的章节文件，也可以手动放入 `source/`。手动放入后可扫描：

```bash
python3 {SCRIPTS_DIR}/init_project.py scan "<项目路径>"
```

使用 `prepare_source.py` 时不需要再手动扫描，它会自动更新进度文件。

## 阶段二：翻译主循环（严格串行）

```
┌─────────────────────────────────────────────┐
│  循环开始                                     │
│      ↓                                       │
│  [检查点] 确认前一章已完成                      │
│      ↓                                       │
│  启动章节 N 的 sub-agent                       │
│      ↓                                       │
│  [阻塞等待] 等待返回结果                       │
│      ↓                                       │
│  确认完成，显示进度                            │
│      ↓                                       │
│  N = N + 1，继续循环                          │
└─────────────────────────────────────────────┘
```

### 启动 sub-agent

启动 sub-agent 前，主对话必须确保 worker 规则可达。Claude Code 中可直接要求执行 `fanyi-xiaoshuo-worker` skill；如果当前环境无法保证 sub-agent 能找到该 skill，就把 `skills/fanyi-xiaoshuo-worker/SKILL.md` 的全文直接粘贴进 prompt。

通用调用形式：

```text
Task(
  description: "翻译第{章节号}章",
  subagent_type: "general-purpose",
  prompt: """
执行 fanyi-xiaoshuo-worker skill。

关键约束：正常完成后，直接返回单行确认（✓ 第X章 完成 | 术语+N | 进度 X/总数），不要写报告、摘要、分析或说明。只有遇到必须由用户决定的术语歧义时，才允许返回术语待定格式。

参数:
- 项目路径: {项目路径}
- 章节号: {章节号}
- 章节文件: {章节文件名}
- 源语言: 日语
- 目标语言: 中文
- 工作模式: 询问模式/全自动模式
- 用户术语决策: 可选；重试章节时填写
""",
  model: "sonnet"
)
```

⚠️ 禁止同时启动多个章节 sub-agent。

### 阻塞等待确认

正常完成时返回：

```text
✓ 第{N}章 完成 | 术语+{X} | 进度 {N}/{总数}
```

询问模式下遇到术语歧义时返回：

```text
? 第{N}章 术语待定
原文：{术语} | 语境：{20字摘录}
A) {译法A}  B) {译法B}
```

### 处理询问

通用 Task/sub-agent 返回后通常已经结束，不能原地恢复同一个进程。正确做法：

1. 主对话向用户展示选项。
2. 用户选择后，将决策写入 `config/term_notes.yaml`，必要时同步写入 `config/terms.yaml`。
3. 重新启动同一章节 sub-agent，并在 prompt 中加入“用户已决定：{原文} → {译文}，本章必须采用该译法”。
4. 该章完成前不要进入下一章。

## 阶段 2.5：批次检查点

当用户指定的翻译批次完成时，执行轻量级验证：

| 检查 | 方法 | 异常判定 |
|------|------|----------|
| T1-文件完整性 | 每个源文件是否有对应译文 | 输出缺失 |
| T2-长度对齐 | 原文/译文字节数比值 | <0.8 或 >2.2 |
| T3-路径验证 | summary.yaml 项目名匹配目录名 | 不一致 |

## 阶段 2.6：术语清理提议

翻译完成第 10、20、30... 章时，建议执行 `term-cleanup` skill 整理术语表。用户拒绝则跳过，继续下一章。

## 阶段三：后处理

合并章节：

```bash
python3 {SCRIPTS_DIR}/merge_output.py "<项目路径>"
```

制作 ePub：

```bash
python3 {SCRIPTS_DIR}/create_epub.py "<项目路径>/final/full_translation.md" -i images -o novel.epub
python3 {SCRIPTS_DIR}/fix_epub.py novel.epub novel_final.epub
```

如需提取 Pixiv 封面：

```bash
python3 {SCRIPTS_DIR}/extract_covers.py "<series_id>"
python3 {SCRIPTS_DIR}/download_covers.py "covers_<series_id>.json"
```

## 随时可触发功能

### 切换模式

用户说“切换到全自动模式”或“切换到询问模式”。

### 术语批量替换

```bash
python3 {SCRIPTS_DIR}/batch_replace.py "<项目路径>" "<旧术语>" "<新术语>"
```

### 指定章节重译

重新启动单章 sub-agent，覆盖对应译文。

### 回退功能

```bash
python3 {SCRIPTS_DIR}/rollback.py "<项目路径>" <章节号> --confirm
```
