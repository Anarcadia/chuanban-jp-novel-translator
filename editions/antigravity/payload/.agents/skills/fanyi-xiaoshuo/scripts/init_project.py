#!/usr/bin/env python3
"""
项目初始化脚本（Antigravity 标准版）
创建翻译项目目录结构与工作台账配置文件，并自动继承初始化向导设定的全局默认翻译模式与 +1 改写开关。
"""

import shutil
import sys
from datetime import datetime
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
TEMPLATE_DIR = SKILL_DIR / "assets" / "project_template"
WORKER_MODELS_TEMPLATE = SKILL_DIR / "assets" / "default_worker_models.yaml"
WORKSPACE_DEFAULTS_FILE = SKILL_DIR / "assets" / "workspace_defaults.yaml"


def _load_workspace_defaults() -> dict:
    defaults = {
        "default_preset": "refined",
        "default_work_mode": "询问模式",
        "writer_use_hydrogen": False,
        "enable_stage4_rewriter": False,
    }
    if not WORKSPACE_DEFAULTS_FILE.exists():
        return defaults
    try:
        import yaml
        data = yaml.safe_load(WORKSPACE_DEFAULTS_FILE.read_text(encoding="utf-8")) or {}
        if isinstance(data, dict):
            defaults.update({k: v for k, v in data.items() if k in defaults})
    except Exception:
        # 无 PyYAML 时做极简行解析回退
        for line in WORKSPACE_DEFAULTS_FILE.read_text(encoding="utf-8").splitlines():
            s = line.split("#", 1)[0].strip()
            if ":" not in s:
                continue
            k, v = [x.strip().strip('"').strip("'") for x in s.split(":", 1)]
            if k in ("default_preset", "default_work_mode") and v:
                defaults[k] = v
            elif k in ("writer_use_hydrogen", "enable_stage4_rewriter"):
                defaults[k] = (v.lower() == "true")
    return defaults


def _apply_defaults_to_worker_models(dst_yaml: Path, ws_defaults: dict):
    if not dst_yaml.exists():
        return
    preset = ws_defaults.get("default_preset", "refined")
    if preset not in ("refined", "fast"):
        preset = "refined"
    use_h2 = bool(ws_defaults.get("writer_use_hydrogen", False))
    enable_s4 = bool(ws_defaults.get("enable_stage4_rewriter", False))

    writer_model = "Gemini Hydrogen (High)" if use_h2 else "Gemini Helium (High)"
    reviewer_model = "Gemini Neon (High)" if preset == "fast" else "Gemini Carbon (Medium)"

    txt = dst_yaml.read_text(encoding="utf-8")
    txt = txt.replace('active_preset: "refined"', f'active_preset: "{preset}"', 1)
    if use_h2:
        txt = txt.replace('model: "Gemini Helium (High)" # 可选: "Gemini Hydrogen (High)"',
                          f'model: "{writer_model}" # 可选: "Gemini Hydrogen (High)"')
    if preset == "fast":
        txt = txt.replace('model: "Gemini Carbon (Medium)" # 快速翻译版: "Gemini Neon (High)"',
                          f'model: "{reviewer_model}" # 日语精翻版: "Gemini Carbon (Medium)"')
    if enable_s4:
        old_block = (
            'stage4_stylistic_rewriter:\n'
            '  stage: "4_hidden_rewrite_reserved"\n'
            '  status: "reserved_decoupled_to_pi"\n'
            '  enabled: false\n'
            '  agent_profile: null\n'
            '  runner: null\n'
            '  model: null'
        )
        new_block = (
            'stage4_stylistic_rewriter:\n'
            '  stage: "4_custom_stylistic_rewrite"\n'
            '  status: "active_custom_style"\n'
            '  enabled: true\n'
            '  agent_profile: "agy-trans-rewriter"\n'
            '  runner: "invoke_subagent"\n'
            f'  model: "{reviewer_model}"'
        )
        txt = txt.replace(old_block, new_block)
    dst_yaml.write_text(txt, encoding="utf-8")


