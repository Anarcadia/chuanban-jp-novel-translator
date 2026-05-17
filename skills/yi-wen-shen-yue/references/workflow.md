# 译文审阅详细工作流

## 阶段一：批量检测

### 初始化

```bash
python3 {SCRIPTS_DIR}/init_review.py "<项目路径>"
```

### 检测流程

1. **扫描段落**：读取 polished/ 目录，统计总段落数
2. **分批审阅**：每批 5 个段落并行，批次间串行
3. **三向比对**：
   - 原文 ↔ 翻译：查找漏译、错译、编造
   - 翻译 ↔ 润色：检查改动合理性
   - 原文 ↔ 润色：最终验证无篡改

### 启动检测 Sub-agent

```python
for batch in chunks(segments, 5):
    tasks = []
    for seg in batch:
        tasks.append(Task(
            subagent_type: "general-purpose",
            prompt: f"""
执行 shenyue-jiance skill。

参数:
- 段落编号: {seg}
- source_path: {ROOT}/source/{seg}.md
- translated_path: {ROOT}/output/{seg}_translated.md
- polished_path: {ROOT}/polished/{seg}_polished.md
""",
            model: "opus"  # 检测必须用 opus
        ))
    parallel_launch(tasks)
    # 收集结果，更新 review_log.yaml
```

---

## 阶段二：自动决策

### 决策规则（硬编码）

```python
for segment in all_segments:
    if has_critical or has_medium:
        需要重译
    elif low_count >= 3:
        需要重译
    elif low_count <= 2:
        接受（跳过重译）
```

### 决策输出

```
需要重译: X 个段落
  ├─ 001_a (CRITICAL: 发明剧情)
  └─ 001_b (CRITICAL: 篡改剧情)

接受轻微问题: Y 个段落
  └─ 001_e (仅 1 个 LOW 级问题)
```

---

## 阶段三：自动重译

### 启动重译 Sub-agent

```python
for seg in retranslate_list:
    # 模型选择：仅 LOW 问题且数量≤2 时用 sonnet，其他情况用 opus
    use_model = "sonnet" if (only_low_issues and low_count <= 2) else "opus"

    Task(
        subagent_type: "general-purpose",
        prompt: f"""
执行 shenyue-chongyi skill。

参数:
- 段落编号: {seg}
- source_path: {ROOT}/source/{seg}.md
- translated_path: {ROOT}/output/{seg}_translated.md
- output_path: {ROOT}/polished/{seg}_polished.md
- 问题描述: {问题详情}
""",
        model: use_model
    )
```

---

## 最终报告格式

```
══════════════════════════════════════════
译文审阅完成
══════════════════════════════════════════
总段落: 38

检测结果:
  ✓ 通过: 35
  ✗ 有问题: 3
    ├─ CRITICAL: 2
    ├─ MEDIUM: 0
    └─ LOW: 1

自动决策:
  需要重译: 2 个段落
  接受轻微问题: 1 个段落

重译结果:
  ✓ 已修复: 2 个段落
  ✓ 最终通过: 38/38

所有段落质量达标。
══════════════════════════════════════════
```

---

## 配置文件

### config/review_config.yaml

```yaml
批次大小: 5

检测范围:
  检查内容错误: true
  检查术语错误: true

忽略范围:
  主语补全: true
  句式调整: true
  修辞转换: true
  语气优化: true
```

### config/review_log.yaml

```yaml
审阅范围:
  项目: {项目名}
  总段落数: {数量}

统计摘要:
  通过: 0
  有问题: 0

问题清单:
  - 段落: xxx
    问题列表: [...]

自动决策:
  需要重译: [...]
  已接受: [...]

重译记录:
  - 段落: xxx
    状态: 已完成
```
