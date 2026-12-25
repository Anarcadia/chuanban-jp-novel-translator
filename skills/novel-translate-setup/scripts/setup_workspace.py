#!/usr/bin/env python3
"""
日语长篇小说翻译多平台统一仓库 · 跨平台自动化安装部署与定制器
支持版位：
  - antigravity (主干推荐 · 已就绪)
  - pi          (完整独立版 · 已就绪)
  - pi-nsfw / proma / claude-code / dsh (预留空位)

支持子命令：
  - check-env          : 检查 Python 版本与依赖状态
  - list-editions      : 列出全部 6 个版位及其当前状态
  - install            : 按 --edition 部署完整工作区（注入真实路径/模型、持久化默认预设、可选激活 +1 定制改写）
  - set-defaults       : 修改已安装工作区的全局默认翻译模式（refined/fast）或工作模式
  - configure-rewriter : 在已安装工作区中启用/更新或关闭 3+1 的 +1 专属文风改写角色
  - verify             : 自动识别工作区类型（antigravity / pi）并验收完整性与零占位符残留
"""

import argparse
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

TEXT_SUFFIXES = {".md", ".yaml", ".yml", ".py", ".txt", ".tpl", ".json"}
EXAMPLES_DELIMITER = "<!-- EXAMPLES_SPLIT -->"
EDITION_ORDER = ["antigravity", "pi", "pi-nsfw", "proma", "claude-code", "dsh"]


def _find_repo_root() -> Path:
    """定位包含 editions/ 的总仓根目录；若脚本运行在已安装工作区内则返回 None"""
    here = Path(__file__).resolve()
    cand = here.parents[3]
    if (cand / "editions").exists():
        return cand
    return None


def _detect_workspace_edition(ws_root: Path):
    """自动探测已安装工作区是 antigravity (.agents) 还是 pi (.pi)"""
    if (ws_root / ".agents" / "skills" / "fanyi-xiaoshuo").exists():
        return "antigravity", ".agents"
    if (ws_root / ".pi" / "skills" / "fanyi-xiaoshuo").exists():
        return "pi", ".pi"
    return None, None


def _backup_if_exists(path: Path):
    if path.exists():
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        bak = path.with_name(f"{path.name}.bak_{stamp}")
        if path.is_dir():
            shutil.copytree(path, bak)
        else:
            shutil.copy2(path, bak)


def _replace_placeholders(root_dir: Path, mapping: dict):
    for p in root_dir.rglob("*"):
        if not p.is_file() or p.suffix not in TEXT_SUFFIXES:
            continue
        if p.name == "setup_workspace.py":
            continue
        txt = p.read_text(encoding="utf-8")
        orig = txt
        for k, v in mapping.items():
            txt = txt.replace(k, v)
        if txt != orig:
            p.write_text(txt, encoding="utf-8")


