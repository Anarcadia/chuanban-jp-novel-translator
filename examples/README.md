# Examples - 部署自检样本

本目录提供最小化样本，用于验证工具包是否完整部署。

## 文件清单

| 文件 | 用途 |
|------|------|
| `sample_jp_novel.txt` | 三章日文短篇（共 400 字），用于测试扫描和拆分 |
| `expected_scan_output.txt` | `novel_splitter.py --scan` 的期望输出 |

## 自检步骤

### 1. 测试扫描

在工具包根目录执行：

```bash
python3 scripts/novel_splitter.py --scan examples/sample_jp_novel.txt
```

输出应与 `expected_scan_output.txt` 完全一致（仅时间戳和绝对路径可能不同）。

关键比对点：
- ✅ 编码识别：`utf-8`
- ✅ 总字数：`400`
- ✅ 检测到的章节：`章级：3 个`
- ✅ 首章：`第一章　始まりの朝`
- ✅ 末章：`第三章　古い手紙`

### 2. 测试拆分

```bash
python3 scripts/novel_splitter.py --split 1 examples/sample_jp_novel.txt
```

应在默认输出目录下生成三个章节文件。

### 3. 测试翻译项目初始化

```bash
python3 scripts/init_project.py create /tmp/translate_test "测试" 日语 中文
```

应创建 `/tmp/translate_test/` 目录，包含 `config/`、`source/`、`output/`、`polished/`、`review/`、`final/`、`logs/`。
检查 `config/` 应有 `terms.yaml`、`term_notes.yaml`、`summary.yaml`、`check_config.yaml`、`polish_config.yaml`、`progress.yaml`。

### 4. 测试审阅初始化

```bash
python3 scripts/init_review.py /tmp/translate_test
```

应在 `config/` 生成 `review_config.yaml`，在 `logs/` 生成 `review_log.yaml`。

### 一键自检

或直接跑根目录的 `verify.py`：

```bash
python3 verify.py
```

它会自动跑完上述步骤并报告每一项是否通过。
