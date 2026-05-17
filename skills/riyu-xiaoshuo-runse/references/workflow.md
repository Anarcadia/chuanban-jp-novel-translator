# 润色工作流详细步骤

## 阶段A: 分部概要生成

```
检查 config/parts/ 目录
  ├── 存在且有 part_XX.md 文件 → 跳过，进入阶段B
  └── 不存在或为空 → 调用 fenbu-gaiyao skill 生成，然后拆分为独立文件
```

**拆分规则**：将 part_summaries.yaml 拆分为 config/parts/part_XX.md
- 命名规范：两位数字，如 part_01.md, part_02.md ... part_13.md
- 每个文件约500字，sub-agent直接读取单个文件

## 阶段B: 上下文管理

```
1. 执行 /compact 压缩上下文
2. 重新阅读本 skill（确保润色指令在上下文中）
```

## 阶段C: 批量润色（审改分离）

**每段必须经过一审标注+二审改写两轮处理**：

```python
# 主进程伪代码
ROOT = "/absolute/path/to/project"

# 确保 review/ 目录存在
mkdir(f"{ROOT}/review/")

segments = scan(f"{ROOT}/output/*_translated.md")
done = scan(f"{ROOT}/polished/*_polished.md")
todo = segments - done  # 跳过已完成

for batch in chunks(todo, 5):  # 每批5个
    # === 第一轮：一审逐段审译（必须用 opus） ===
    tasks_round1 = []
    for seg in batch:
        seg_num = int(seg.split('_')[0])
        part_num = ceil(seg_num / 5)
        part_file = f"part_{part_num:02d}.md"
        tasks_round1.append(Task(
            subagent_type: "general-purpose",
            prompt: f"""
执行 runse-yishen skill。

参数:
- project_root: {ROOT}
- segment: {seg}
- part_file: {part_file}
""",
            model: "opus"  # 一审需要高语言敏感性，必须用 opus
        ))

    parallel_launch(tasks_round1)
    print("一审标注完成，启动二审改写...")

    # === 第二轮：二审按标注改写 ===
    tasks_round2 = []
    for seg in batch:
        seg_num = int(seg.split('_')[0])
        part_num = ceil(seg_num / 5)
        part_file = f"part_{part_num:02d}.md"
        tasks_round2.append(Task(
            subagent_type: "general-purpose",
            prompt: f"""
执行 runse-ershen skill。

参数:
- project_root: {ROOT}
- segment: {seg}
- part_file: {part_file}
""",
            model: "sonnet"
        ))

    parallel_launch(tasks_round2)

    # 检查结果（只检查文件存在，不读内容）
    for seg in batch:
        if exists(f"{ROOT}/polished/{seg}_polished.md"):
            print(f"✓ {seg} (二审完成)")
        else:
            print(f"✗ {seg} 失败")

print("✓ 全部润色完成")
```

---

## 批次检查（每批完成后执行）

| 检查项 | 方法 | 异常处理 |
|--------|------|----------|
| 源文件存在 | 检查 output/{seg}_translated.md | 停止，报告 |
| 输出文件存在 | 检查 polished/{seg}_polished.md | 重跑二审 |
| 文件配对 | review 和 polished 一一对应 | 补充处理 |

---

## 分部概要对应规则

| 段落号 | 概要文件 |
|--------|----------|
| 1-5    | part_01.md |
| 6-10   | part_02.md |
| 31-35  | part_07.md |
| 36-40  | part_08.md |

**计算公式**：
```python
seg_num = 35                           # 章节号
part_num = ceil(seg_num / 5)           # 35 → 7
part_file = f"part_{part_num:02d}.md"  # "part_07.md"
```

---

## 统计（可选）

润色完成后可统计改写量：

```bash
# 统计各章节标注数量
grep -c '### 第.*段' review/*.md
```

此统计可用于：
- 分析译文质量问题分布
- 针对性优化翻译提示词
- 追踪润色效果改进
