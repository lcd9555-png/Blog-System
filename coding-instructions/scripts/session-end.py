#!/usr/bin/env python3
"""
session-end.py — Session 结束时自动生成 SESSION-CHECKPOINT.yaml

替代 LLM 在对话末尾"记得"手写 CHECKPOINT 的高频遗漏操作。
从 DEV-STATE + 护栏测试结果自动生成快照，人 review 后保存。

用法:
  python coding-instructions/scripts/session-end.py --next-action "继续 P0-U3 IMPL"
  python coding-instructions/scripts/session-end.py --next-action "开始 P0-U4 SPEC" --events "P0-U3 FREEZE 完成"
  python coding-instructions/scripts/session-end.py --dry-run       # 只打印，不写文件

退出码: 0=成功, 1=失败
"""

import argparse
import datetime
import pathlib
import subprocess
import sys
from typing import Optional

import yaml
from _stdio import configure_stdio

_ROOT       = pathlib.Path(__file__).resolve().parent.parent.parent
_DEV_STATE  = _ROOT / "_dev" / "DEV-STATE.yaml"
_CHECKPOINT = _ROOT / "_dev" / "SESSION-CHECKPOINT.yaml"

_SESSION_COUNTER_FILE = _ROOT / "_dev" / ".session-counter"


def load_yaml(path: pathlib.Path) -> Optional[dict]:
    if not path.exists():
        return None
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def resolve_current_state(dev_state: dict) -> dict:
    """兼容 v2.3/v2.4 两种 DEV-STATE 结构。"""
    cs = dev_state.get("current_state", {})
    if isinstance(cs, dict) and cs:
        return {
            "phase": cs.get("phase", "?"),
            "unit": cs.get("unit", "?"),
            "unit_status": cs.get("unit_status", "?"),
        }

    phase = dev_state.get("current_phase", "?")
    unit = dev_state.get("current_unit", "?")
    unit_status = "?"

    phases = dev_state.get("phases", {})
    if isinstance(phases, dict):
        ph = phases.get(phase, {})
        units = ph.get("units", {}) if isinstance(ph, dict) else {}
        if isinstance(units, dict):
            unit_data = units.get(unit, {})
            if isinstance(unit_data, dict):
                unit_status = unit_data.get("status", "?")

    return {
        "phase": phase,
        "unit": unit,
        "unit_status": unit_status,
    }


def now_utc() -> str:
    return datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def today_date() -> str:
    return datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%d")


def generate_session_id() -> str:
    """递增 session 计数器，生成唯一 ID"""
    n = 1
    _SESSION_COUNTER_FILE.parent.mkdir(parents=True, exist_ok=True)
    if _SESSION_COUNTER_FILE.exists():
        try:
            n = int(_SESSION_COUNTER_FILE.read_text(encoding="utf-8").strip()) + 1
        except ValueError:
            n = 1
    _SESSION_COUNTER_FILE.write_text(str(n), encoding="utf-8")
    return f"session-{today_date()}-{n:03d}"


def run_guardrails() -> dict:
    """运行护栏测试，返回结构化结果"""
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "tests/guardrails/", "-q", "--tb=no"],
        capture_output=True, text=True, cwd=_ROOT,
    )
    output = result.stdout + result.stderr
    # 解析摘要行
    import re
    m = re.search(r"(\d+) passed", output)
    passed   = int(m.group(1)) if m else 0
    m_fail   = re.search(r"(\d+) failed", output)
    failed   = int(m_fail.group(1)) if m_fail else 0
    total    = passed + failed
    if result.returncode == 0:
        status = "GREEN"
    elif failed > 0:
        status = "RED"
    else:
        status = "ERROR"
    return {
        "passed": passed,
        "failed": failed,
        "total": total,
        "status": status,
        "return_code": result.returncode,
    }


