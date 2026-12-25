# Pixiv ePub 创建器

将整理好的 TXT/Markdown 小说合集转换为带封面的标准 ePub 电子书。

## 核心功能

1. **插入给定图片** - 将本地图片按标记插入 ePub 指定位置
2. **下载网络封面** - 从 Pixiv 下载封面和章节插图作为补充

---

## 前置要求

**⚠️ 必需文件：**

| 文件 | 必需 | 说明 |
|------|------|------|
| **TXT/Markdown 小说** | ✅ 必须 | 已整理好的合集文档 |
| 本地图片目录 | ❌ 可选 | 已有插图、封面等 |
| Pixiv URL | ❌ 可选 | 如需下载网络图片 |

**如果缺少小说文件，脚本会立即报错并退出。**

---

## 快速开始

### 场景 1：已有小说文件 + 本地图片

```bash
# 用户提供：novel.txt + images/ 目录
python scripts/create_epub.py novel.txt -i images -o output.epub
python scripts/fix_epub.py output.epub novel_final.epub
```

### 场景 2：需要下载 Pixiv 封面

```bash
# 用户提供：novel.txt + Pixiv URL

# Step 1: 提取封面 URL（需手动登录）
python scripts/extract_covers.py 14819239

# Step 2: 下载封面（慢速，含反爬）
python scripts/download_covers.py covers_14819239.json

# Step 3: 创建 ePub
python scripts/create_epub.py novel.txt -i images -o output.epub

# Step 4: 修复检查
python scripts/fix_epub.py output.epub novel_final.epub
```

### 场景 3：混合模式

```bash
# 用户提供：novel.txt + 部分本地图片 + Pixiv URL

# 先合并图片到 images/ 目录，然后同上
```

---

## 反爬策略

### 速度限制（硬性规定）

| 操作 | 最小延迟 | 随机范围 | 每小时上限 |
|------|----------|----------|------------|
| 图片下载 | 2 秒 | +0-3 秒 | 120 张 |
| 页面翻页 | 5 秒 | +0-5 秒 | - |
| 滚动页面 | 0.5 秒 | +0-1 秒 | - |
| 点击操作 | 2 秒 | +0-2 秒 | - |

### 人类行为模拟

脚本会自动执行：
- 随机延迟，避免规律
- 缓慢滚动页面
- 偶尔长时间停留（模拟阅读）
- 错误时递增重试延迟

---

## 图片插入规则

### 插入位置优先级

1. **原文图片标记**（最高优先级）
   - `[uploadedimage:数字]` - Pixiv 插图标记
   - `![alt](path)` - Markdown 图片
   - 保持原文档中的位置不变

2. **章节封面**（中等优先级）
   - 位置：**章节标题后、正文前**
   - 命名：`chapter_001.jpg` 等

3. **书籍封面**（最低优先级）
   - 命名：`series_cover.jpg`
   - 位于 ePub 最开头

### 正确结构示例

```html
<h1>第一章：标题</h1>
<div class="chapter-cover"><img src="images/chapter_001.jpg"/></div>
<p>正文内容...</p>
<div class="illustration"><img src="images/12345678.jpg"/></div>
<p>后续内容...</p>
```

---

## 常见问题

### Q: 提示缺少小说文件？

**A:** 必须提供已整理好的 TXT 或 Markdown 文件。本工具**不会**从网络下载小说内容。

### Q: 下载速度为什么这么慢？

**A:** 这是故意的反爬措施。Pixiv 对频繁请求会封禁账号，脚本已设置最小延迟保护。

### Q: Apple Books 打不开？

**A:** 运行修复脚本：
```bash
python scripts/fix_epub.py input.epub output_fixed.epub
```

### Q: 某些章节没有封面？

**A:** 检查图片命名格式：
- `chapter_001.jpg` ✅ 正确
- `chapter_1.jpg` ✅ 也支持
- `001.jpg` ✅ 也支持

---

## 文件检查清单

生成 ePub 前会自动检查：

- [x] 小说文件存在且格式正确
- [x] 文件内容长度合理
- [x] 章节数量 > 0
- [x] 图片目录存在（可选）

生成后建议人工检查：

- [ ] 可在 Apple Books 打开
- [ ] 章节顺序正确
- [ ] 图片显示正常
- [ ] 目录可点击跳转

---

## 技术细节

- **封面 URL 格式**：
  - 总封面：`/c/480x960/.../sci{series_id}_...`
  - 章节封面：`/c/600x600/.../ci{novel_id}_...`

- **必需 HTTP 头**：
  ```python
  {
    'User-Agent': '...',
    'Referer': 'https://www.pixiv.net/'
  }
  ```

- **XML 修复要点**：
  1. toc.xhtml 必须包含 `xmlns:epub`
  2. `&` 必须转义为 `&amp;`
  3. mimetype 必须无压缩

---

## 许可证

MIT License
