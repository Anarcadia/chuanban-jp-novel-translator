#!/usr/bin/env python3
"""
翻译小说 Skills 工作流 - 部署自检脚本

用法:
    python3 verify.py

检查项:
    1. 工具包目录结构完整
    2. 所有 Skills 含 SKILL.md 且 frontmatter 合法
    3. 所有脚本可被 Python 解析
    4. assets 模板齐全
    5. 端到端跑 init_project / novel_splitter --scan / init_review
"""

import sys
import shutil
import subprocess
import tempfile
from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent

EXPECTED_SKILLS = [
    "chai-fen-sao-miao",
    "fanyi-xiaoshuo",
    "fanyi-xiaoshuo-worker",
    "fenbu-gaiyao",
    "riyu-xiaoshuo-runse",
    "runse-yishen",
    "runse-ershen",
    "shenyue-jiance",
    "shenyue-chongyi",
    "yi-wen-shen-yue",
    "term-cleanup",
]

EXPECTED_SCRIPTS = [
    "init_project.py",
    "init_review.py",
    "novel_splitter.py",
    "prepare_source.py",
    "segment_analyzer.py",
    "merge_output.py",
    "batch_replace.py",
    "rollback.py",
    "external_api_check.py",
    "create_epub.py",
    "fix_epub.py",
    "extract_covers.py",
    "download_covers.py",
]

EXPECTED_TEMPLATES = {
    "skills/fanyi-xiaoshuo/assets/project_template": [
        "terms.yaml",
        "term_notes.yaml",
        "summary.yaml",
        "check_config.yaml",
        "check_log.yaml",
        "progress.yaml",
    ],
    "skills/riyu-xiaoshuo-runse/assets/project_template": [
        "polish_config.yaml",
        "polish_log.yaml",
    ],
}


passed = 0
failed = 0
warnings = 0


def ok(msg: str):
    global passed
    passed += 1
    print(f"  ✓ {msg}")


def fail(msg: str):
    global failed
    failed += 1
    print(f"  ✗ {msg}")


def warn(msg: str):
    global warnings
    warnings += 1
    print(f"  ⚠ {msg}")


def section(name: str):
    print(f"\n[{name}]")


def check_structure():
    section("1. 目录结构")
    for sub in ("skills", "scripts", "examples"):
        if (PACKAGE_DIR / sub).is_dir():
            ok(f"{sub}/ 存在")
        else:
            fail(f"{sub}/ 缺失")

    if (PACKAGE_DIR / "README.md").is_file():
        ok("README.md 存在")
    else:
        fail("README.md 缺失")


def check_skills():
    section("2. Skills 完整性")
    skills_dir = PACKAGE_DIR / "skills"
    for skill in EXPECTED_SKILLS:
        skill_md = skills_dir / skill / "SKILL.md"
        if not skill_md.is_file():
            fail(f"{skill}/SKILL.md 缺失")
            continue
        content = skill_md.read_text(encoding="utf-8")
        if not content.startswith("---"):
            fail(f"{skill}/SKILL.md 无 frontmatter")
            continue
        end = content.find("---", 3)
        if end == -1:
            fail(f"{skill}/SKILL.md frontmatter 未闭合")
            continue
        front = content[3:end]
        if "name:" not in front or "description:" not in front:
            fail(f"{skill}/SKILL.md 缺 name 或 description")
            continue
        ok(f"{skill}")


def check_scripts():
    section("3. 脚本完整性与可解析性")
    scripts_dir = PACKAGE_DIR / "scripts"
    for s in EXPECTED_SCRIPTS:
        p = scripts_dir / s
        if not p.is_file():
            fail(f"{s} 缺失")
            continue
        result = subprocess.run(
            [sys.executable, "-c", f"import ast; ast.parse(open(r'{p}', encoding='utf-8').read())"],
            capture_output=True,
        )
        if result.returncode == 0:
            ok(f"{s}")
        else:
            fail(f"{s} 解析失败: {result.stderr.decode().strip()}")


def check_templates():
    section("4. assets 模板")
    for rel, files in EXPECTED_TEMPLATES.items():
        base = PACKAGE_DIR / rel
        if not base.is_dir():
            fail(f"{rel}/ 缺失")
            continue
        for f in files:
            if (base / f).is_file():
                ok(f"{rel}/{f}")
            else:
                fail(f"{rel}/{f} 缺失")


def check_end_to_end():
    section("5. 端到端实跑")
    tmp = Path(tempfile.mkdtemp(prefix="verify_translate_"))
    try:
        # init_project
        r = subprocess.run(
            [
                sys.executable,
                str(PACKAGE_DIR / "scripts" / "init_project.py"),
                "create",
                str(tmp / "proj"),
                "测试",
                "日语",
                "中文",
            ],
            capture_output=True,
            text=True,
        )
        if r.returncode == 0 and (tmp / "proj" / "config" / "terms.yaml").exists():
            ok("init_project.py 创建项目并 copy 模板")
        else:
            fail(f"init_project.py 失败: {r.stderr.strip() or r.stdout.strip()}")
            return

        # init_review
        r = subprocess.run(
            [
                sys.executable,
                str(PACKAGE_DIR / "scripts" / "init_review.py"),
                str(tmp / "proj"),
            ],
            capture_output=True,
            text=True,
        )
        if r.returncode == 0:
            ok("init_review.py 初始化审阅配置")
        else:
            fail(f"init_review.py 失败: {r.stderr.strip()}")

        # novel_splitter --scan on sample
        sample = PACKAGE_DIR / "examples" / "sample_jp_novel.txt"
        if not sample.is_file():
            warn("examples/sample_jp_novel.txt 缺失，跳过扫描测试")
        else:
            r = subprocess.run(
                [
                    sys.executable,
                    str(PACKAGE_DIR / "scripts" / "novel_splitter.py"),
                    "--scan",
                    str(sample),
                ],
                capture_output=True,
                text=True,
            )
            if r.returncode == 0 and "章级：3 个" in r.stdout:
                ok("novel_splitter.py --scan 识别出 3 章")
            else:
                fail(f"novel_splitter.py --scan 输出异常: {r.stdout[:200]}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    print("=" * 60)
    print("翻译小说 Skills 工作流 - 部署自检")
    print(f"包根目录: {PACKAGE_DIR}")
    print("=" * 60)

    check_structure()
    check_skills()
    check_scripts()
    check_templates()
    check_end_to_end()

    print("\n" + "=" * 60)
    print(f"通过 {passed}  失败 {failed}  警告 {warnings}")
    if failed == 0:
        print("✅ 自检全部通过，工具包可正常使用。")
        return 0
    else:
        print("❌ 自检未通过，请按上方提示排查。")
        return 1


if __name__ == "__main__":
    sys.exit(main())
