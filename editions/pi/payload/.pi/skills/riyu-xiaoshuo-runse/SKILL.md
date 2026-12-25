---
name: riyu-xiaoshuo-runse
description: 用户说"润色"、"日语润色"、"优化翻译"时触发；对已翻译中文译文进行全文可读性重写，审改分离架构（Pi 原生完整独立版）。
---

# 日语小说润色流程 - 调度层（Pi 原生完整独立版）

> **📌 Pi 工作流专用权威实体**（`{{WORKSPACE_ROOT}}/.pi/skills/riyu-xiaoshuo-runse/`）。
> 100% 通过 Pi 内置 `subagent` 工具（`tasks` 批次并发池与 `single` 单点容灾）调用 `.pi/agents/` 下的 `pi-trans-reviewer` 与 `pi-trans-applier`。

---

## ⚠️ 核心运行铁律：Worker 用后即弃（One-Shot Ephemeral Worker）

- ✅ **一分段一全新实例**：每个待润色分段（Segment/Part）的一审（`runse-yishen`）和二审（`runse-ershen`），**必须各自通过 `subagent` 发起一次全新的独立子进程调用**。
- ❌ **严禁跨分段/跨轮次复用 Worker**：一审固定使用 `pi-trans-reviewer`，二审固定使用 `pi-trans-applier`，绝不混用。

---

## 内置 Subagent Profile、分批 `edit` 与纯 Pi 三级容灾矩阵

| 润色环节 | 下属 Worker Skill | 绑定 Subagent (`agent`) | 分批落盘粒度与游标 | 纯 Pi 内部三级容灾链路 |
|---|---|---|---|---|
| **一审（5轮7维度审译）** | [`runse-yishen`](../runse-yishen/SKILL.md) | [`pi-trans-reviewer`](../../agents/pi-trans-reviewer.md) | `write` 输出审查报告（**零自我阉割**） | **#1** `{{PI_REVIEWER_MODEL}}` (`medium`)<br>**#2** `{{PI_REVIEWER_FALLBACK_MODEL}}` (`medium`，7 渠道顺序池)<br>**#3** 第三级兜底 `{{PI_REVIEWER_EXPLICIT_FALLBACK}}` (`medium`)<br>→ *再失败则中止任务并回报用户* |
| **二审（按标注整合改写）** | [`runse-ershen`](../runse-ershen/SKILL.md) | [`pi-trans-applier`](../../agents/pi-trans-applier.md) | **2 个问题单元为 1 批（不限字数）**<br>首轮拷贝原译文建底本 + 每 2 个问题单元调用 `edit` 多点替换并更新 `<!-- ERSHEN_CURSOR -->`，完工移除游标 | **#1** `{{PI_WRITER_MODEL}}` (`medium`)<br>**#2** `{{PI_WRITER_FALLBACK_MODEL}}` (`medium`，断点续传)<br>**#3** 异构兜底 `{{PI_WRITER_EXPLICIT_FALLBACK}}` <br>→ *再失败则中止任务并回报用户* |

> 默认直接采用上述固化模型配置与三级容灾链路，无需阻塞询问；仅当用户明确说出「让我选模型」时交互修改 `{项目}/config/pi_worker_models.yaml`。

---

## 架构设计

```
主进程（Pi 轻量调度）：
├── 扫描待处理文件列表 (output/ 中无 TRANSLATION_CURSOR 的已完成初译稿，筛出 polished/ 中不存在或仍含 ERSHEN_CURSOR 的分段)，按每批 4~5 个分段切批
├── 第一批一审：调用 subagent({ tasks: [N × pi-trans-reviewer] }) 并发执行 5 轮审译写入 review/
├── 第一批二审：确认一审报告齐备后，调用 subagent({ tasks: [N × pi-trans-applier] }) 并发按 2 单元/批 edit 写入 polished/
└── 检查输出文件存在性且无 ERSHEN_CURSOR 游标残留（残留则触发 #2/#3 断点续传）+ 更新 logs/delegations.yaml → 进入下一批
```

**⚠️ 执行前必读**：[references/workflow.md](references/workflow.md) - 详细执行步骤

---

## References

- [workflow.md](references/workflow.md) - 完整工作流步骤
- [formats.md](references/formats.md) - 文件格式规范
- [common_issues.md](references/common_issues.md) - 常见问题与标注类型
- [prompts.md](references/prompts.md) - 风格适配与错误日志模板
- [assets/default_worker_models.yaml](assets/default_worker_models.yaml) - 子进程模型配置模板
