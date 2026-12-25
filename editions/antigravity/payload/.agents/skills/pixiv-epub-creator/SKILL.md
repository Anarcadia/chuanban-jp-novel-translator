---
name: pixiv-epub-creator
description: 将 TXT/Markdown 小说合集转换为标准 ePub 电子书。触发词：epub创建、Pixiv epub。
---

# Pixiv ePub 创建器

**用途**：将整理好的 TXT/Markdown 小说合集转换为标准 ePub 电子书，支持插入本地图片和下载 Pixiv 封面。

---

## 核心功能

1. **图片插入** - 按原文标记插入本地图片到指定位置
2. **封面下载** - 从 Pixiv 下载章节封面和书籍封面
3. **ePub 生成（极简前置规范）** - 正文前方仅保留唯一目录页（顶部展示书名 + `作者 ｜ 单行 Pixiv 链接`，无独立冗余扉页/合并列表/标签墙），前言或系列说明统一通过 `--appendix-file` 置于书末附录

---

## 前置要求

**⚠️ 小说文件是必需的**

| 文件类型 | 必需 | 说明 |
|----------|------|------|
| **TXT/Markdown 小说** | ✅ 必须 | 用户已整理好的章节合集 |
| 本地图片目录 | ❌ 可选 | 已有插图、封面等 |
| Pixiv 系列 URL | ❌ 可选 | 如需下载网络图片 |

**如果缺少小说文件，脚本会立即报错退出。**

---

## 快速开始

### 情况 1：已有小说 + 本地图片

```bash
python scripts/create_epub.py novel.txt -i images -o output.epub
python scripts/fix_epub.py output.epub final.epub
```

### 情况 2：需要下载 Pixiv 封面

```bash
# 1. 提取封面 URL
python scripts/extract_covers.py 14819239

# 2. 下载封面（慢速，含反爬保护）
python scripts/download_covers.py covers_14819239.json

# 3. 创建 ePub
python scripts/create_epub.py novel.txt -i images -o output.epub

# 4. 修复 Apple Books 兼容性
python scripts/fix_epub.py output.epub final.epub
```

---

## 反爬保护（强制执行）

### 速度限制

| 操作 | 最小延迟 | 随机范围 | 每小时上限 |
|------|----------|----------|------------|
| 图片下载 | 2 秒 | +0-3 秒 | 120 张 |
| 页面翻页 | 5 秒 | +0-5 秒 | - |
| 滚动页面 | 0.5 秒 | +0-1 秒 | - |
| 点击操作 | 2 秒 | +0-2 秒 | - |

### 人类行为模拟

脚本自动执行：
- 随机延迟，避免规律
- 缓慢滚动页面（每次 70% 屏幕高度）
- 偶尔长时间停留（5-15 秒）
- 错误时递增重试延迟（1s → 2s → 4s）

---

## 图片插入规则

### 插入位置优先级

1. **原文图片标记**（最高优先级）
   - `[uploadedimage:数字]` - Pixiv 插图
   - `![alt](path)` - Markdown 图片
   - 保持原文档位置不变

2. **章节封面**（中等优先级）
   - 位置：**章节标题后、正文前**
   - 命名：`chapter_001.jpg`

3. **书籍封面**（最低优先级）
   - 命名：`series_cover.jpg`

### 正确 HTML 结构

```html
<h1>第一章：标题</h1>
<div class="chapter-cover"><img src="images/chapter_001.jpg"/></div>
<p>正文内容...</p>
<div class="illustration"><img src="images/12345678.jpg"/></div>
```

---

## 目录结构

```
pixiv-epub-creator/
├── SKILL.md
├── README.md
└── scripts/
    ├── extract_covers.py   # 提取 Pixiv 封面 URL
    ├── download_covers.py  # 下载封面（反爬）
    ├── create_epub.py      # 创建 ePub（检查必需文件）
    └── fix_epub.py         # 修复 Apple Books 兼容
```

---

## 依赖

```bash
pip install playwright lxml requests ebooklib
playwright install
```

---

## 常见问题

**Q: 提示缺少小说文件？**
A: 必须提供已整理好的 TXT 或 Markdown 文件。本工具**不会**从网络下载小说内容。

**Q: 下载速度为什么这么慢？**
A: 这是故意的反爬措施。Pixiv 对频繁请求会封禁账号。

**Q: Apple Books 打不开？**
A: 运行修复脚本：`python scripts/fix_epub.py input.epub output.epub`

**Q: 某些章节没有封面？**
A: 检查图片命名：`chapter_001.jpg`（推荐）、`chapter_1.jpg`、或 `001.jpg`

---

## 技术细节

- **封面 URL 格式**：
  - 总封面：`/c/480x960/.../sci{series_id}_...`
  - 章节封面：`/c/600x600/.../ci{novel_id}_...`

- **必需 HTTP 头**：
  ```python
  {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)...',
    'Referer': 'https://www.pixiv.net/'
  }
  ```

- **XML 修复要点**：
  1. toc.xhtml 必须包含 `xmlns:epub`
  2. `&` 必须转义为 `&amp;`
  3. mimetype 必须无压缩
