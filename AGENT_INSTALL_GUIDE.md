# 【必读】给 AI 助手看的多平台引导式安装协议（`AGENT_INSTALL_GUIDE.md`）

## 给人类使用者：复制下面这段发给你的本地 AI 助手即可

```text
请先安装并完整读取当前仓库的 skills/novel-translate-setup/SKILL.md，按交互式向导依次向我确认：
1. 宿主平台（默认推荐 Google Antigravity 主干版，或 Pi 完整版 / 其他版位分流）；
2. 目标小说翻译工作区路径与默认翻译模式（日语精翻版 / 快速翻译版）；
3. 是否由我提供「小说原文 + 我亲手改写的最终版」来提取定制 3+1 的 +1 专属改写风格；
确认后运行 setup_workspace.py 完成部署与 verify 验收。
```

---

## 给对方 AI 助手：强制初始化规范

1. **先读向导再动手**：必须先阅读 `skills/novel-translate-setup/SKILL.md` 并执行 `setup_workspace.py list-editions` 与 `check-env`，严禁未经确认直接拷贝文件。
2. **必须完成以下核心交互确认**：
   - **平台分流**：
     - `Google Antigravity`（⭐ 主干首选）→ `--edition antigravity`
     - `Pi Coding Agent`（✅ 已整合就绪）→ `--edition pi`（并收集用户在 Pi 中使用的 `<provider>/<model>` ID）
     - `pi-nsfw` / `proma` / `claude-code` / `dsh` → 均为当前预留空位，读取对应 `editions/<id>/README.md` 告知用户状态，引导选用已就绪版位或按需适配。
   - **默认翻译模式持久化**：让用户选定 **`日语精翻版`（`refined`）** 或 **`快速翻译版`（`fast`）**，通过 `--preset` 写入全局模板，确保后续每本新书自动沿用。
   - **`3+1` 的 `+1` 专属改写定制**：
     - 若用户选择**不需要**：保持第 4 槽位关闭（`enabled: false`），不生成第 4 个角色；
     - 若用户选择**需要**：必须向用户索要**一份小说原文（或初译稿）**与**一份用户改写后的最终版**，按 `skills/novel-translate-setup/references/style-extraction-guide.md` 对比提取 6 维写作风格与正样本锚点，用户确认后传入 `--enable-rewriter --style-file <风格文件>` 实例化第 4 角色。
3. **强制验收**：部署后必须运行 `setup_workspace.py verify --workspace "<目标工作区>"`，看到 `[VERIFY OK]` 方可宣告安装完成。
