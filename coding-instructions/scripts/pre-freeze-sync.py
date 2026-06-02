#!/usr/bin/env python3
"""
pre-freeze-sync.py — FREEZE 前同步一键伞形脚本

执行顺序（前四步 Fail-Closed，任意一步非零即停）：
  1. sync-intent-topology.py          — 补全 anchor_mapping
  2. sync-path-card.py --unit <unit>  — 回填 Actual Touched Files
  3. sync-placeholders.py             — 同步 TODO[PH-xxxx] 到 LEDGER
  4. freeze-check.py --unit <unit>    — 机械核查（最终门控）
  5. coverage-check.py --sync         — 回写盘点表状态列（警告，不阻断）

用法：
  python pre-freeze-sync.py --unit P1-U3
  python pre-freeze-sync.py --unit P1-U3 --dry-run   # 前三步只预览，不写回
"""

import argparse
import subprocess
import sys
from pathlib import Path

from _stdio import configure_stdio

SCRIPTS_DIR = Path(__file__).parent


def _run_step(label: str, cmd: list) -> bool:
    """运行单步，返回 True=通过，False=失败。"""
    sep = "=" * 62
    print(f"\n{sep}")
    print(f"  {label}")
    print(f"  > {' '.join(cmd)}")
    print(sep)
    result = subprocess.run(cmd)
    if result.returncode != 0:
        print(f"\n❌  [{label}] 失败 (exit {result.returncode})")
        return False
    print(f"\n✅  [{label}] PASS")
    return True


def _run_step_warn(label: str, cmd: list) -> bool:
    """运行单步（非阻断）：失败只打印警告，不退出。返回 True=通过。"""
    sep = "=" * 62
    print(f"\n{sep}")
    print(f"  {label}")
    print(f"  > {' '.join(cmd)}")
    print(sep)
    result = subprocess.run(cmd)
    if result.returncode != 0:
        print(f"\n⚠️   [{label}] WARNING (exit {result.returncode}) — 不阻断 FREEZE")
        return False
    print(f"\n✅  [{label}] PASS")
    return True


def main() -> None:
    configure_stdio()
    parser = argparse.ArgumentParser(
        description="FREEZE 前四步同步一键伞形脚本（Fail-Closed）",
    )
    parser.add_argument(
        "--unit",
        required=True,
        metavar="Px-Uy",
        help="单元 ID，例如 P1-U3",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="前三个 sync 脚本使用 --dry-run（只预览，不写回）；freeze-check 正常运行",
    )
    args = parser.parse_args()

    python = sys.executable
    dry = ["--dry-run"] if args.dry_run else []

    steps = [
        (
            "1/5  sync-intent-topology",
            [python, str(SCRIPTS_DIR / "sync-intent-topology.py")] + dry,
        ),
        (
            "2/5  sync-path-card",
            [python, str(SCRIPTS_DIR / "sync-path-card.py"), "--unit", args.unit] + dry,
        ),
        (
            "3/5  sync-placeholders",
            [python, str(SCRIPTS_DIR / "sync-placeholders.py")] + dry,
        ),
        (
            "4/5  freeze-check",
            [python, str(SCRIPTS_DIR / "freeze-check.py"), "--unit", args.unit],
        ),
    ]

    warn_steps = [
        (
            "5/5  coverage-check (sync)",
            [python, str(SCRIPTS_DIR / "coverage-check.py"), "--sync"],
        ),
    ]

    failed_step: str | None = None
    for label, cmd in steps:
        if not _run_step(label, cmd):
            failed_step = label
            break

    # 非阻断警告步（即使前四步全部通过，也继续执行）
    warn_passed = 0
    if not failed_step:
        for label, cmd in warn_steps:
            if _run_step_warn(label, cmd):
                warn_passed += 1

    sep = "=" * 62
    print(f"\n{sep}")
    mode_tag = "  [DRY-RUN — 前三步未写回]" if args.dry_run else ""
    if failed_step:
        print(f"  ❌  中止于: {failed_step}")
        print(f"       FREEZE 阻断 — 请修复后重新运行：")
        print(f"       python pre-freeze-sync.py --unit {args.unit}")
        print(sep)
        sys.exit(1)
    else:
        print(f"  ✅  全部通过 (4/4 门控 + {warn_passed}/{len(warn_steps)} 警告步){mode_tag}")
        if not args.dry_run:
            print(f"       单元 {args.unit} 已准备好进入 FREEZE")
        else:
            print(f"       预览通过，运行不带 --dry-run 的版本以实际写回")
    print(sep)


if __name__ == "__main__":
    main()