def _apply_defaults_antigravity(ws_root: Path, preset: str, work_mode: str,
                                writer_hydrogen: bool, enable_rewriter: bool):
    defaults_path = ws_root / ".agents" / "skills" / "fanyi-xiaoshuo" / "assets" / "workspace_defaults.yaml"
    defaults_path.parent.mkdir(parents=True, exist_ok=True)
    defaults_path.write_text(f"""# 工作区全局默认初始化偏好（由 novel-translate-setup 写入）
# 每次通过 init_project.py 新建小说翻译项目时，都会自动继承以下默认设置。
platform: "antigravity"
default_preset: "{preset}"       # refined（日语精翻版） | fast（快速翻译版）
default_work_mode: "{work_mode}"    # 询问模式 | 全自动模式
writer_use_hydrogen: {str(bool(writer_hydrogen)).lower()}      # true 时初翻默认使用 Gemini Hydrogen (High)
enable_stage4_rewriter: {str(bool(enable_rewriter)).lower()}   # true 时启用 3+1 中的 +1 专属文风改写环节（polished/ -> final/）
""", encoding="utf-8")

    writer_model = "Gemini Hydrogen (High)" if writer_hydrogen else "Gemini Helium (High)"
    reviewer_model = "Gemini Neon (High)" if preset == "fast" else "Gemini Carbon (Medium)"

    for sk in ("fanyi-xiaoshuo", "riyu-xiaoshuo-runse"):
        tpl_yaml = ws_root / ".agents" / "skills" / sk / "assets" / "default_worker_models.yaml"
        if not tpl_yaml.exists():
            continue
        lines = tpl_yaml.read_text(encoding="utf-8")
        for old_p in ('active_preset: "refined"', 'active_preset: "fast"'):
            if old_p in lines:
                lines = lines.replace(old_p, f'active_preset: "{preset}"', 1)
        for task in ("fanyi_xiaoshuo_worker", "term_cleanup", "shenyue_chongyi"):
            lines = re.sub(rf'({task}:\n(?:  .*\n)*?  model: )"[^"]+"', rf'\1"{writer_model}"', lines)
        for task in ("runse_yishen", "shenyue_jiance"):
            lines = re.sub(rf'({task}:\n(?:  .*\n)*?  model: )"[^"]+"', rf'\1"{reviewer_model}"', lines)

        if enable_rewriter:
            s4_block = (
                'stage4_stylistic_rewriter:\n'
                '  stage: "4_custom_stylistic_rewrite"\n'
                '  status: "active_custom_style"\n'
                '  enabled: true\n'
                '  agent_profile: "agy-trans-rewriter"\n'
                '  runner: "invoke_subagent"\n'
                f'  model: "{reviewer_model}"\n'
                '  note: "已通过 novel-translate-setup 根据用户原文与改写终稿样本定制激活（polished/ -> final/）。"\n'
            )
        else:
            s4_block = (
                'stage4_stylistic_rewriter:\n'
                '  stage: "4_hidden_rewrite_reserved"\n'
                '  status: "reserved_decoupled_to_pi"\n'
                '  enabled: false\n'
                '  agent_profile: null\n'
                '  runner: null\n'
                '  model: null\n'
                '  note: "3+1 第四步专属改写预留栏位（默认关闭，不进入流程；可通过 novel-translate-setup 提供对照样本定制激活）。"\n'
            )
        lines = re.sub(r'stage4_stylistic_rewriter:\n(?:  .*\n?)*$', s4_block, lines)
        tpl_yaml.write_text(lines, encoding="utf-8")