def create_project(project_path: str, project_name: str, source_lang: str, target_lang: str):
    """创建翻译项目目录结构并应用工作区全局默认偏好"""
    project_dir = Path(project_path)
    ws_defaults = _load_workspace_defaults()
    enable_s4 = bool(ws_defaults.get("enable_stage4_rewriter", False))
    preset = ws_defaults.get("default_preset", "refined")
    work_mode = ws_defaults.get("default_work_mode", "询问模式")

    directories = [
        "config",
        "source",
        "output",
        "review",
        "polished",
        "logs",
        "epub",
    ]
    if enable_s4:
        directories.append("final")

    for d in directories:
        (project_dir / d).mkdir(parents=True, exist_ok=True)

    config_files = [
        "terms.yaml",
        "term_notes.yaml",
        "summary.yaml",
        "check_config.yaml",
        "check_log.yaml",
    ]

    for f in config_files:
        src = TEMPLATE_DIR / f
        dst = (project_dir / "logs" / f) if f == "check_log.yaml" else (project_dir / "config" / f)
        if src.exists():
            shutil.copy(src, dst)
        elif not dst.exists():
            dst.touch()

    dst_worker_models = project_dir / "config" / "agy_worker_models.yaml"
    if WORKER_MODELS_TEMPLATE.exists():
        shutil.copy(WORKER_MODELS_TEMPLATE, dst_worker_models)
        _apply_defaults_to_worker_models(dst_worker_models, ws_defaults)

    preset_label = "快速翻译版 (fast)" if preset == "fast" else "日语精翻版 (refined)"
    progress_file = project_dir / "config" / "progress.yaml"
    if not progress_file.exists():
        progress_content = f"""# 进度追踪
项目名: {project_name}
源语言: {source_lang}
目标语言: {target_lang}
总章数: 0
翻译模式: 单章模式
默认预设: {preset}
工作模式: {work_mode}
启用第四步改写: {str(enable_s4).lower()}
当前状态: 初始化
创建时间: "{datetime.now().strftime('%Y-%m-%d %H:%M')}"

章节列表: []

断点信息:
  最后完成章节: 0
  下一章节: 1
  暂停原因: null
"""
        progress_file.write_text(progress_content, encoding="utf-8")

    delegations_path = project_dir / "logs" / "delegations.yaml"
    if not delegations_path.exists():
        delegations_path.write_text(
            "# 子进程分配记录（One-Shot Ephemeral Workers）\ndelegations: []\n",
            encoding="utf-8",
        )

    print(f"✓ 翻译项目已创建: {project_dir}")
    print(f"  - 默认翻译预设: {preset_label}")
    print(f"  - 默认工作模式: {work_mode}")
    print(f"  - 第四步专属改写(+1): {'已启用 (输出至 final/)' if enable_s4 else '未启用 (输出至 polished/)'}")
    print("  - config/    配置文件与共享术语台账")
    print("  - source/    原稿分章目录（可用 prepare_source.py 从 md/txt/epub 自动生成）")
    print("  - output/    初译输出目录")
    print("  - review/    润色一审报告目录")
    print("  - polished/  标准润色终稿目录")
    if enable_s4:
        print("  - final/     专属文风改写终稿目录")
    print("  - epub/      成品电子书目录")
    print("  - logs/      运行台账日志目录")


def scan_chapters(project_path: str):
    """扫描 source 目录，统计章节列表"""
    project_dir = Path(project_path)
    source_dir = project_dir / "source"
    progress_file = project_dir / "config" / "progress.yaml"

    if not source_dir.exists():
        print(f"✗ source目录不存在: {source_dir}")
        return

    chapter_files = sorted(list(source_dir.glob("*.txt")) + list(source_dir.glob("*.md")))
    if not chapter_files:
        print("✗ source目录中没有章节文件（txt/md）")
        return

    print(f"✓ 发现 {len(chapter_files)} 个章节文件:")
    for f in chapter_files:
        print(f"  - {f.name}")
    print(f"\n请更新 {progress_file} 中的章节列表，或在翻译开始时由主进程自动初始化")


def main():
    if len(sys.argv) < 2:
        print("用法:")
        print("  初始化项目: python init_project.py create <项目路径> <项目名> <源语言> <目标语言>")
        print("  扫描章节:   python init_project.py scan <项目路径>")
        return

    command = sys.argv[1]
    if command == "create":
        if len(sys.argv) < 6:
            print("✗ 参数不足，需要: <项目路径> <项目名> <源语言> <目标语言>")
            return
        create_project(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5])
    elif command == "scan":
        if len(sys.argv) < 3:
            print("✗ 参数不足，需要: <项目路径>")
            return
        scan_chapters(sys.argv[2])
    else:
        print(f"✗ 未知命令: {command}")


if __name__ == "__main__":
    main()
