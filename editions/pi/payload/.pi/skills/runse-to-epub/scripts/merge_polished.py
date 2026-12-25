#!/usr/bin/env python3
"""
合并 polished/ 目录的多格式润色稿，生成 create_epub.py 可解析的合集文件。

输入：polished_dir 下有 NNNN_第N章.txt_polished.md 文件（支持 6 种格式变体）
输出：单个合集 .txt 文件，章节标题"第N章"单独成行（符合 create_epub.py 的解析正则）

格式变体处理策略：
从文件头连续跳过元信息行（# 标题 / [NNN] 编号 / ──── 分隔线 / 单独的"第N章" / 空行），
遇到首个正文行停止；同时从 `## 第X话 副标题` 抽取副标题，前置到正文开头保留语义。

既可独立运行（CLI），也可被 build_epub.py import 调用。
"""
import argparse
import re
import sys
import builtins
from pathlib import Path

# 强制 stdout 无缓冲：被 build_epub.py import 调用时，避免 print 输出与 subprocess 交错乱序
_builtin_print = builtins.print
def print(*args, **kwargs):  # noqa: A001
    kwargs.setdefault('flush', True)
    _builtin_print(*args, **kwargs)

# 头部元信息行：连续出现时跳过
SKIP_PATTERNS = [
    re.compile(r'^#'),                # markdown 标题（# / ## / ###）
    re.compile(r'^\[\d+\]'),          # [001] 编号行
    re.compile(r'^\d{3}\s'),          # 003 第02話... 纯数字编号
    re.compile(r'^─{3,}'),            # ──── 分隔线
    re.compile(r'^第\d+章\s*$'),      # 单独的"第N章"行（避免和重新插入的章节标题重复）
    re.compile(r'^\s*$'),             # 空行
]

# 从 ## 第X话 副标题 行提取副标题文本
SUBTITLE_PATTERN = re.compile(r'^#{1,6}\s+(第\d+[话話].*)$')

# 粗体标记（create_epub.py 不渲染 markdown，保留 ** 会显示为字面符号）
BOLD_PATTERN = re.compile(r'\*\*(.+?)\*\*')


# 断点续传游标注释正则（防止未完成的半成品游标混入最终 EPUB 正文）
CURSOR_PATTERN = re.compile(r'^\s*<!--\s*(?:TRANSLATION_CURSOR|ERSHEN_CURSOR):.*?-->\s*$', re.MULTILINE)


def extract_body(content: str, file_label: str = ""):
    """
    从 polished 文件内容提取正文。
    返回 (subtitle, body)：subtitle 可能为 None。
    """
    cursor_matches = CURSOR_PATTERN.findall(content)
    if cursor_matches:
        print(f"  ⚠️ 警告: {file_label or 'polished文件'} 中检测到未清除的断点游标 {cursor_matches[0].strip()}，合并时已自动剥离游标注释")
        content = CURSOR_PATTERN.sub('', content)

    lines = content.split('\n')
    subtitle = None
    body_start = None

    for i, line in enumerate(lines):
        # 先尝试提取副标题（## 第X话 XXX）
        m = SUBTITLE_PATTERN.match(line)
        if m:
            subtitle = m.group(1).strip()
            continue
        # 检查是否为应跳过的元信息行
        if any(p.match(line) for p in SKIP_PATTERNS):
            continue
        # 首个非元信息行 = 正文起点
        body_start = i
        break

    if body_start is None:
        # 整个文件都是元信息（异常情况）
        return subtitle, ''

    body = '\n'.join(lines[body_start:]).strip()
    # 清洗 markdown 粗体标记 **XXX** → XXX
    body = BOLD_PATTERN.sub(r'\1', body)
    # 清除孤立的"第N章"整行（数字 + 中文数字），避免下游 create_epub.py 的章节正则
    # 误匹配正文导致章节被拦腰截断。来源场景：
    #   - 某 polished 文件正文里残留的"第N章"行（worker 元信息重复，如第67章）
    #   - 设定资料章里作为小节标签的"第二章"/"第三章"等（如状态变化阶段说明）
    # 仅删除"整行恰好是第N章"的行；不影响"第N章 中文标题"这种有内容的行。
    # 行首允许半角/全角空格（段首缩进 　），因为 create_epub.parse_chapters
    # 用 line.strip() 匹配，全角空格会被剥离后命中正则。
    body = re.sub(r'(?m)^[ \t　]*第[0-9一二三四五六七八九十百千]+章[ \t　]*\n', '', body)

    return subtitle, body


