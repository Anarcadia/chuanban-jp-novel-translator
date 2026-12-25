---
name: runse-to-epub
description: 将润色稿（polished/）、个性化改写终稿（final/）或初译稿（output/）合并打包成标准 EPUB。衔接翻译/润色/改写产出和 pixiv-epub-creator。触发词：润色打包epub、polished转epub、final转epub、小说打包电子书、epub打包、runse打包。
---

# 译稿转 EPUB（runse-to-epub · Pi 原生版）

**用途**：把翻译项目（`fanyi-xiaoshuo` / `riyu-xiaoshuo-runse` / `custom-style-rewriter` 产出）的 `polished/`、`final/` 或 `output/` 目录一键打包成标准 EPUB。

## 定位与自包含路径

- **上游**：
  - `riyu-xiaoshuo-runse` 产出的 `polished/*_polished.md`（默认）
  - `custom-style-rewriter` 产出的 `final/*_final.md`（启用 `+1` 专属文风改写时自动优先打包）
  - `fanyi-xiaoshuo` 产出的 `output/*.md`（初译稿，传 `--polished-name output`）
- **下游**：同体系 `{{WORKSPACE_ROOT}}/.pi/skills/pixiv-epub-creator/scripts/` 的 `create_epub.py` + `fix_epub.py`。

## 一键打包

```bash
# 默认打包 polished/ 目录，成品输出至 <项目>/epub/<书名>_final.epub
python3 {{WORKSPACE_ROOT}}/.pi/skills/runse-to-epub/scripts/build_epub.py "<项目目录>"

# 打包阶段四个性化改写终稿（final/*_final.md）
python3 {{WORKSPACE_ROOT}}/.pi/skills/runse-to-epub/scripts/build_epub.py "<项目目录>" --polished-name final

# 打包初译稿（output/*.md）
python3 {{WORKSPACE_ROOT}}/.pi/skills/runse-to-epub/scripts/build_epub.py "<项目目录>" --polished-name output

# 自定义书名并清理中间合集 .txt
python3 {{WORKSPACE_ROOT}}/.pi/skills/runse-to-epub/scripts/build_epub.py "<项目目录>" --title "自定义书名" --clean-merged
```

**产出**：
- `<项目>/<书名>.txt` — 中间合集文件（加 `--clean-merged` 可自动移入回收站）
- `<项目>/epub/<书名>.epub` — `create_epub` 初版
- `<项目>/epub/<书名>_final.epub` — ⭐ 推荐使用，已通过 `fix_epub` 验证（使用 `<项目>/epub/` 目录，彻底避免与阶段四 `final/*_final.md` 改写目录混放）
