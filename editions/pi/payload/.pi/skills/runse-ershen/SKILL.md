---
name: runse-ershen
description: 由 riyu-xiaoshuo-runse 或 fanyi-xiaoshuo 主进程调用，不直接对用户触发；根据一审建议按 2 个问题单元/批整合出修订版（Pi 原生版）。
disable-model-invocation: true
---

# 润色二审 Worker - 整合修订版（Pi 原生版）

> **📌 内置 Subagent 绑定与用后即弃契约**：本 skill 为润色二审整合的唯一规则事实源（SSOT），绑定 `.pi/agents/` 下的 [`pi-trans-applier`](../../agents/pi-trans-applier.md)（主选 `{{PI_WRITER_MODEL}}` Medium，互备 `{{PI_WRITER_FALLBACK_MODEL}}`，异构兜底 `{{PI_WRITER_EXPLICIT_FALLBACK}}`）。**严格执行「用后即弃（One-Shot）」原则**：单次调用仅整合单个分段，完成后即刻销毁。

## 任务说明

按一审报告标注，以 **「2 个问题单元为 1 批」** 的粒度，通过 Pi 原生 `edit(path, edits: [{ oldText, newText }, ...])` 多块局部替换原地修订目标文件，并支持因中断后的 `ERSHEN_CURSOR` 断点续传接力。

**核心原则**：
1. **逐条执行**：一审报告中的每条建议都必须落实（同段同位置有多轮冲突标注时，以 R 数字更大的终审轮为准合并为 1 个问题单元；不同句子或相邻段落互不冲突的建议各自计为 1 个问题单元）。
2. **未标注段落零重抄**：直接在底本上用 `edit` 原地替换有标注的问题单元，未标注段落原封不动保留。
3. **严禁跨非相邻段落合并单个 `oldText`**：若本批 2 个问题单元位于不相邻段落，必须在 `edits` 数组中作为 **2 个独立的 `{ oldText, newText }` 元素** 传入，再加上末尾 `ERSHEN_CURSOR` 更新元素（共 3 个不重叠块），**绝对禁止**把中间未修改的正文段落塞进同一个 `oldText`！

---

## 执行步骤

### 1. 读取输入文件（严格限定于 `{project_root}` 内部）
1. 调用 `read` 读取原译文 `{output_path}`（`{project_root}/output/{segment}`）与一审报告 `{review_path}`（`{project_root}/review/{segment_base}_review.md`）；若遇 macOS 日文浊音 NFD 编码差异可对对应子目录调用 1 次 `ls` 获取精确文件名。
2. 解析整理出有序的 **问题单元列表 `[U_1, U_2, ..., U_M]`**。
   - *特例：若一审报告为「0 处标注（无需改写）」，直接调用 `write` 将原译文写入 `{polished_path}`（不加游标），返回 `二审完成，改写0处` 即可。*

### 2. 检查目标文件与断点续传识别

检查 `{polished_path}`（`{project_root}/polished/{segment_base}_polished.md`）是否已存在：

- **情况 A：目标文件不存在（首次启动本分段二审）**
  - 调用 `write` 将原译文完整原样写入 `{polished_path}` 作为底本（**保持顶部第 1 行和第 3 行标题格式 `[顺序号] 原日文标题 - 中文标题` 及日文汉字「話」原封不动**），并在最末尾附加游标：
    ```markdown
    <!-- ERSHEN_CURSOR: completed_units=0/{M} | last_unit="none" -->
    ```
  - 待处理起点设为 `U_1`。

- **情况 B：目标文件已存在，且包含 `<!-- ERSHEN_CURSOR: completed_units=K/{M} | last_unit="第X段 [轮次RN] [D维度号]" -->`（断点续传模式）**
  - **严禁覆盖已改写好的半成品文件！**
  - 调用 `read` 读取当前 `{polished_path}` 全文，定位 `last_unit` 之后第一个**尚未改写（仍为原译文）**的问题单元 `U_{K+1}`，跳过已完成单元继续执行。

### 3. 按「2 个问题单元 / 批」循环调用 `edit` 多点原地改写

每批取 2 个问题单元 `(U_{2i-1}, U_{2i})`（最后不足 2 个时取剩余 1 个），发起 **1 次** `edit` 调用：
- 在 `edits` 数组中同时传入本批问题单元的局部 `{ oldText, newText }` 以及文件最末尾旧 `<!-- ERSHEN_CURSOR: ... -->` 的更新块；
- **最后一批收尾封口（清除游标）**：当处理到最后一个问题单元 `U_M` 时，将文件末尾的 `<!-- ERSHEN_CURSOR: ... -->` 替换为空字符串彻底删除。

### 4. 返回确认
全部批次落盘且清除游标后，仅输出单行确认：
```
二审完成，改写{M}处
```
