---
name: runse-to-epub
description: 将润色稿目录（polished/）或初译稿目录（output/）合并打包成 EPUB。衔接 riyu-xiaoshuo-runse 产出和 pixiv-epub-creator。触发词：润色打包epub、polished转epub、小说打包电子书、epub打包、runse打包。
---

# 润色稿转 EPUB（runse-to-epub · Antigravity 常规版）

**用途**：把翻译/润色项目（`fanyi-xiaoshuo` / `riyu-xiaoshuo-runse` 产出）的 `polished/` 或 `output/` 目录一键打包成 EPUB。

## 一键打包

```bash
# 默认打包 polished/ 目录，成品输出至 <项目>/epub/<书名>_final.epub
python3 {{WORKSPACE_ROOT}}/.agents/skills/runse-to-epub/scripts/build_epub.py "<项目目录>"

# 用初译稿打包
python3 {{WORKSPACE_ROOT}}/.agents/skills/runse-to-epub/scripts/build_epub.py "<项目目录>" --polished-name output

# 自定义书名并清理中间合集 .txt
python3 {{WORKSPACE_ROOT}}/.agents/skills/runse-to-epub/scripts/build_epub.py "<项目目录>" --title "自定义书名" --clean-merged
```

**产出**：
- `<项目>/<书名>.txt` — 中间合集文件
- `<项目>/epub/<书名>.epub` — `create_epub` 初版
- `<项目>/epub/<书名>_final.epub` — ⭐ 推荐使用，已通过 `fix_epub` 验证

**自包含路径**：`build_epub.py` 自动定位同体系 `{{WORKSPACE_ROOT}}/.agents/skills/pixiv-epub-creator/scripts/`。