def _apply_defaults_pi(ws_root: Path, preset: str, work_mode: str, enable_rewriter: bool):
    defaults_path = ws_root / ".pi" / "skills" / "fanyi-xiaoshuo" / "assets" / "workspace_defaults.yaml"
    defaults_path.parent.mkdir(parents=True, exist_ok=True)
    defaults_path.write_text(f"""# Pi 工作区全局默认初始化偏好（由 novel-translate-setup 写入）
# 每次通过 init_project.py 新建小说翻译项目时，都会自动继承以下默认设置。
platform: "pi"
default_preset: "{preset}"       # refined（日语精翻版） | fast（快速翻译版）
default_work_mode: "{work_mode}"    # 询问模式 | 全自动模式
enable_stage4_rewriter: {str(bool(enable_rewriter)).lower()}   # true 时启用 3+1 中的 +1 专属文风改写环节（polished/ -> final/）
""", encoding="utf-8")

    # 读取当前 presets 中的 reviewer 模型名，以切换一审与 +1 默认模型
    for sk in ("fanyi-xiaoshuo", "riyu-xiaoshuo-runse"):
        tpl_yaml = ws_root / ".pi" / "skills" / sk / "assets" / "default_worker_models.yaml"
        if not tpl_yaml.exists():
            continue
        lines = tpl_yaml.read_text(encoding="utf-8")
        for old_p in ('active_preset: "refined"', 'active_preset: "fast"'):
            if old_p in lines:
                lines = lines.replace(old_p, f'active_preset: "{preset}"', 1)

        m_ref = re.search(r'refined:\n(?:    .*\n)*?    reviewer: "([^"]+)"', lines)
        m_fast = re.search(r'fast:\n(?:    .*\n)*?    reviewer: "([^"]+)"', lines)
        active_rev = (m_fast.group(1) if (preset == "fast" and m_fast) else (m_ref.group(1) if m_ref else "google-vertex/gemini-2.5-pro"))

        for task in ("runse_yishen", "shenyue_jiance"):
            lines = re.sub(rf'({task}:\n(?:  .*\n)*?  pi_model: )"[^"]+"', rf'\1"{active_rev}"', lines)

        if enable_rewriter:
            s4_block = (
                'stage4_stylistic_rewriter:\n'
                '  stage: "4_custom_stylistic_rewrite"\n'
                '  status: "active_custom_style"\n'
                '  enabled: true\n'
                '  agent_profile: "pi-trans-rewriter"\n'
                f'  pi_model: "{active_rev}"\n'
                '  note: "已通过 novel-translate-setup 根据用户原文与改写终稿样本定制激活（polished/ -> final/）。"\n'
            )
        else:
            s4_block = (
                'stage4_stylistic_rewriter:\n'
                '  stage: "4_hidden_rewrite_reserved"\n'
                '  status: "reserved"\n'
                '  enabled: false\n'
                '  agent_profile: null\n'
                '  pi_model: null\n'
                '  note: "3+1 第四步专属文风改写预留栏位（默认关闭）；可通过 novel-translate-setup 提供原文与改写终稿样本定制激活。"\n'
            )
        lines = re.sub(r'stage4_stylistic_rewriter:\n(?:  .*\n?)*$', s4_block, lines)
        tpl_yaml.write_text(lines, encoding="utf-8")


def _materialize_rewriter(ws_root: Path, edition: str, style_file: Path, preset: str):
    if not style_file.exists():
        raise FileNotFoundError(f"找不到文风定义文件: {style_file}")

    raw_style = style_file.read_text(encoding="utf-8").strip()
    if EXAMPLES_DELIMITER in raw_style:
        charter_part, examples_part = [x.strip() for x in raw_style.split(EXAMPLES_DELIMITER, 1)]
    else:
        charter_part = raw_style
        examples_part = "*(参见上方专属写作风格宪章执行)*"

    cfg_dir = ".agents" if edition == "antigravity" else ".pi"
    agent_name = "agy-trans-rewriter.md" if edition == "antigravity" else "pi-trans-rewriter.md"
    tpl_dir = ws_root / cfg_dir / "templates"
    agent_tpl = tpl_dir / f"{agent_name}.tpl"
    skill_tpl = tpl_dir / "custom-style-rewriter.SKILL.md.tpl"
    if not agent_tpl.exists() or not skill_tpl.exists():
        raise FileNotFoundError(f"缺少 +1 改写角色模板目录: {tpl_dir}")

    ws_abs_str = ws_root.resolve().as_posix()
    agent_txt = agent_tpl.read_text(encoding="utf-8").replace("{{" + "WORKSPACE_ROOT" + "}}", ws_abs_str)
    if edition == "antigravity":
        rev_model = "Gemini Neon (High)" if preset == "fast" else "Gemini Carbon (Medium)"
        agent_txt = agent_txt.replace("model: Gemini Carbon (Medium)", f"model: {rev_model}", 1)
    (ws_root / cfg_dir / "agents" / agent_name).write_text(agent_txt, encoding="utf-8")

    skill_txt = (
        skill_tpl.read_text(encoding="utf-8")
        .replace("{{" + "WORKSPACE_ROOT" + "}}", ws_abs_str)
        .replace("{{STYLE_CHARTER_BODY}}", charter_part)
        .replace("{{STYLE_FEW_SHOT_EXAMPLES}}", examples_part)
    )
    dst_skill_dir = ws_root / cfg_dir / "skills" / "custom-style-rewriter"
    dst_skill_dir.mkdir(parents=True, exist_ok=True)
    (dst_skill_dir / "SKILL.md").write_text(skill_txt, encoding="utf-8")


