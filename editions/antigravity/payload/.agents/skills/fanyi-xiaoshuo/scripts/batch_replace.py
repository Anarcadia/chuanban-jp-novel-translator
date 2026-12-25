#!/usr/bin/env python3
"""
术语批量替换脚本
在所有已翻译章节中替换指定术语
支持 .md 和 .txt 两种格式
"""

import os
import sys
import re
from pathlib import Path
from datetime import datetime


def batch_replace(project_path: str, old_term: str, new_term: str, 
                  update_terms_file: bool = True, dry_run: bool = False):
    """
    在所有已翻译章节中批量替换术语
    
    Args:
        project_path: 项目目录路径
        old_term: 要替换的旧术语
        new_term: 替换后的新术语
        update_terms_file: 是否同时更新术语表
        dry_run: 试运行，只显示会修改的内容，不实际修改
    """
    
    project_dir = Path(project_path)
    output_dir = project_dir / "output"
    polished_dir = project_dir / "polished"
    rewrite_output_dir = project_dir / "rewrite_output"
    final_dir = project_dir / "final"
    terms_file = project_dir / "config" / "terms.yaml"
    notes_file = project_dir / "config" / "term_notes.yaml"
    
    if not output_dir.exists():
        print(f"✗ output目录不存在: {output_dir}")
        return
    
    # 获取所有已翻译、已润色及已改写的章节文件（支持 output/、polished/、rewrite_output/、final/ 同步替换）
    all_files = []
    for target_d in [output_dir, polished_dir, rewrite_output_dir, final_dir]:
        if target_d.exists():
            all_files.extend([
                f for f in (list(target_d.glob("*.md")) + list(target_d.glob("*.txt")))
                if not f.name.startswith(".")
            ])
    translated_files = sorted(all_files)
    
    if not translated_files:
        print("✗ 没有找到已翻译的章节文件")
        return
    
    print(f"{'[试运行] ' if dry_run else ''}批量替换: '{old_term}' → '{new_term}'")
    print(f"将处理 {len(translated_files)} 个文件")
    print("-" * 50)
    
    total_replacements = 0
    modified_files = []
    
    cursor_line_re = re.compile(r'^\s*<!--\s*(?:TRANSLATION_CURSOR|ERSHEN_CURSOR):.*?-->\s*$')

    for file_path in translated_files:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
        
        # 逐行统计与替换，跳过断点游标注释行（保护 next_jp_anchor 中的日文汉字不被误改）
        lines = content.splitlines(keepends=True)
        count = 0
        new_lines = []
        for line in lines:
            if cursor_line_re.match(line):
                new_lines.append(line)
            else:
                line_count = line.count(old_term)
                count += line_count
                new_lines.append(line.replace(old_term, new_term) if line_count > 0 else line)
        
        if count > 0:
            total_replacements += count
            rel_label = f"{file_path.parent.name}/{file_path.name}"
            modified_files.append((rel_label, count))
            
            if not dry_run:
                # 执行替换
                new_content = "".join(new_lines)
                with open(file_path, "w", encoding="utf-8") as f:
                    f.write(new_content)
            
            print(f"  {rel_label}: {count} 处")
    
    print("-" * 50)
    print(f"共 {len(modified_files)} 个文件，{total_replacements} 处替换")
    
    if dry_run:
        print("\n[试运行模式，未实际修改文件]")
        print("确认无误后，移除 --dry-run 参数执行实际替换")
        return
    
    # 更新术语表（精确整字段匹配 译文 / preferred / zh，防止前缀子串误伤）
    if update_terms_file and terms_file.exists():
        print(f"\n更新术语表: {terms_file}")
        with open(terms_file, "r", encoding="utf-8") as f:
            terms_content = f.read()
        
        term_field_re = re.compile(
            rf'(?m)^(\s*(?:译文|preferred|zh)\s*:\s*["\']?){re.escape(old_term)}(["\']?\s*(?:#.*)?)$'
        )
        new_terms_content, replaced_terms = term_field_re.subn(
            lambda m: f"{m.group(1)}{new_term}{m.group(2)}",
            terms_content,
        )
        if replaced_terms > 0:
            with open(terms_file, "w", encoding="utf-8") as f:
                f.write(new_terms_content)
            print(f"  ✓ 术语表已更新（{replaced_terms} 条）")
    
    # 记录到术语笔记（兼容顶层列表、notes: [] 与已有 notes: 列表字典结构，防止破坏 YAML 语法）
    if notes_file.exists():
        notes_raw = notes_file.read_text(encoding="utf-8")
        ts_str = datetime.now().strftime('%Y-%m-%d %H:%M')
        empty_notes_re = re.compile(r'(?m)^notes:\s*\[\s*\]\s*(?:#.*)?$')
        has_notes_dict_re = re.compile(r'(?m)^notes:\s*(?:#.*)?$')

        if empty_notes_re.search(notes_raw):
            indented_entry = (
                f"notes:\n"
                f"  - 条目: 批量替换_{old_term}\n"
                f"    决策: \"{old_term}\" → \"{new_term}\"\n"
                f"    理由: 用户要求批量替换\n"
                f"    来源: 用户指定\n"
                f"    章节: 批量\n"
                f"    执行时间: \"{ts_str}\"\n"
                f"    影响文件数: {len(modified_files)}\n"
                f"    替换总数: {total_replacements}"
            )
            notes_raw = empty_notes_re.sub(lambda _: indented_entry, notes_raw, count=1)
            if not notes_raw.endswith("\n"):
                notes_raw += "\n"
            notes_file.write_text(notes_raw, encoding="utf-8")
        elif has_notes_dict_re.search(notes_raw):
            prefix = "" if notes_raw.endswith("\n") else "\n"
            indented_entry = (
                f"{prefix}"
                f"  - 条目: 批量替换_{old_term}\n"
                f"    决策: \"{old_term}\" → \"{new_term}\"\n"
                f"    理由: 用户要求批量替换\n"
                f"    来源: 用户指定\n"
                f"    章节: 批量\n"
                f"    执行时间: \"{ts_str}\"\n"
                f"    影响文件数: {len(modified_files)}\n"
                f"    替换总数: {total_replacements}\n"
            )
            with open(notes_file, "a", encoding="utf-8") as f:
                f.write(indented_entry)
        else:
            prefix = "\n" if notes_raw.endswith("\n") else "\n\n"
            note_entry = (
                f"{prefix}"
                f"- 条目: 批量替换_{old_term}\n"
                f"  决策: \"{old_term}\" → \"{new_term}\"\n"
                f"  理由: 用户要求批量替换\n"
                f"  来源: 用户指定\n"
                f"  章节: 批量\n"
                f"  执行时间: \"{ts_str}\"\n"
                f"  影响文件数: {len(modified_files)}\n"
                f"  替换总数: {total_replacements}\n"
            )
            with open(notes_file, "a", encoding="utf-8") as f:
                f.write(note_entry)
        print(f"  ✓ 术语笔记已记录")
    
    print("\n✓ 批量替换完成")


def main():
    if len(sys.argv) < 4:
        print("用法:")
        print("  python batch_replace.py <项目路径> <旧术语> <新术语> [选项]")
        print()
        print("选项:")
        print("  --dry-run       试运行，只显示会修改的内容")
        print("  --no-update     不更新术语表")
        print()
        print("示例:")
        print("  python batch_replace.py ./my_translation 张三 張三")
        print("  python batch_replace.py ./my_translation 张三 張三 --dry-run")
        return
    
    project_path = sys.argv[1]
    old_term = sys.argv[2]
    new_term = sys.argv[3]
    
    dry_run = "--dry-run" in sys.argv
    update_terms = "--no-update" not in sys.argv
    
    batch_replace(project_path, old_term, new_term, update_terms, dry_run)


if __name__ == "__main__":
    main()
