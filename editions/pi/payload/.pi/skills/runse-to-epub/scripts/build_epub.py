#!/usr/bin/env python3
"""
端到端 EPUB 打包（Antigravity 常规子集自包含版）：polished/ | output/ 目录 → 最终 EPUB
"""
import argparse
import builtins
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from merge_polished import merge_dir  # noqa: E402

_builtin_print = builtins.print
def _safe_trash(target_path):
    """跨平台安全移入回收站或可恢复备份区（禁止永久删除原稿）"""
    import shutil as _shutil, subprocess as _sp
    from datetime import datetime as _dt
    from pathlib import Path as _Path
    tp = _Path(target_path)
    if not tp.exists():
        return
    if _Path("/usr/bin/trash").exists():
        _sp.run(["/usr/bin/trash", str(tp)], check=True)
        return
    if _shutil.which("gio"):
        r = _sp.run(["gio", "trash", str(tp)])
        if r.returncode == 0:
            return
    backup_dir = tp.parent / ".trash_backup"
    backup_dir.mkdir(parents=True, exist_ok=True)
    stamp = _dt.now().strftime("%Y%m%d_%H%M%S")
    _shutil.move(str(tp), str(backup_dir / f"{stamp}_{tp.name}"))

def print(*args, **kwargs):  # noqa: A001
    kwargs.setdefault('flush', True)
    _builtin_print(*args, **kwargs)

DEFAULT_EPUB_SCRIPTS_CANDIDATES = [
    Path(__file__).resolve().parent.parent.parent / "pixiv-epub-creator/scripts",
]


def find_epub_scripts(custom=None):
    """定位同体系 pixiv-epub-creator 的 scripts 目录"""
    candidates = ([Path(custom)] if custom else []) + DEFAULT_EPUB_SCRIPTS_CANDIDATES
    for p in candidates:
        if p and (p / "create_epub.py").exists() and (p / "fix_epub.py").exists():
            return p
    return None


def run_step(name, cmd):
    """运行子进程步骤，失败时退出"""
    print(f"\n【{name}】 $ {' '.join(str(c) for c in cmd)}")
    r = subprocess.run(cmd)
    if r.returncode != 0:
        print(f"\n❌ {name} 失败（退出码 {r.returncode}）", file=sys.stderr)
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(
        description='polished/ 或 output/ 目录 → EPUB 一键打包'
    )
    parser.add_argument('project_dir', help='项目目录路径')
    parser.add_argument('--title', default=None, help='书名（默认从 project_dir 目录名提取）')
    parser.add_argument('--epub-scripts-dir', default=None, help='pixiv-epub-creator 的 scripts 目录')
    parser.add_argument('--polished-name', default='auto',
                        help='待打包子目录名（默认 auto：若存在 final/*_final.md 优先打包 final，否则打包 polished；也可显式传 polished 或 output）')
    parser.add_argument('--output-dir-name', default='epub',
                        help='EPUB 输出子目录名（默认 epub）')
    parser.add_argument('--no-fix', action='store_true', help='跳过 fix_epub 步骤')
    parser.add_argument('--clean-merged', action='store_true', help='打包后移入回收站清理中间合集 .txt')
    args = parser.parse_args()

    project = Path(args.project_dir).resolve()
    if args.polished_name == 'auto':
        cand_final = project / 'final'
        if cand_final.exists() and (list(cand_final.glob('*_final.md')) or list(cand_final.glob('*_final.txt'))):
            polished_dir = cand_final
        else:
            polished_dir = project / 'polished'
    else:
        polished_dir = project / args.polished_name
    if not polished_dir.exists():
        print(f"❌ 目标文稿目录不存在: {polished_dir}", file=sys.stderr)
        sys.exit(1)

    title = args.title or project.name
    merged_file = project / f"{title}.txt"
    out_dir = project / args.output_dir_name
    out_dir.mkdir(exist_ok=True)
    raw_epub = out_dir / f"{title}.epub"
    fixed_epub = out_dir / f"{title}_final.epub"

    epub_scripts = find_epub_scripts(args.epub_scripts_dir)
    if not epub_scripts:
        print(f"❌ 找不到 pixiv-epub-creator scripts。已尝试: "
              f"{[str(p) for p in DEFAULT_EPUB_SCRIPTS_CANDIDATES]}", file=sys.stderr)
        sys.exit(1)
    print(f"📍 使用 pixiv-epub-creator: {epub_scripts}")

    print(f"\n【步骤 1/3】合并 {polished_dir.name}/ 目录...")
    count, chars = merge_dir(polished_dir, merged_file)
    print(f"   → {count} 章，{chars} 字符 → {merged_file.name}")

    create_cmd = [sys.executable, str(epub_scripts / "create_epub.py"),
                  str(merged_file), "-o", str(raw_epub)]
    images_dir = project / "images"
    if images_dir.exists():
        create_cmd.extend(["--images", str(images_dir)])

    run_step("步骤 2/3 生成 EPUB", create_cmd)

    if args.no_fix:
        print("\n【步骤 3/3】跳过 fix_epub（--no-fix）")
        final_output = raw_epub
    else:
        run_step("步骤 3/3 修复验证 EPUB",
                 [sys.executable, str(epub_scripts / "fix_epub.py"),
                  str(raw_epub), str(fixed_epub)])
        final_output = fixed_epub

    if args.clean_merged and merged_file.exists():
        _safe_trash(merged_file)
        print(f"\n🧹 已移入回收站清理中间文件: {merged_file.name}")

    size_kb = final_output.stat().st_size / 1024
    print(f"\n✅ 打包完成: {final_output}")
    print(f"   大小: {size_kb:.1f} KB，{count} 章")


if __name__ == '__main__':
    main()
