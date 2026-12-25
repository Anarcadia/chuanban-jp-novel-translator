#!/usr/bin/env python3
"""
章节整合脚本
将所有已翻译章节合并为单一md文件
支持分段章节的智能合并（处理重叠部分）
支持 .md 和 .txt 两种格式输入，统一输出 .md
"""

import os
import sys
import re
import yaml
from difflib import SequenceMatcher
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from collections import defaultdict


def natural_sort_key(s):
    """自然排序键，处理数字排序"""
    return [int(text) if text.isdigit() else text.lower()
            for text in re.split(r'(\d+)', str(s))]


def load_segment_map(project_path: Path) -> Optional[Dict]:
    """加载分段映射配置"""
    segment_map_file = project_path / "config" / "segment_map.yaml"
    if segment_map_file.exists():
        with open(segment_map_file, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    return None


def parse_segment_filename(filename: str) -> Tuple[str, Optional[str]]:
    """
    解析文件名，提取章节ID和分段标识

    例如:
    - "001_第一章_xxx.md" -> ("001", None)
    - "001_a_第一章_xxx.md" -> ("001", "a")
    - "027_a.md" / "027_a_translated.md" -> ("027", "a")
    - "001_第一章_xxx_translated.txt" -> ("001", None)  # 兼容旧格式
    """
    # 先去掉扩展名，再去掉可选的 _translated / _polished / _final 后缀
    stem = Path(filename).stem
    for suffix in ("_translated", "_polished", "_final"):
        if stem.endswith(suffix):
            stem = stem[:-len(suffix)]
            break

    # 检查是否为分段文件（格式：数字_字母 或 数字_字母_标题，支持 a-z 及 aa-zz）
    match = re.match(r'^(\d+)_([a-z]{1,2})(?:_|$)', stem)
    if match:
        return match.group(1), match.group(2)

    # 普通章节文件，提取章节号
    match = re.match(r'^(\d+)', stem)
    if match:
        return match.group(1), None

    return stem, None


def strip_cursor_comments(content: str, file_label: str = "") -> str:
    """检查并剥离未完成的断点续传游标注释（TRANSLATION_CURSOR / ERSHEN_CURSOR）"""
    cursor_pattern = re.compile(r'^\s*<!--\s*(?:TRANSLATION_CURSOR|ERSHEN_CURSOR):.*?-->\s*$', re.MULTILINE)
    matches = cursor_pattern.findall(content)
    if matches:
        print(f"  ⚠️ 警告: {file_label} 中检测到未清除的断点游标 {matches[0].strip()}（该章节可能未完成全部批次），合并时已自动剥离游标注释")
        content = cursor_pattern.sub("", content).strip()
    return content


# 分段文件顶部标题块元信息行正则（用于合并后续分段 001_b / 001_c 时剥离重复章节头）
SEGMENT_HEADER_TITLE_PATTERNS = [
    re.compile(r'^#\s+'),             # markdown 一级标题（# [001] ...）
    re.compile(r'^\[\d+\]'),          # [001] 编号标题行
    re.compile(r'^\d{3}\s+\S'),       # 001 章节标题行
]
SEGMENT_HEADER_DIVIDER_RE = re.compile(r'^─{3,}\s*$')


def strip_segment_header(lines: List[str]) -> List[str]:
    """
    剥离后续分段（如 001_b, 001_c）开头重复的 4 行章节双标题与全角破折号分隔线。
    最多扫描前 8 行；一旦遇到 ────────────── 分隔线，跳过其后紧随的空行即刻终止，绝不吞噬正文段落。
    """
    idx = 0
    max_scan = min(len(lines), 8)
    while idx < max_scan:
        line = lines[idx]
        if not line.strip():
            idx += 1
            continue
        if SEGMENT_HEADER_DIVIDER_RE.match(line):
            idx += 1
            while idx < len(lines) and not lines[idx].strip():
                idx += 1
            return lines[idx:]
        if idx < 5 and any(p.match(line) for p in SEGMENT_HEADER_TITLE_PATTERNS):
            idx += 1
            continue
        break
    return lines[idx:]


def _normalize_for_overlap(text: str) -> str:
    """归一化段落文本用于分段交界重叠比对（忽略标点与空白微差）"""
    return re.sub(r'[\s\W_]+', '', text)


def _is_overlap_match(line_a: str, tail_candidates: List[str]) -> bool:
    """判断段落是否与上一段末尾候选段落实质重复（精确匹配或归一化相似度 >= 0.78）"""
    if line_a in tail_candidates:
        return True
    norm_a = _normalize_for_overlap(line_a)
    if len(norm_a) < 6:
        return False
    for cand in tail_candidates:
        norm_b = _normalize_for_overlap(cand)
        if not norm_b:
            continue
        if norm_a == norm_b:
            return True
        if len(norm_a) >= 10 and len(norm_b) >= 10:
            if SequenceMatcher(None, norm_a, norm_b).ratio() >= 0.78:
                return True
    return False


def merge_segment_contents(segment_files: List[Path], segment_info: Optional[Dict],
                           overlap_lines: int = 3) -> str:
    """
    合并分段章节的内容，剥离后续分段重复的章节头并智能处理重叠部分

    Args:
        segment_files: 分段文件列表（已排序）
        segment_info: 分段映射信息
        overlap_lines: 重叠段落/行数

    Returns:
        合并后的内容
    """
    if len(segment_files) == 1:
        with open(segment_files[0], 'r', encoding='utf-8') as f:
            return strip_cursor_comments(f.read().strip(), segment_files[0].name)

    merged_parts = []
    prev_tail_nonempty: List[str] = []
    effective_overlap = overlap_lines if overlap_lines > 0 else 3

    for i, file_path in enumerate(segment_files):
        with open(file_path, 'r', encoding='utf-8') as f:
            content = strip_cursor_comments(f.read().strip(), file_path.name)

        lines = content.split('\n')

        if i == 0:
            # 第一段：保留全部（含章节顶部双标题与分隔线），但提取尾部时基于剥离标题后的正文
            merged_parts.append(content)
            body_lines = strip_segment_header(lines)
        else:
            # 后续分段：
            # 1) 先剥离分段开头重复的 4 行章节标题块（# [001]... / [001]... / ──────）
            body_lines = strip_segment_header(lines)

            # 2) 检查开头前 effective_overlap 个非空段落中是否有与上一段末尾实质重复的重叠段
            if effective_overlap > 0 and body_lines and prev_tail_nonempty:
                tail_candidates = prev_tail_nonempty[-effective_overlap * 2:]
                skip_idx = 0
                nonempty_checked = 0
                probe_idx = 0
                while probe_idx < len(body_lines) and nonempty_checked < effective_overlap:
                    stripped = body_lines[probe_idx].strip()
                    if not stripped:
                        probe_idx += 1
                        continue
                    nonempty_checked += 1
                    if _is_overlap_match(stripped, tail_candidates):
                        probe_idx += 1
                        while probe_idx < len(body_lines) and not body_lines[probe_idx].strip():
                            probe_idx += 1
                        skip_idx = probe_idx
                    else:
                        probe_idx += 1
                if skip_idx > 0:
                    body_lines = body_lines[skip_idx:]

            merged_parts.append('\n'.join(body_lines).strip())

        nonempty = [ln.strip() for ln in body_lines if ln.strip()]
        prev_tail_nonempty = nonempty[-max(effective_overlap * 2, 6):]

    return '\n\n'.join(part for part in merged_parts if part)


def group_files_by_chapter(translated_files: List[Path]) -> Dict[str, List[Path]]:
    """
    将文件按章节分组

    Returns:
        章节ID -> 文件列表 的映射
    """
    groups = defaultdict(list)

    for file_path in translated_files:
        chapter_id, segment_id = parse_segment_filename(file_path.name)
        groups[chapter_id].append((segment_id or "", file_path))

    # 对每个章节内的文件按分段ID排序（单字母 a-z 在前，双字母 aa-zz 在后）
    result = {}
    for chapter_id, files in groups.items():
        sorted_files = [f for _, f in sorted(files, key=lambda x: (len(x[0]), x[0]))]
        result[chapter_id] = sorted_files

    return result


def get_chapter_display_name(chapter_id: str, source_dir: Path) -> str:
    """
    获取章节的显示名称
    尝试从 source 目录找到对应的源文件名，若为分段文件则自动剥离分段标识（如 _a_ / _b_）
    """
    # 查找匹配的源文件并排序
    for ext in ['md', 'txt']:
        pattern = f"{chapter_id}_*.{ext}"
        matches = sorted(source_dir.glob(pattern), key=natural_sort_key)
        if matches:
            stem = matches[0].stem
            # 将 "001_a_标题" 还原为 "001_标题"，将纯 "001_a" 还原为 "第001章"
            cleaned = re.sub(r'^(\d+)_[a-z]{1,2}_', r'\1_', stem)
            if re.match(r'^\d+_[a-z]{1,2}$', cleaned):
                return f"第{chapter_id}章"
            return cleaned

    return f"第{chapter_id}章"


def merge_chapters(project_path: str, output_filename: str = None,
                   add_chapter_markers: bool = True, separator: str = "\n\n",
                   prefer_polished: bool = True):
    """
    合并所有已翻译（优先使用 polished/ 润色终稿，无润色稿时回退至 output/ 初译稿）章节为单一文件

    Args:
        project_path: 项目目录路径
        output_filename: 输出文件名，默认为 full_translation.md
        add_chapter_markers: 是否添加章节分隔标记
        separator: 章节之间的分隔符
        prefer_polished: 是否优先合并 polished/ 目录下的润色稿（默认 True）
    """

    project_dir = Path(project_path)
    output_dir = project_dir / "output"
    polished_dir = project_dir / "polished"
    source_dir = project_dir / "source"
    final_dir = project_dir / "final"

    if not output_dir.exists() and not polished_dir.exists():
        print(f"✗ output 与 polished 目录均不存在: {project_dir}")
        return

    # 加载分段映射
    segment_map = load_segment_map(project_dir)
    has_segments = segment_map and segment_map.get("summary", {}).get("chapters_need_segmentation", 0) > 0

    if has_segments:
        print("📊 检测到分段映射，将进行智能合并")
        overlap_lines = segment_map.get("config", {}).get("overlap_lines", 3)
    else:
        overlap_lines = 3

    # 获取定制改写终稿（*_final）、标准润色稿与初译稿：若开启 prefer_polished，优先级为 final/*_final.* > polished/ > output/
    stage4_final_files = [
        f for f in (list(final_dir.glob("*_final.md")) + list(final_dir.glob("*_final.txt")))
        if not f.name.startswith(".")
    ] if (prefer_polished and final_dir.exists()) else []

    polished_files = [
        f for f in (list(polished_dir.glob("*.md")) + list(polished_dir.glob("*.txt")))
        if not f.name.startswith(".")
    ] if (prefer_polished and polished_dir.exists()) else []

    raw_output_files = [
        f for f in (list(output_dir.glob("*.md")) + list(output_dir.glob("*.txt")))
        if not f.name.startswith(".")
    ] if output_dir.exists() else []

    if stage4_final_files or polished_files:
        selected_by_key: Dict[Tuple[str, Optional[str]], Path] = {}
        for f in raw_output_files:
            selected_by_key[parse_segment_filename(f.name)] = f
        for f in polished_files:
            selected_by_key[parse_segment_filename(f.name)] = f
        for f in stage4_final_files:
            selected_by_key[parse_segment_filename(f.name)] = f
        all_files = list(selected_by_key.values())
        if stage4_final_files:
            print(f"✨ 优先采用 final/ 第四步专属改写终稿（共 {len(stage4_final_files)} 个改写文件，合计合并 {len(all_files)} 个文件）")
        else:
            print(f"✨ 优先采用 polished/ 润色稿（共 {len(polished_files)} 个润色文件，合计合并 {len(all_files)} 个文件）")
    else:
        all_files = raw_output_files

    translated_files = sorted(all_files, key=natural_sort_key)

    if not translated_files:
        print("✗ 没有找到已翻译的章节文件")
        return

    print(f"找到 {len(translated_files)} 个翻译文件")

    # 按章节分组
    chapter_groups = group_files_by_chapter(translated_files)
    sorted_chapters = sorted(chapter_groups.keys(), key=natural_sort_key)

    print(f"共 {len(sorted_chapters)} 个章节")

    # 确保final目录存在
    final_dir.mkdir(parents=True, exist_ok=True)

    # 确定输出文件名（统一使用 .md 格式）
    if output_filename is None:
        output_filename = "full_translation.md"

    output_path = final_dir / output_filename

    # 合并内容
    merged_content = []
    segment_merge_count = 0

    for chapter_id in sorted_chapters:
        files = chapter_groups[chapter_id]

        # 获取章节显示名称
        chapter_name = get_chapter_display_name(chapter_id, source_dir)

        if len(files) > 1:
            # 多个分段文件，需要合并
            print(f"  合并分段: {chapter_name} ({len(files)} 段)")
            content = merge_segment_contents(files, segment_map, overlap_lines)
            segment_merge_count += 1
        else:
            # 单个文件，直接读取
            print(f"  处理: {chapter_name}")
            with open(files[0], "r", encoding="utf-8") as f:
                content = strip_cursor_comments(f.read().strip(), files[0].name)

        if add_chapter_markers:
            marker = f"{'=' * 20} {chapter_name} {'=' * 20}"
            merged_content.append(marker)

        merged_content.append(content)

    # 写入合并文件
    final_content = separator.join(merged_content)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(final_content)

    # 统计信息
    total_chars = len(final_content)
    total_lines = final_content.count('\n') + 1

    print("-" * 50)
    print(f"✓ 合并完成: {output_path}")
    print(f"  总字符数: {total_chars:,}")
    print(f"  总行数: {total_lines:,}")
    print(f"  章节数: {len(sorted_chapters)}")
    if segment_merge_count > 0:
        print(f"  分段合并: {segment_merge_count} 个章节")


def main():
    if len(sys.argv) < 2:
        print("用法:")
        print("  python merge_output.py <项目路径> [输出文件名] [选项]")
        print()
        print("选项:")
        print("  --no-markers    不添加章节分隔标记")
        print()
        print("说明:")
        print("  自动检测 config/segment_map.yaml，对分段章节进行智能合并")
        print("  支持 .md 和 .txt 两种格式输入，统一输出 .md")
        print("  分段文件命名格式：027_a_translated.md, 027_b_translated.md")
        print()
        print("示例:")
        print("  python merge_output.py ./my_translation")
        print("  python merge_output.py ./my_translation my_novel.txt")
        print("  python merge_output.py ./my_translation output.txt --no-markers")
        return

    project_path = sys.argv[1]

    output_filename = None
    for arg in sys.argv[2:]:
        if not arg.startswith("--"):
            output_filename = arg
            break

    add_markers = "--no-markers" not in sys.argv
    prefer_polished = "--raw-output" not in sys.argv

    merge_chapters(project_path, output_filename, add_markers, prefer_polished=prefer_polished)


if __name__ == "__main__":
    main()
