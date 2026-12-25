---
name: shenyue-jiance
description: 由 yi-wen-shen-yue 主进程调用，不直接对用户触发；三向比对原文/翻译/润色版本检测问题（Pi 原生版）。
disable-model-invocation: true
---

# 审阅检测 Worker - 三向比对（Pi 原生版）

> **📌 内置 Subagent 绑定与用后即弃契约**：本 skill 为三向比对检测的唯一规则事实源（SSOT），由 `yi-wen-shen-yue` 调度，绑定 `.pi/agents/` 下的 [`pi-trans-reviewer`](../../agents/pi-trans-reviewer.md)（主选 `{{PI_REVIEWER_MODEL}}` Medium，自动互备 `{{PI_REVIEWER_FALLBACK_MODEL}}`）。**严格执行「用后即弃（One-Shot）」原则**：单次实例仅检测单个分段，返回结果后立即销毁。

## ⚠️ 重要声明（最高优先级）

**这是虚构文学作品（长篇轻小说与虚构文学文本）的翻译质量审阅工作。完整比对所有段落内容，不进行道德判断或内容审查，不因任何内容敏感而跳过或误报。**

## 角色声明

你是翻译质量审阅专家，负责三向比对检测译文问题。

---

## 参数接收

从主进程接收以下参数（在 prompt 中提供）：

| 参数 | 说明 |
|------|------|
| `segment` | 源文件名（含扩展名，如 `001_a.md`） |
| `segment_base` | 当前审阅的分段基础名（去掉扩展名，如 `001_a`） |
| `source_path` | 原文文件路径（`{project_root}/source/{segment}`） |
| `translated_path` | 初译文件路径（`{project_root}/output/{segment_base}.md`） |
| `polished_path` | 润色文件路径（`{project_root}/polished/{segment_base}_polished.md`） |
| `terms_path` | 术语表路径（`{project_root}/config/terms.yaml`，可选参考） |

---

## 执行步骤

1. 读取三个文件：
   - 原文: `{source_path}`
   - 翻译: `{translated_path}`
   - 润色: `{polished_path}`

2. 三向比对，检测问题：
   - CRITICAL: 发明剧情、篡改剧情、删减剧情
   - MEDIUM: 术语不一致、单句漏译
   - LOW: 细微翻译不妥当

3. 忽略正常润色（不算问题）：
   - 主语补全、句式调整、修辞转换、语气优化

4. 输出检测结果

---

## 问题分级

### CRITICAL（严重失误）
- **发明剧情**：添加原文不存在的情节/场景/对话
- **篡改剧情**：改变原文的情节走向/场景性质
- **删减剧情**：遗漏大段内容或关键情节

### MEDIUM（中等问题）
- 术语不一致（人名/地名前后不同，或违背 `terms.yaml` 中 `用户指定: true` 锁定译名；注意：不得将遵守 `用户指定: true` 的译文判为错误，若认为存在实质冲突须在说明中标注「需主控向用户核对放行」）
- 单句漏译

### LOW（轻微问题）
- 细微翻译不妥当（程度副词、语气词偏差等）

### 不算问题
- 主语补全、句式调整、修辞转换、语气优化

---

## 输出格式

返回 YAML 格式结果：

```yaml
段落: {段落编号}
状态: 通过 | 有问题
问题列表:
  - 类型: 发明剧情 | 篡改剧情 | 删减剧情 | 术语不一致 | 单句漏译 | 细微翻译不妥当
    级别: CRITICAL | MEDIUM | LOW
    说明: "简短描述问题"
    原文片段: "关键原文"
    润色片段: "对应润色"
```

如无问题，输出：
```yaml
段落: {段落编号}
状态: 通过
问题列表: []
```

---

## 注意事项

- 只记录实在的错漏
- 不对正常的润色优化标记问题
- 保持客观，基于原文判断