def cmd_check_env(_args):
    py_ok = sys.version_info >= (3, 9)
    print(f"Python 版本: {sys.version.split()[0]} ({'✓ 满足 >=3.9' if py_ok else '✗ 需升级至 Python 3.9+'})")
    for mod, req in [("yaml", "必需 (pip install pyyaml)"),
                     ("requests", "可选 (仅在线下载 Pixiv 封面时需要)"),
                     ("playwright", "可选 (仅提取动态封面时需要)")]:
        try:
            __import__(mod)
            print(f"  - {mod:12s}: ✓ 已安装")
        except ImportError:
            print(f"  - {mod:12s}: ○ 未安装 — {req}")
    repo = _find_repo_root()
    if repo:
        print(f"统一仓库目录: {repo} (✓ editions/ 就绪)")
    sys.exit(0 if py_ok else 1)


def cmd_list_editions(_args):
    repo = _find_repo_root()
    if not repo:
        print("当前运行在已安装工作区内部（非源码总仓）。")
        return
    print("可用平台版位（editions/）：")
    for eid in EDITION_ORDER:
        meta_path = repo / "editions" / eid / "EDITION.yaml"
        if not meta_path.exists():
            continue
        txt = meta_path.read_text(encoding="utf-8")
        status = re.search(r'^status:\s*(\S+)', txt, re.M)
        name = re.search(r'^name:\s*"([^"]+)"', txt, re.M)
        rec = " [⭐ 主干推荐]" if "recommended: true" in txt else ""
        st_str = status.group(1) if status else "unknown"
        icon = "✅" if st_str == "ready" else "🚧"
        print(f"  {icon} {eid:12s} | {st_str:8s} | {name.group(1) if name else eid}{rec}")