def merge_dir(polished_dir, output_file, verbose=True):
    """
    合并 polished_dir 下所有 *_polished.md 文件到 output_file。
    支持：
      1. NNNN_第N章.txt_polished.md 传统格式
      2. 001_a_..._polished.md、001_b_..._polished.md 分段章节（自动合并去重）
      3. 001_..._polished.md 数字序号格式
    返回 (章节数, 总字符数)。
    """
    polished_dir = Path(polished_dir)
    files = sorted(polished_dir.glob("*_final.md"))
    if not files:
        files = sorted(polished_dir.glob("*_polished.md"))
    if not files:
        files = sorted(
            f for f in polished_dir.glob("*.md")
            if not f.name.endswith(".bak.md") and not f.name.startswith(".")
        )
    if not files:
        raise ValueError(f"❌ 未找到可合并的章节 .md 文件 (*_final.md / *_polished.md / *.md): {polished_dir}")

    from collections import defaultdict
    groups = defaultdict(list)
    skipped = []

    for f in files:
        # 1. 尝试匹配 第(\d+)章
        m = re.search(r'第(\d+)章', f.name)
        if m:
            groups[int(m.group(1))].append(("", f))
            continue

        # 2. 匹配分段格式: ^(\d+)_([a-z]{1,2})(?:_|$)
        m = re.match(r'^(\d+)_([a-z]{1,2})(?:_|$)', f.name)
        if m:
            groups[int(m.group(1))].append((m.group(2), f))
            continue

        # 3. 匹配通用数字开头: ^(\d+)
        m = re.match(r'^(\d+)', f.name)
        if m:
            groups[int(m.group(1))].append(("", f))
            continue

        skipped.append(f.name)

    if skipped and verbose:
        print(f"  ⚠️ 跳过 {len(skipped)} 个无法解析章节号的文件: {skipped[:3]}{'...' if len(skipped)>3 else ''}")

    if not groups:
        raise ValueError(f"❌ 未能从 *_polished.md 解析出有效章节号: {polished_dir}")

    chapters = []
    for chap_num in sorted(groups.keys()):
        seg_list = sorted(groups[chap_num], key=lambda x: (len(x[0]), x[0]))
        combined_body_parts = []
        chap_subtitle = None

        for idx, (seg_id, f) in enumerate(seg_list):
            content = f.read_text(encoding='utf-8')
            subtitle, body = extract_body(content, f.name)

            if not chap_subtitle and subtitle:
                chap_subtitle = subtitle

            # 如果没有从 ## 提取出 subtitle，尝试从首行中提取 - 后面的中文标题
            if not chap_subtitle:
                for first_line in content.splitlines()[:5]:
                    first_line = first_line.strip()
                    if '-' in first_line and ('[' in first_line or first_line.startswith('#')):
                        chap_subtitle = first_line.split('-', 1)[1].strip()
                        break

            if idx == 0:
                combined_body_parts.append(body)
            else:
                # 分段拼接：去掉首个段落（切分时的 overlap 句）
                lines = body.split('\n\n')
                if len(lines) > 1:
                    lines = lines[1:]  # 跳过重叠的首段
                trimmed = '\n\n'.join(lines).strip()
                if trimmed:
                    combined_body_parts.append(trimmed)

        full_chapter_body = '\n\n'.join(combined_body_parts).strip()
        if not full_chapter_body and verbose:
            print(f"  ⚠️ 章节 {chap_num} 正文为空")
        chapters.append((chap_num, chap_subtitle, full_chapter_body))

    # 组装合集（章节标题"第N章"单独成行 → 符合 create_epub.py 正则 ^第\d+章$）
    parts = []
    for chap_num, subtitle, body in chapters:
        parts.append(f"第{chap_num}章\n\n")
        if subtitle:
            parts.append(f"{subtitle}\n\n")
        parts.append(body)
        parts.append("\n\n\n")  # 章节间分隔

    full_text = ''.join(parts)
    Path(output_file).write_text(full_text, encoding='utf-8')

    return len(chapters), len(full_text)


def main():
    parser = argparse.ArgumentParser(
        description='合并 polished/ 目录的多格式润色稿为 create_epub.py 可解析的合集'
    )
    parser.add_argument('polished_dir', help='polished 目录路径')
    parser.add_argument('-o', '--output', required=True, help='输出合集文件路径（.txt）')
    args = parser.parse_args()

    try:
        count, chars = merge_dir(args.polished_dir, args.output)
    except Exception as e:
        print(f"\n❌ {e}", file=sys.stderr)
        sys.exit(1)

    size_kb = Path(args.output).stat().st_size / 1024
    print(f"✅ 合并 {count} 章，{chars} 字符（{size_kb:.1f} KB）→ {args.output}")

    # 验证：统计章节标记数
    full_text = Path(args.output).read_text(encoding='utf-8')
    markers = re.findall(r'^第\d+章$', full_text, re.MULTILINE)
    status = "✅" if len(markers) == count else "⚠️"
    print(f"{status} 章节标记数: {len(markers)}（应等于章节数 {count}）")


if __name__ == '__main__':
    main()
