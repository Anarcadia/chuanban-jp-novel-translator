# Pi Coding Agent 版（完整独立版 · 已整合就绪）

本目录承载面向 **Pi Coding Agent**（`.pi/` 体系）的完整独立翻译工作流，保留了 Pi 生态独有的**分批游标断点续传**与**多级模型容灾链路**，并与 Antigravity 主干版保持一致的小说项目数据契约（`config/`、`source/`、`output/`、`review/`、`polished/`、`final/`、`epub/`），支持跨宿主接力。

## 相对 Antigravity 主干版的专属特性

- **初译 1/4 分批 `edit` 落盘与游标续传**：按每章 1/4 字数分 4 批写入并推进 `<!-- TRANSLATION_CURSOR -->`，中途断流直接从断点续翻不重头浪费 Token。
- **润色二审 2 单元原地 `edit` 整合**：以原译文建底本，按每 2 个一审问题单元做精确局部多点替换并推进 `<!-- ERSHEN_CURSOR -->`。
- **可配置三级模型容灾链**：支持为初翻/二审与一审分别绑定主选模型（`#1`）、自动互备（`#2`）与异构显式兜底（`#3`）。所有模型 ID 均为通用可配置槽位，安装时由引导向导填入你本地 `pi models` 可用的 `<provider>/<model>` 标识即可。
- **同样内置**：主控译名监督 + 冷库返场查重 + `用户指定: true` 永久保护 + 全自动模式清理汇报 + 可选 `3+1` 第 4 步专属文风定制。

## 安装方式

推荐通过根目录 `skills/novel-translate-setup` 引导交互式填入你的 Pi 模型 ID，或直接执行：

```bash
python3 ../../skills/novel-translate-setup/scripts/setup_workspace.py install \
  --edition pi \
  --workspace "/path/to/your/NovelTranslate" \
  --preset refined \
  --pi-writer-model "google-vertex/gemini-2.5-flash" \
  --pi-reviewer-model "google-vertex/gemini-2.5-pro" \
  --pi-fast-reviewer-model "google-vertex/gemini-2.5-flash"
```

> *说明：本目录为 Pi 常规轻小说版（不含特种成人改写提示词）；特种成人向深度改写流程独立预留于 `editions/pi-nsfw/` 版位。*
