#!/usr/bin/env python3
"""
state-update.py — 原子单元状态推进器

替代 LLM 手动编辑 DEV-STATE.yaml 的机械操作：
  每次只做一件事：推进某个 Unit 到新状态，可选附加冻结文件。

状态机: not-started → spec → path → test → impl → wired → complete(frozen)

用法:
    python coding-instructions/scripts/state-update.py --unit P0-U3 --status spec
    python coding-instructions/scripts/state-update.py --unit P0-U3 --status frozen \
            --frozen-files models/x.py tests/guardrails/test_p0_u3.py
    python coding-instructions/scripts/state-update.py                 # 只显示当前状态
    python coding-instructions/scripts/state-update.py --unit P0-U3 --name "事件接收层"   # 仅更新名称

退出码: 0=成功, 1=失败
"""

import argparse
import datetime
import pathlib
import subprocess
import sys
from typing import Any, Optional

import yaml
from _stdio import configure_stdio

_ROOT       = pathlib.Path(__file__).resolve().parent.parent.parent
_DEV_STATE  = _ROOT / "_dev" / "DEV-STATE.yaml"
_OP_LOG     = _ROOT / "_dev" / "OP-LOG.yaml"
_FREEZE_CHECK = pathlib.Path(__file__).parent / "freeze-check.py"

_VALID_STATUSES = [
    "not-started", "ui-spec", "spec", "path", "test", "impl", "wired", "frozen",
    # 兼容旧字段
    "spec_written", "spec_reviewed", "dev_in_progress",
    "dev_complete", "testing_in_progress", "testing_complete",
    "complete",
]

_STATE_ORDER = [
    "not-started", "ui-spec", "spec", "path", "test", "impl", "wired", "frozen"
]


def now_utc() -> str:
    return datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_state() -> dict:
    if not _DEV_STATE.exists():
        print("❌ DEV-STATE.yaml 不存在")
        sys.exit(1)
    return yaml.safe_load(_DEV_STATE.read_text(encoding="utf-8")) or {}


def save_state(data: dict) -> None:
    _DEV_STATE.write_text(
        yaml.dump(data, allow_unicode=True, default_flow_style=False, sort_keys=False),
        encoding="utf-8",
    )


def append_op_log(unit: str, from_status: str, to_status: str, by: str) -> None:
    now = now_utc()
    if _OP_LOG.exists():
        data = yaml.safe_load(_OP_LOG.read_text(encoding="utf-8")) or {}
    else:
        data = {"version": "1.0", "entries": []}

    entries = data.setdefault("entries", [])
    entries.append(
        {
            "timestamp": now,
            "unit": unit,
            "from": from_status,
            "to": to_status,
            "by": by,
            "source": "script:state-update.py",
        }
    )
    _OP_LOG.write_text(
        yaml.dump(data, allow_unicode=True, default_flow_style=False, sort_keys=False),
        encoding="utf-8",
    )


def unit_phase(unit: str, fallback_phase: str) -> str:
    if "-" in unit and unit.startswith("P"):
        return unit.split("-", 1)[0]
    return fallback_phase


def path_card_exists(phase: str, unit: str) -> bool:
    exact = _ROOT / "_dev" / "phases" / phase / f"PATH-CARD-{unit}.md"
    if exact.exists():
        return True
    return bool(list(_ROOT.glob(f"_dev/**/PATH-CARD*{unit}*.md")))


def spec_exists(phase: str, unit: str) -> bool:
    patterns = [
        f"_dev/phases/{phase}/specs/{unit}-*.spec.md",
        f"_dev/phases/{phase}/specs/{unit}.spec.md",
    ]
    for p in patterns:
        if list(_ROOT.glob(p)):
            return True
    return False


def has_test_skeleton(unit: str) -> bool:
    unit_token = unit.lower().replace("-", "_")
    patterns = [
        f"tests/**/test*{unit_token}*.py",
        f"tests/**/test*{unit_token.split('_')[-1]}*.py",
    ]
    for p in patterns:
        if list(_ROOT.glob(p)):
            return True
    return False


