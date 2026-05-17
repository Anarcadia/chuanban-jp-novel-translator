---
name: fanyi-xiaoshuo
description: |
  长篇小说翻译工作流系统。采用主调度+章节sub-agent架构，每章翻译在独立sub-agent中完成，不侵占主进程上下文。
  用于：(1) 将已切分章节的长篇小说进行逐章翻译，(2) 维护术语表和术语笔记确保译名统一，(3) 支持断点续翻、术语批量替换、指定章节重译，(4) 可选的自检模块检查漏翻和错译。
  触发条件：用户提及"翻译小说"、"长篇翻译"、"初始化翻译项目"、"继续翻译"、"术语替换"等。
  前置条件：章节已通过「拆分扫描」skill 完成切分。
---

# 长篇小说翻译系统 - 调度层

采用 **主调度 + 章节 sub-agent** 架构。Sub-agent 由独立 skill `fanyi-xiaoshuo-worker` 定义。

---

## ⚠️ 关键约束（必读）

**绝对禁止并行启动 sub-agent。必须严格串行执行。**

- ❌ 禁止：同时启动多个章节的 sub-agent
- ❌ 禁止：在前一个 sub-agent 返回结果前启动下一个
- ✅ 必须：等待章节 N 完成 → 确认结果 → 再启动章节 N+1

**违反后果**：后章依赖前章的术语表、摘要更新，并行会导致术语不一致、上下文断裂。

**工作模式选择**：
- **询问模式（默认）**：遇到术语歧义时，sub-agent 暂停并返回询问，主对话转达用户后恢复
- **全自动模式**：sub-agent 自行决断所有歧义，记录决策和置信度

---

## 架构说明

```
主对话（轻量调度）
    │
    ├─→ 章节1 sub-agent (fanyi-xiaoshuo-worker skill)
    ├─→ 章节2 sub-agent (fanyi-xiaoshuo-worker skill)
    └─→ ...
```

- **主对话**：仅负责初始化、启动 sub-agent、确认完成、显示进度、处理用户交互
- **章节 sub-agent**：完成全部工作（读取章节、翻译、更新术语表/摘要/进度文件）

**优化收益**：主线上下文消耗减少 80%+，可支持超长篇翻译

---

## 工作流概览

```
阶段一：项目初始化
阶段 1.5：翻译单元分段（超长章节处理，可选）
阶段二：翻译主循环（严格串行）
阶段 2.5：批次检查点
阶段 2.6：术语清理提议（每 10 章）
阶段三：后处理（合并、导出）
```

**⚠️ 执行前必读**：[references/workflow.md](references/workflow.md) - 详细执行步骤

---

## 主对话职责

- 仅调度和确认，不执行翻译
- 不读取章节原文内容
- 不处理术语表/摘要更新

## sub-agent 职责

由 `fanyi-xiaoshuo-worker` skill 定义：
- 完成全部翻译工作
- 完成全部文件更新
- 返回简短确认信息

---

## References

- [workflow.md](references/workflow.md) - 完整工作流步骤
- [formats.md](references/formats.md) - 文件格式规范（人工参考）
- [troubleshooting.md](references/troubleshooting.md) - 常见问题排查