def cmd_install(args):
    repo = _find_repo_root()
    if not repo:
        print("❌ 当前脚本不在总仓结构中，无法执行初次 install；修改已安装工作区请用 set-defaults 或 configure-rewriter。", file=sys.stderr)
        sys.exit(1)

    edition = args.edition
    ed_dir = repo / "editions" / edition
    payload_dir = ed_dir / "payload"
    if not ed_dir.exists():
        print(f"❌ 未知版位: {edition}，请运行 list-editions 查看支持列表。", file=sys.stderr)
        sys.exit(1)

    if not payload_dir.exists():
        print(f"🚧 版位 `{edition}` 当前处于预留空位状态（尚未提供安装包）。")
        rd = ed_dir / "README.md"
        if rd.exists():
            print("\n" + rd.read_text(encoding="utf-8").strip())
        print("\n💡 建议优先安装主干推荐版 `--edition antigravity` 或已就绪的 `--edition pi`。")
        sys.exit(2)

    if args.enable_rewriter and not args.style_file:
        print("❌ 启用 --enable-rewriter 时，必须先比对原文与改写终稿生成风格文件并通过 --style-file 传入！", file=sys.stderr)
        sys.exit(1)

    ws_root = Path(args.workspace).expanduser().resolve()
    ws_root.mkdir(parents=True, exist_ok=True)
    ws_abs_str = ws_root.as_posix()
    cfg_dir_name = ".agents" if edition == "antigravity" else ".pi"

    # 备份并写入 AGENTS.md
    if (ws_root / "AGENTS.md").exists():
        _backup_if_exists(ws_root / "AGENTS.md")
    shutil.copy2(payload_dir / "AGENTS.md", ws_root / "AGENTS.md")

    # 复制 .agents 或 .pi 目录下的全部资产
    src_cfg = payload_dir / cfg_dir_name
    dst_cfg = ws_root / cfg_dir_name
    dst_cfg.mkdir(parents=True, exist_ok=True)
    for item in src_cfg.iterdir():
        if item.name.startswith(".DS_Store") or item.name == "__pycache__":
            continue
        target = dst_cfg / item.name
        if item.is_dir():
            target.mkdir(parents=True, exist_ok=True)
            for child in item.iterdir():
                if child.name.startswith(".DS_Store") or child.name == "__pycache__":
                    continue
                ct = target / child.name
                if ct.exists():
                    shutil.rmtree(ct) if ct.is_dir() else ct.unlink()
                if child.is_dir():
                    shutil.copytree(child, ct, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"))
                else:
                    shutil.copy2(child, ct)
        else:
            if target.exists():
                _backup_if_exists(target)
            shutil.copy2(item, target)

    # 将 novel-translate-setup 自身装入目标工作区技能目录
    dst_setup_skill = dst_cfg / "skills" / "novel-translate-setup"
    if dst_setup_skill.exists():
        shutil.rmtree(dst_setup_skill)
    shutil.copytree(
        repo / "skills" / "novel-translate-setup",
        dst_setup_skill,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"),
    )

    # 构造占位符注入表
    ph_map = {"{{" + "WORKSPACE_ROOT" + "}}": ws_abs_str}
    if edition == "pi":
        pi_orch = args.pi_orchestrator_model or args.pi_reviewer_model
        prov, model_id = (pi_orch.split("/", 1) if "/" in pi_orch else ("google-vertex", pi_orch))
        ph_map.update({
            "{{PI_DEFAULT_PROVIDER}}": prov,
            "{{PI_ORCHESTRATOR_MODEL_ID}}": model_id,
            "{{PI_ORCHESTRATOR_MODEL}}": pi_orch,
            "{{PI_WRITER_MODEL}}": args.pi_writer_model,
            "{{PI_WRITER_FALLBACK_MODEL}}": args.pi_writer_fallback or args.pi_writer_model,
            "{{PI_WRITER_EXPLICIT_FALLBACK}}": args.pi_writer_explicit_fallback or args.pi_writer_fallback or args.pi_writer_model,
            "{{PI_REVIEWER_MODEL}}": args.pi_reviewer_model,
            "{{PI_FAST_REVIEWER_MODEL}}": args.pi_fast_reviewer_model or args.pi_writer_model,
            "{{PI_REVIEWER_FALLBACK_MODEL}}": args.pi_reviewer_fallback or args.pi_reviewer_model,
            "{{PI_REVIEWER_EXPLICIT_FALLBACK}}": args.pi_reviewer_explicit_fallback or args.pi_reviewer_fallback or args.pi_reviewer_model,
        })

    _replace_placeholders(dst_cfg, ph_map)
    agents_txt = (ws_root / "AGENTS.md").read_text(encoding="utf-8")
    for k, v in ph_map.items():
        agents_txt = agents_txt.replace(k, v)
    (ws_root / "AGENTS.md").write_text(agents_txt, encoding="utf-8")

    # 实例化可选 +1 改写角色
    if args.enable_rewriter:
        _materialize_rewriter(ws_root, edition, Path(args.style_file).expanduser().resolve(), args.preset)

    # 持久化默认翻译模式与开关
    if edition == "antigravity":
        _apply_defaults_antigravity(ws_root, args.preset, args.work_mode, args.writer_hydrogen, args.enable_rewriter)
    else:
        _apply_defaults_pi(ws_root, args.preset, args.work_mode, args.enable_rewriter)

    preset_cn = "日语精翻版 (refined)" if args.preset == "refined" else "快速翻译版 (fast)"
    print(f"✅ 工作区部署完成 [{edition}]: {ws_root}")
    print(f"   - 默认翻译预设  : {preset_cn}（此后新建小说默认以此模式开翻）")
    print(f"   - 默认交互模式  : {args.work_mode}")
    print(f"   - 3+1 第四步改写: {'已启用并注入用户专属文风' if args.enable_rewriter else '未启用 (预留关闭，标准 3 步闭环)'}")


def cmd_set_defaults(args):
    ws_root = Path(args.workspace).expanduser().resolve()
    edition, cfg_dir = _detect_workspace_edition(ws_root)
    if not edition:
        print(f"❌ 未检测到已初始化的翻译工作区: {ws_root}", file=sys.stderr)
        sys.exit(1)

    defaults_file = ws_root / cfg_dir / "skills" / "fanyi-xiaoshuo" / "assets" / "workspace_defaults.yaml"
    cur = {"preset": "refined", "work_mode": "询问模式", "writer_hydrogen": False, "enable_rewriter": False}
    if defaults_file.exists():
        for line in defaults_file.read_text(encoding="utf-8").splitlines():
            s = line.split("#", 1)[0].strip()
            if ":" not in s:
                continue
            k, v = [x.strip().strip('"').strip("'") for x in s.split(":", 1)]
            if k == "default_preset" and v:
                cur["preset"] = v
            elif k == "default_work_mode" and v:
                cur["work_mode"] = v
            elif k == "writer_use_hydrogen":
                cur["writer_hydrogen"] = (v.lower() == "true")
            elif k == "enable_stage4_rewriter":
                cur["enable_rewriter"] = (v.lower() == "true")

    if args.preset:
        cur["preset"] = args.preset
    if args.work_mode:
        cur["work_mode"] = args.work_mode
    if args.writer_hydrogen is not None:
        cur["writer_hydrogen"] = args.writer_hydrogen

    if edition == "antigravity":
        _apply_defaults_antigravity(ws_root, cur["preset"], cur["work_mode"], cur["writer_hydrogen"], cur["enable_rewriter"])
    else:
        _apply_defaults_pi(ws_root, cur["preset"], cur["work_mode"], cur["enable_rewriter"])
    print(f"✅ 已更新 [{edition}] 全局默认配置: preset={cur['preset']}, work_mode={cur['work_mode']}")


def cmd_configure_rewriter(args):
    ws_root = Path(args.workspace).expanduser().resolve()
    edition, cfg_dir = _detect_workspace_edition(ws_root)
    if not edition:
        print(f"❌ 未检测到已初始化的翻译工作区: {ws_root}", file=sys.stderr)
        sys.exit(1)

    defaults_file = ws_root / cfg_dir / "skills" / "fanyi-xiaoshuo" / "assets" / "workspace_defaults.yaml"
    preset, work_mode, writer_h2 = "refined", "询问模式", False
    if defaults_file.exists():
        for line in defaults_file.read_text(encoding="utf-8").splitlines():
            s = line.split("#", 1)[0].strip()
            if ":" not in s:
                continue
            k, v = [x.strip().strip('"').strip("'") for x in s.split(":", 1)]
            if k == "default_preset" and v:
                preset = v
            elif k == "default_work_mode" and v:
                work_mode = v
            elif k == "writer_use_hydrogen":
                writer_h2 = (v.lower() == "true")

    agent_name = "agy-trans-rewriter.md" if edition == "antigravity" else "pi-trans-rewriter.md"
    if args.enable:
        if not args.style_file:
            print("❌ --enable 必须配合 --style-file 使用！", file=sys.stderr)
            sys.exit(1)
        _materialize_rewriter(ws_root, edition, Path(args.style_file).expanduser().resolve(), preset)
        if edition == "antigravity":
            _apply_defaults_antigravity(ws_root, preset, work_mode, writer_h2, True)
        else:
            _apply_defaults_pi(ws_root, preset, work_mode, True)
        print(f"✅ 已激活 [{edition}] 第四步专属文风改写角色 ({agent_name})")
    elif args.disable:
        rw_agent = ws_root / cfg_dir / "agents" / agent_name
        if rw_agent.exists():
            _backup_if_exists(rw_agent)
            rw_agent.unlink()
        if edition == "antigravity":
            _apply_defaults_antigravity(ws_root, preset, work_mode, writer_h2, False)
        else:
            _apply_defaults_pi(ws_root, preset, work_mode, False)
        print(f"✅ 已关闭 [{edition}] 第四步专属文风改写，恢复标准 3 步流程")


def cmd_verify(args):
    ws_root = Path(args.workspace).expanduser().resolve()
    edition, cfg_dir = _detect_workspace_edition(ws_root)
    if not edition:
        print(f"❌ [VERIFY FAILED] 目标目录未检测到有效的 .agents 或 .pi 翻译工作区: {ws_root}", file=sys.stderr)
        sys.exit(1)

    errors = []
    prefix = "agy" if edition == "antigravity" else "pi"
    required = [
        ws_root / "AGENTS.md",
        ws_root / cfg_dir / "agents" / f"{prefix}-trans-writer.md",
        ws_root / cfg_dir / "agents" / f"{prefix}-trans-reviewer.md",
        ws_root / cfg_dir / "agents" / f"{prefix}-trans-applier.md",
        ws_root / cfg_dir / "skills" / "fanyi-xiaoshuo" / "SKILL.md",
        ws_root / cfg_dir / "skills" / "fanyi-xiaoshuo" / "assets" / "workspace_defaults.yaml",
        ws_root / cfg_dir / "skills" / "fanyi-xiaoshuo" / "scripts" / "prepare_source.py",
        ws_root / cfg_dir / "skills" / "fanyi-xiaoshuo" / "scripts" / "init_project.py",
        ws_root / cfg_dir / "skills" / "term-cleanup" / "SKILL.md",
        ws_root / cfg_dir / "skills" / "riyu-xiaoshuo-runse" / "SKILL.md",
        ws_root / cfg_dir / "skills" / "yi-wen-shen-yue" / "SKILL.md",
        ws_root / cfg_dir / "skills" / "pixiv-epub-creator" / "scripts" / "create_epub.py",
        ws_root / cfg_dir / "skills" / "runse-to-epub" / "scripts" / "build_epub.py",
        ws_root / cfg_dir / "skills" / "novel-translate-setup" / "SKILL.md",
    ]
    if edition == "antigravity":
        required.append(ws_root / ".agents" / "rules" / "antigravity-workflow.md")
    else:
        required.extend([ws_root / ".pi" / "APPEND_SYSTEM.md", ws_root / ".pi" / "settings.json"])

    for rf in required:
        if not rf.exists():
            errors.append(f"缺少核心文件: {rf}")

    # 检查未替换占位符（跳过 templates 与 setup_workspace.py）
    ph_re = re.compile(r"\{\{(WORKSPACE_ROOT|PI_[A-Z_]+)\}\}")
    for p in (ws_root / cfg_dir).rglob("*"):
        if not p.is_file() or p.suffix not in TEXT_SUFFIXES:
            continue
        if "templates" in p.parts or p.name == "setup_workspace.py":
            continue
        m = ph_re.search(p.read_text(encoding="utf-8"))
        if m:
            errors.append(f"发现未注入占位符 {m.group(0)}: {p}")

    defaults_file = ws_root / cfg_dir / "skills" / "fanyi-xiaoshuo" / "assets" / "workspace_defaults.yaml"
    if defaults_file.exists() and "enable_stage4_rewriter: true" in defaults_file.read_text(encoding="utf-8"):
        for s4f in [
            ws_root / cfg_dir / "agents" / f"{prefix}-trans-rewriter.md",
            ws_root / cfg_dir / "skills" / "custom-style-rewriter" / "SKILL.md",
        ]:
            if not s4f.exists():
                errors.append(f"已启用 +1 改写但缺少生成文件: {s4f}")

    if errors:
        print(f"❌ [VERIFY FAILED] [{edition}] 发现以下问题：", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        sys.exit(1)

    print(f"[VERIFY OK] [{edition}] 工作区验收全部通过: {ws_root}")


def main():
    parser = argparse.ArgumentParser(description="日语长篇小说翻译多平台统一安装部署与定制器")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("check-env", help="检查 Python 版本与依赖").set_defaults(func=cmd_check_env)
    sub.add_parser("list-editions", help="列出全部 6 个平台版位及状态").set_defaults(func=cmd_list_editions)

    p_inst = sub.add_parser("install", help="安装并初始化目标小说翻译工作区")
    p_inst.add_argument("--edition", default="antigravity", choices=EDITION_ORDER,
                        help="要安装的平台版位（默认主干推荐: antigravity）")
    p_inst.add_argument("--workspace", required=True, help="目标翻译工作区路径")
    p_inst.add_argument("--preset", choices=["refined", "fast"], default="refined",
                        help="初始默认翻译模式：refined(日语精翻版) | fast(快速翻译版)")
    p_inst.add_argument("--work-mode", choices=["询问模式", "全自动模式"], default="询问模式",
                        help="默认工作交互模式")
    p_inst.add_argument("--writer-hydrogen", action="store_true",
                        help="[仅 Antigravity] 初翻默认改用 Gemini Hydrogen (High)")
    p_inst.add_argument("--pi-orchestrator-model", default=None, help="[仅 Pi] 主控默认模型 (<provider>/<model>)")
    p_inst.add_argument("--pi-writer-model", default="google-vertex/gemini-2.5-flash", help="[仅 Pi] 初翻/二审主选模型")
    p_inst.add_argument("--pi-writer-fallback", default=None, help="[仅 Pi] 初翻/二审自动互备模型")
    p_inst.add_argument("--pi-writer-explicit-fallback", default=None, help="[仅 Pi] 初翻/二审异构兜底模型")
    p_inst.add_argument("--pi-reviewer-model", default="google-vertex/gemini-2.5-pro", help="[仅 Pi] 精翻一审主选模型")
    p_inst.add_argument("--pi-fast-reviewer-model", default="google-vertex/gemini-2.5-flash", help="[仅 Pi] 快速一审主选模型")
    p_inst.add_argument("--pi-reviewer-fallback", default=None, help="[仅 Pi] 一审自动互备模型")
    p_inst.add_argument("--pi-reviewer-explicit-fallback", default=None, help="[仅 Pi] 一审显式兜底模型")
    p_inst.add_argument("--enable-rewriter", action="store_true", help="启用 3+1 的 +1 专属文风改写角色")
    p_inst.add_argument("--style-file", default=None, help="由对照样本提取出的专属文风 Markdown 文件路径")
    p_inst.set_defaults(func=cmd_install)

    p_def = sub.add_parser("set-defaults", help="修改全局默认翻译模式或工作模式")
    p_def.add_argument("--workspace", required=True)
    p_def.add_argument("--preset", choices=["refined", "fast"], default=None)
    p_def.add_argument("--work-mode", choices=["询问模式", "全自动模式"], default=None)
    p_def.add_argument("--writer-hydrogen", type=lambda x: x.lower() == "true", default=None)
    p_def.set_defaults(func=cmd_set_defaults)

    p_rw = sub.add_parser("configure-rewriter", help="启用/更新或关闭 +1 专属文风改写角色")
    p_rw.add_argument("--workspace", required=True)
    grp = p_rw.add_mutually_exclusive_group(required=True)
    grp.add_argument("--enable", action="store_true")
    grp.add_argument("--disable", action="store_true")
    p_rw.add_argument("--style-file", default=None)
    p_rw.set_defaults(func=cmd_configure_rewriter)

    p_ver = sub.add_parser("verify", help="验收目标工作区部署完整性")
    p_ver.add_argument("--workspace", required=True)
    p_ver.set_defaults(func=cmd_verify)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