def has_guardrail_test(unit: str) -> bool:
    """检查该单元是否存在 tests/guardrails 下的测试骨架。"""
    unit_token = unit.lower().replace("-", "_")
    patterns = [
        f"tests/guardrails/**/test*{unit_token}*.py",
        f"tests/guardrails/**/test*{unit_token.split('_')[-1]}*.py",
    ]
    for p in patterns:
        if list(_ROOT.glob(p)):
            return True
    return False


def has_activation_test(unit: str) -> bool:
    """检查该单元是否存在 tests/activate 下的激活测试。"""
    unit_token = unit.lower().replace("-", "_")
    patterns = [
        f"tests/activate/**/test*{unit_token}*.py",
        f"tests/activate/**/test*{unit_token.split('_')[-1]}*.py",
    ]
    for p in patterns:
        if list(_ROOT.glob(p)):
            return True
    return False


def get_current_info(state: dict) -> tuple[str, str, str]:
    cs = state.get("current_state", {})
    phase  = cs.get("phase", "?")
    unit   = cs.get("unit", "?")
    status = cs.get("unit_status", "?")
    return phase, unit, status


def show_current(state: dict) -> None:
    phase, unit, status = get_current_info(state)
    frozen = state.get("frozen_files", [])
    print(f"\n  当前状态")
    print(f"  {'─'*40}")
    print(f"  阶段 / 单元:  {phase} / {unit}")
    print(f"  单元状态:     {status}")
    print(f"  最后更新:     {state.get('current_state', {}).get('last_updated', '?')}")
    print(f"  冻结文件数:   {len(frozen)}")
    if frozen:
        for f in frozen[-3:]:
            print(f"    • {f}")
        if len(frozen) > 3:
            print(f"    … 共 {len(frozen)} 个")
    print()