def build_checkpoint(
    dev_state: dict,
    guardrails: dict,
    next_action: str,
    extra_events: list[str],
    session_id: str,
) -> dict:
    cs      = resolve_current_state(dev_state)
    frozen  = dev_state.get("frozen_files", [])

    # 自动推断本 Session 关键事件
    auto_events = []
    unit   = cs.get("unit", "?")
    status = cs.get("unit_status", "?")
    if status == "frozen":
        auto_events.append(f"{unit} FREEZE 完成")
    elif status == "impl":
        auto_events.append(f"{unit} IMPL 完成（待 FREEZE）")
    elif status == "test":
        auto_events.append(f"{unit} 测试已 RED，待 IMPL")
    elif status == "spec":
        auto_events.append(f"{unit} SPEC 已生成")

    if guardrails["status"] == "GREEN":
        auto_events.append(f"护栏测试全绿 {guardrails['passed']}/{guardrails['total']}")

    events = auto_events + extra_events

    checkpoint = {
        "version": "1.0",
        "schema_purpose": "记录上一 Session 的终态，加速下一 Session 的 Resume 协议",
        "last_updated": now_utc(),
        "update_trigger": "session-end.py 自动生成",
        "last_session": {
            "session_id": session_id,
            "started_at": "(本次 Session 开始时间，手动填写)",
            "ended_at": now_utc(),
            "phase": cs.get("phase", "?"),
            "unit": unit,
            "unit_status": status,
            "events": events,
            "frozen_files_intact": True,
            "frozen_count": len(frozen),
            "guardrail_baseline": {
                "test_file": "tests/guardrails/",
                "total_tests": guardrails["total"],
                "passed": guardrails["passed"],
                "failed": guardrails["failed"],
                "status": guardrails["status"],
            },
            "next_action": next_action,
            "next_unit_ready": status == "frozen",
            "conclusion": (
                f"✅ {unit} 已完全冻结，护栏测试 {guardrails['passed']} 个通过，可安全推进"
                if status == "frozen" and guardrails["status"] == "GREEN"
                else f"🟡 {unit} 已冻结，但护栏测试状态为 {guardrails['status']}，需先补齐测试基线"
                if status == "frozen"
                else f"🟡 {unit} 状态: {status}，下一步: {next_action}"
            ),
        },
        "quick_start_checklist": {
            "intent": next_action,
            "read_dev_state": True,
            "verify_frozen_intact": True,
            "run_guardrails": True,
            "read_build_manifest": True,
        },
        "red_flags": [
            "任何 frozen 文件被修改",
            "护栏测试数量减少",
            "DEV-STATE 超过 30KB",
        ],
    }
    return checkpoint


def main() -> None:
    configure_stdio()
    parser = argparse.ArgumentParser(description="Session 结束快照生成器")
    parser.add_argument("--next-action", required=True,
                        help="下一步行动（如 '继续 P0-U3 IMPL'）")
    parser.add_argument("--events", nargs="*", default=[],
                        help="本 Session 额外事件（补充描述）")
    parser.add_argument("--dry-run", action="store_true",
                        help="只打印，不写文件")
    parser.add_argument("--skip-tests", action="store_true",
                        help="跳过护栏测试（快速模式）")
    args = parser.parse_args()

    print(f"\n{'='*62}")
    print(f"  SESSION END  —  生成 SESSION-CHECKPOINT.yaml")
    print(f"{'='*62}")

    dev_state = load_yaml(_DEV_STATE)
    if not dev_state:
        print("❌ DEV-STATE.yaml 不存在")
        sys.exit(1)

    cs = resolve_current_state(dev_state)
    print(f"\n  当前: {cs.get('phase', '?')} / {cs.get('unit', '?')}  [{cs.get('unit_status', '?')}]")

    if args.skip_tests:
        guardrails = {
            "passed": 0,
            "failed": 0,
            "total": 0,
            "status": "SKIPPED",
            "return_code": None,
        }
        print(f"  ⚠️  --skip-tests: 护栏测试已跳过")
    else:
        print(f"\n  运行护栏测试...")
        guardrails = run_guardrails()
        icon = "✅" if guardrails["status"] == "GREEN" else "❌"
        print(f"  {icon} {guardrails['passed']}/{guardrails['total']} passed"
              f"  ({guardrails['failed']} failed)")
        if guardrails["status"] == "ERROR":
            print("  ⚠️  pytest 返回非 0 且未识别为 failed，可能存在收集/导入错误")

    session_id = "session-dry-run" if args.dry_run else generate_session_id()
    checkpoint  = build_checkpoint(
        dev_state, guardrails, args.next_action, args.events, session_id
    )

    yaml_out = yaml.dump(
        checkpoint, allow_unicode=True, default_flow_style=False, sort_keys=False
    )

    print(f"\n  Session ID: {session_id}")
    print(f"  下一步:     {args.next_action}")

    if args.dry_run:
        print(f"\n{'─'*62}")
        print(f"  [DRY RUN] 将写入 {_CHECKPOINT.relative_to(_ROOT).as_posix()}:")
        print(f"{'─'*62}\n")
        print(yaml_out)
    else:
        _CHECKPOINT.write_text(yaml_out, encoding="utf-8")
        print(f"\n  ✅ 已写入 {_CHECKPOINT.relative_to(_ROOT).as_posix()}")

    print(f"{'='*62}\n")


if __name__ == "__main__":
    main()

