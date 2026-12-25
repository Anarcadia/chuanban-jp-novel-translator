# Google Antigravity 版（主干推荐版 · 已就绪）

本目录承载面向 **Google Antigravity** 的主力推荐发行版（`editions/antigravity/`），采用原生 `invoke_subagent` 精确模型 ID 调度与 `3+1` 编排架构。

## 核心特点

- **原生精确模型双预设**（初始化选定后默认持久化生效，翻译中途随时口令切换）：
  - **日语精翻版（`refined`）**：初翻 `Gemini Helium (High)`（可选 `Hydrogen (High)`）→ 一审 `Gemini Carbon (Medium)` → 二审 `Gemini Helium (Medium)`
  - **快速翻译版（`fast`）**：初翻 `Gemini Helium (High)`（可选 `Hydrogen (High)`）→ 一审 `Gemini Neon (High)` → 二审 `Gemini Helium (Medium)`
- **主控译名监督体系**：主控负责返场查重（对照 `term_notes.yaml` 冷库）、`用户指定: true` 永久保护不退役、全自动模式自动清理并汇报。
- **可选 `3+1` 第 4 步定制**：支持在 `novel-translate-setup` 引导中提供「原文 + 用户改写终稿」对比提取个人文风，自动激活 `agy-trans-rewriter`（默认关闭）。
- **全套格式导入导出**：内置 `.md`/`.txt`/`.epub` 拆章切分、合并与标准 EPUB 打包修复脚本。

## 安装方式

请使用仓库根目录的统一引导安装 Skill `skills/novel-translate-setup` 完成初始化，或直接运行：

```bash
python3 ../../skills/novel-translate-setup/scripts/setup_workspace.py install \
  --edition antigravity \
  --workspace "/path/to/your/NovelTranslate" \
  --preset refined
```