def main() -> None:
    configure_stdio()
    parser = argparse.ArgumentParser(description="原子单元状态推进器")
    parser.add_argument("--unit",   help="目标单元（如 P0-U3），不填则使用 current_unit")
    parser.add_argument("--status", help=f"目标状态，合法值: {', '.join(_STATE_ORDER)}")
    parser.add_argument("--name",   help="更新单元名称（可选）")
    parser.add_argument("--frozen-files", nargs="+", metavar="FILE",
                        help="FREEZE 时追加的冻结文件路径列表")
    parser.add_argument("--by",     default="script:state-update.py", help="更新者标注")
    parser.add_argument("--force", action="store_true", help="强制推进（绕过相邻状态与前置检查）")
    args = parser.parse_args()

    state = load_state()

    # 只查看状态
    if not args.status and not args.name and not args.frozen_files:
        show_current(state)
        return

    cs     = state.setdefault("current_state", {})
    phase  = cs.get("phase", "P0")
    cur_unit = cs.get("unit", "")

    # 确定目标单元
    target_unit = args.unit or cur_unit
    if not target_unit:
        print("❌ 无法确定目标单元：请用 --unit 指定，或确保 DEV-STATE 有 current_unit")
        sys.exit(1)

    # 确保 unit 包含 phase 前缀
    if not target_unit.startswith("P"):
        target_unit = f"{phase}-{target_unit}"

    old_status = cs.get("unit_status", "not-started")
    target_phase = unit_phase(target_unit, phase)

    # 验证新状态
    if args.status and args.status not in _VALID_STATUSES:
        print(f"❌ 非法状态: '{args.status}'")
        print(f"   合法值: {', '.join(_STATE_ORDER)}")
        sys.exit(1)

    # 状态推进
    if args.status:
        # 检查退步/跳跃（默认阻断）
        if not args.force and args.status in _STATE_ORDER and old_status in _STATE_ORDER:
            old_idx = _STATE_ORDER.index(old_status)
            new_idx = _STATE_ORDER.index(args.status)
            allowed_from_not_started = old_status == "not-started" and args.status in {"ui-spec", "spec"}
            if new_idx != old_idx + 1 and new_idx != old_idx and not allowed_from_not_started:
                print(f"❌ 非法状态跃迁: {old_status} -> {args.status}（仅允许相邻推进）")
                print("   如确需绕过，显式添加 --force")
                sys.exit(1)

        # 前置工件校验（默认阻断）
        if not args.force:
            if args.status == "path" and not spec_exists(target_phase, target_unit):
                print(f"❌ 进入 path 前缺少 SPEC 文件: {target_unit}")
                sys.exit(1)
            if args.status == "test" and not path_card_exists(target_phase, target_unit):
                print(f"❌ 进入 test 前缺少 PATH-CARD: {target_unit}")
                sys.exit(1)
            if args.status == "impl" and not has_guardrail_test(target_unit):
                print(f"❌ 进入 impl 前缺少 Guardrail 测试（tests/guardrails）: {target_unit}")
                sys.exit(1)
            if args.status == "wired" and not has_activation_test(target_unit):
                print(f"❌ 进入 wired 前缺少 Activation 测试（tests/activate）: {target_unit}")
                sys.exit(1)
            if args.status in ("frozen", "complete"):
                if not has_guardrail_test(target_unit):
                    print(f"❌ 进入 frozen 前缺少 Guardrail 测试（tests/guardrails）: {target_unit}")
                    sys.exit(1)
                if not has_activation_test(target_unit):
                    print(f"❌ 进入 frozen 前缺少 Activation 测试（tests/activate）: {target_unit}")
                    sys.exit(1)
                if not _FREEZE_CHECK.exists():
                    print("❌ freeze-check.py 不存在，无法进入 frozen")
                    sys.exit(1)
                ret = subprocess.run(
                    [sys.executable, str(_FREEZE_CHECK), "--unit", target_unit],
                    cwd=_ROOT,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                )
                if ret.returncode != 0:
                    print("❌ freeze-check 未通过，禁止进入 frozen")
                    print(ret.stdout.strip().splitlines()[-1] if ret.stdout.strip() else "")
                    sys.exit(1)

        cs["unit"]        = target_unit
        cs["phase"]       = target_phase
        cs["unit_status"] = args.status
        cs["last_updated"] = now_utc()
        cs["updated_by"]   = args.by

        # frozen 特殊处理：更新 phase 单元状态
        if args.status in ("frozen", "complete"):
            phases_data = state.setdefault("phases", {})
            p_data = phases_data.setdefault(target_phase, {"status": "in-progress", "units": {}})
            units_data = p_data.setdefault("units", {})
            u_data = units_data.setdefault(target_unit, {})
            u_data["status"] = "complete"
            u_data["frozen"] = True
        else:
            phases_data = state.setdefault("phases", {})
            p_data = phases_data.setdefault(target_phase, {"status": "in-progress", "units": {}})
            units_data = p_data.setdefault("units", {})
            u_data = units_data.setdefault(target_unit, {})
            u_data["status"] = args.status

    # 名称更新
    if args.name:
        phases_data = state.setdefault("phases", {})
        p_data = phases_data.setdefault(target_phase, {"status": "in-progress", "units": {}})
        units_data = p_data.setdefault("units", {})
        u_data = units_data.setdefault(target_unit, {})
        u_data["name"] = args.name

    # 冻结文件追加
    added_files = []
    if args.frozen_files:
        frozen_list: list = state.setdefault("frozen_files", [])
        for f in args.frozen_files:
            if f not in frozen_list:
                frozen_list.append(f)
                added_files.append(f)

    save_state(state)

    if args.status:
        append_op_log(target_unit, old_status, args.status, args.by)

    # 输出结果
    print(f"\n  ✅ 状态更新完成")
    print(f"  {'─'*40}")
    print(f"  单元:         {target_unit}")
    if args.status:
        print(f"  状态:         {old_status}  →  {args.status}")
    if args.name:
        print(f"  名称:         {args.name}")
    if added_files:
        print(f"  新增冻结文件: {len(added_files)} 个")
        for f in added_files:
            print(f"    + {f}")
    if args.status:
        print(f"  日志:         {_OP_LOG.relative_to(_ROOT).as_posix()}")
    print()

    # ── 自动输出下一步提示词 ─────────────────────────────────────────────────
    if args.status:
        _prompt_gen = pathlib.Path(__file__).parent / "prompt-gen.py"
        if _prompt_gen.exists():
            print(f"  {'─'*40}")
            print(f"  ▶ 下一步提示词（来自 prompt-gen --current）")
            print(f"  {'─'*40}")
            ret = subprocess.run(
                [sys.executable, str(_prompt_gen), "--current"],
                cwd=_ROOT,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            if ret.returncode != 0:
                print("  ⚠️  prompt-gen 输出异常（不影响状态推进）")


if __name__ == "__main__":
    main()

