#!/usr/bin/env python3
"""
初始化翻译审阅配置

用法: python3 init_review.py <项目路径>
"""

import sys
import yaml
from pathlib import Path
from datetime import datetime


def check_dirs(project_path):
    """检查目录结构"""
    required = ['source', 'output', 'polished', 'config']
    missing = [d for d in required if not (project_path / d).exists()]
    return missing


def init_review(project_path):
    """初始化审阅配置"""
    project_path = Path(project_path).resolve()

    print(f"初始化译文审阅系统")
    print(f"项目: {project_path}")
    print("=" * 60)

    if not project_path.exists():
        print(f"✗ 错误: 项目目录不存在")
        sys.exit(1)

    missing = check_dirs(project_path)
    if missing:
        print(f"✗ 错误: 缺少目录: {', '.join(missing)}")
        sys.exit(1)

    print("✓ 目录结构完整")

    config_dir = project_path / "config"
    config_dir.mkdir(exist_ok=True)

    # 创建 review_config.yaml
    config_path = config_dir / "review_config.yaml"
    if not config_path.exists():
        config = {
            "批次大小": 5,
            "检测范围": {
                "检查内容错误": True,
                "检查术语错误": True
            },
            "忽略范围": {
                "主语补全": True,
                "句式调整": True,
                "修辞转换": True,
                "语气优化": True
            }
        }
        with open(config_path, "w", encoding="utf-8") as f:
            yaml.dump(config, f, allow_unicode=True, sort_keys=False, indent=2)
        print(f"✓ 创建配置: {config_path.name}")
    else:
        print(f"  已存在: {config_path.name}")

    # 创建 review_log.yaml
    log_path = config_dir / "review_log.yaml"
    if not log_path.exists():
        # 扫描段落（支持 *_polished.md 及旧版 *_polished.txt）
        polished_files = sorted(
            list((project_path / "polished").glob("*_polished.md"))
            + list((project_path / "polished").glob("*_polished.txt"))
        )
        segments = [f.stem.replace("_polished", "") for f in polished_files]

        log = {
            "审阅范围": {
                "项目": project_path.name,
                "总段落数": len(segments)
            },
            "统计摘要": {
                "通过": 0,
                "有问题": 0,
                "CRITICAL": 0,
                "MEDIUM": 0,
                "LOW": 0
            },
            "问题清单": [],
            "自动决策": {
                "需要重译": [],
                "已接受": []
            },
            "重译记录": []
        }

        with open(log_path, "w", encoding="utf-8") as f:
            f.write(f"# 译文审阅日志\n")
            f.write(f"# 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            yaml.dump(log, f, allow_unicode=True, sort_keys=False, indent=2)

        print(f"✓ 创建日志: {log_path.name}")
        print(f"  检测到 {len(segments)} 个待审阅段落")
    else:
        print(f"  已存在: {log_path.name}")

    print("\n" + "=" * 60)
    print("初始化完成，可以开始审阅")
    print("触发词: '审阅译文'")
    print("=" * 60)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("用法: python3 init_review.py <项目路径>")
        sys.exit(1)
    init_review(sys.argv[1])
