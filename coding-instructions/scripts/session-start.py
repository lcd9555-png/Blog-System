#!/usr/bin/env python3
"""
session-start.py — Session 启动状态摘要生成器

替代 Resume 协议中的机械核查步骤：
  Step 0.5  读取 SESSION-CHECKPOINT.yaml，验证断点状态
  Step 1    读取 DEV-STATE.yaml，输出当前进度
  Step 3    验证 BUILD-MANIFEST.md 存在
  Step 5    运行 pytest tests/guardrails/ 并汇报结论

LLM 完成所有步骤后只需：
  1. 阅读本脚本输出（约 30 行）
  2. 声明本次 Session 目标
  3. 等待人工确认

用法:
  python coding-instructions/scripts/session-start.py
    python coding-instructions/scripts/session-start.py --strict        # 默认：严格模式
    python coding-instructions/scripts/session-start.py --no-strict     # 兼容检查
  python coding-instructions/scripts/session-start.py --skip-tests    # 跳过护栏测试（快速检查）

退出码:
  0 = 就绪，可以开始工作
  1 = 存在阻塞项，需要人工介入
"""

import argparse
import pathlib
import subprocess
import sys
from typing import Optional

import yaml
from _stdio import configure_stdio

_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
_DEV_STATE      = _ROOT / "_dev" / "DEV-STATE.yaml"
_CHECKPOINT     = _ROOT / "_dev" / "SESSION-CHECKPOINT.yaml"
_BUILD_MANIFEST = _ROOT / "_dev" / "BUILD-MANIFEST.md"
_SCHEMA         = _ROOT / "_dev" / "DEV-STATE-SCHEMA.yaml"
_PROTOCOL_GUARD = pathlib.Path(__file__).parent / "protocol-guard.py"

_VALID_STATUSES = {
    "not-started", "ui-spec", "spec", "path", "test", "impl", "wired", "frozen"
}


def load_yaml(path: pathlib.Path) -> Optional[dict]:
    if not path.exists():
        return None
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def run_guardrails() -> tuple[int, str]:
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "tests/guardrails/", "-q", "--tb=line"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=_ROOT,
    )
    return result.returncode, (result.stdout or "") + (result.stderr or "")


def run_protocol_guard(strict: bool) -> tuple[int, str]:
    cmd = [sys.executable, str(_PROTOCOL_GUARD)]
    if strict:
        cmd.append("--strict")
    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=_ROOT,
    )
    return result.returncode, (result.stdout or "") + (result.stderr or "")


def format_size(n: int) -> str:
    if n < 1024:
        return f"{n} B"
    return f"{n / 1024:.1f} KB"


def main() -> None:
    configure_stdio()
    parser = argparse.ArgumentParser(description="Session 启动状态摘要")
    parser.add_argument("--skip-tests", action="store_true", help="跳过护栏测试（仅状态检查）")
    parser.add_argument("--strict", dest="strict", action="store_true", default=True,
                        help="严格模式（默认开启）")
    parser.add_argument("--no-strict", dest="strict", action="store_false",
                        help="关闭严格模式（仅兼容检查）")
    args = parser.parse_args()

    print(f"\n{'='*62}")
    print(f"  SESSION START  —  状态摘要")
    print(f"{'='*62}")

    stop = False  # 遇到硬阻塞时标记

    # ────────────────────────────────────────────────────────────
    # Step 0：协议守卫
    # ────────────────────────────────────────────────────────────
    print(f"\n[ Step 0 ]  协议守卫（protocol-guard）")
    if not _PROTOCOL_GUARD.exists():
        print("  ❌ protocol-guard.py 不存在")
        stop = True
    else:
        ret, output = run_protocol_guard(args.strict)
        for line in output.splitlines()[-8:]:
            print(f"  {line}")
        if ret != 0:
            print("  ❌ 协议守卫未通过，阻断 Session")
            stop = True

    # ────────────────────────────────────────────────────────────
    # Step 0.5：SESSION-CHECKPOINT 断点核查
    # ────────────────────────────────────────────────────────────
    checkpoint = load_yaml(_CHECKPOINT)
    print(f"\n[ Step 0.5 ]  上一 Session 断点")

    if checkpoint is None:
        print("  ⚠️  SESSION-CHECKPOINT.yaml 不存在（首次启动，跳过断点检查）")
    else:
        ls = checkpoint.get("last_session", {})
        if not ls:
            print("  ⚠️  SESSION-CHECKPOINT.yaml 缺少 last_session（旧结构），跳过硬校验")
            ls = {}
        baseline = ls.get("guardrail_baseline", {})
        baseline_ok = baseline.get("status", "") == "GREEN"
        frozen_ok   = ls.get("frozen_files_intact", True)

        print(f"  会话 ID:     {ls.get('session_id', 'N/A')}")
        print(f"  结束于:      {ls.get('ended_at', 'N/A')}")
        print(f"  工作单元:    {ls.get('unit', 'N/A')} → {ls.get('unit_status', 'N/A')}")
        print(f"  冻结完整:    {'✅ YES' if frozen_ok else '❌ NO'}")
        baseline_label = f"{'✅' if baseline_ok else '❌'} {baseline.get('status', 'UNKNOWN')}  " \
                         f"({baseline.get('passed', '?')}/{baseline.get('total_tests', '?')} passed)"
        print(f"  护栏基线:    {baseline_label}")
        print(f"  下一步建议:  {ls.get('next_action', 'N/A')}")

        if ls and not frozen_ok:
            print("  ❌ 硬阻塞：冻结文件完整性未通过，停止 Session，等待人工看护")
            stop = True

    # ────────────────────────────────────────────────────────────
    # Step 1：DEV-STATE 当前状态
    # ────────────────────────────────────────────────────────────
    print(f"\n[ Step 1 ]  当前状态（DEV-STATE.yaml）")

    dev_state = load_yaml(_DEV_STATE)
    if dev_state is None:
        print("  ❌ DEV-STATE.yaml 不存在")
        sys.exit(1)

    state_size = _DEV_STATE.stat().st_size
    size_str   = format_size(state_size)
    if state_size >= 30_000:
        size_warn = "  ❌ 超过 30KB 上限（违反冷热分离！运行 gate.py 迁移冷数据）"
        stop = True
    elif state_size >= 25_000:
        size_warn = f"  ⚠️  接近 30KB 上限，建议尽快迁移冷数据"
    else:
        size_warn = ""

    cs  = dev_state.get("current_state", {})
    required_cs = ["phase", "unit", "unit_status", "last_updated", "updated_by"]
    missing_cs = [k for k in required_cs if not cs.get(k)]
    if missing_cs:
        print(f"  ❌ current_state 缺少字段: {missing_cs}")
        stop = True
    elif cs.get("unit_status") not in _VALID_STATUSES:
        print(f"  ❌ 非法 unit_status: {cs.get('unit_status')}")
        stop = True
    lfs = dev_state.get("last_frozen_summary", {})
    fc  = dev_state.get("feature_coverage", {})

    print(f"  阶段 / 单元: {cs.get('phase', '?')} / {cs.get('unit', '?')}")
    print(f"  单元状态:    {cs.get('unit_status', '?')}")
    print(f"  最后更新:    {cs.get('last_updated', '?')}")
    print(f"  文件大小:    {size_str}{size_warn}")

    # 检查禁止字段（冷热分离违规）
    schema = load_yaml(_SCHEMA)
    if schema:
        prohibited = schema.get("prohibited_keys", [])
        violations = [k for k in prohibited if k in dev_state]
        if violations:
            print(f"  ⚠️  DEV-STATE 含禁止字段（冷数据未迁移）: {violations}")
            print(f"      运行 `python coding-instructions/scripts/gate.py --from {cs.get('phase', 'P?')} --to P? --dry-run` 查看迁移计划")

    if isinstance(lfs, dict) and lfs:
        print(f"\n  最后冻结摘要:")
        print(f"    日期:      {lfs.get('date', 'N/A')}")
        print(f"    已冻结:    {lfs.get('units_frozen', 0)} 个单元")
        print(f"    覆盖率:    {lfs.get('coverage', 'N/A')}")
        print(f"    护栏测试:  {lfs.get('guardrail_tests', 0)} 个")
        print(f"    下一步:    {lfs.get('next_action', 'N/A')}")
    elif lfs:
        print(f"\n  最后冻结摘要: {lfs}")

    # 功能覆盖（仅当有结构化 all_features_assigned 字段时）
    if isinstance(fc, dict) and "all_features_assigned" in fc:
        all_ok    = fc.get("all_features_assigned", False)
        unassigned = fc.get("unassigned_count", 0)
        icon = "✅" if all_ok else f"❌ ({unassigned} 项未分配)"
        print(f"\n  功能覆盖:    {icon}")

    # ────────────────────────────────────────────────────────────
    # Step 3：BUILD-MANIFEST 接口基线
    # ────────────────────────────────────────────────────────────
    print(f"\n[ Step 3 ]  接口基线（BUILD-MANIFEST.md）")
    if _BUILD_MANIFEST.exists():
        bm_size = _BUILD_MANIFEST.stat().st_size
        print(f"  ✅ 存在  ({format_size(bm_size)})")
        print(f"  ⚠️  重要：阅读 BUILD-MANIFEST.md，本 Session 不得重新定义已有接口")
    else:
        print(f"  ⚠️  不存在（首次初始化时正常；若非首次请检查）")

    # ────────────────────────────────────────────────────────────
    # Step 5：护栏测试
    # ────────────────────────────────────────────────────────────
    print(f"\n[ Step 5 ]  护栏测试")
    if args.skip_tests:
        print("  ⚠️  --skip-tests 已指定，跳过（请在开始实际工作前补充运行）")
    else:
        print("  运行 pytest tests/guardrails/ ...")
        ret, output = run_guardrails()

        # 只输出有价值的行
        lines = output.splitlines()
        summary_lines = [
            l for l in lines
            if any(k in l for k in ["passed", "failed", "error", "warning", "PASSED", "FAILED", "ERROR"])
        ]
        for line in summary_lines[-4:]:
            print(f"  {line.strip()}")

        tdd_red_statuses = {"test"}  # 这些状态下护栏 RED 是预期行为
        if ret != 0:
            current_unit_status = cs.get("unit_status", "")
            if current_unit_status in tdd_red_statuses:
                print(f"  🔴 护栏测试 RED（符合 TDD 预期 — unit_status=test）")
                print(f"     下一步：实现代码使测试变绿（C3 SAFE-IMPL）")
            else:
                print(f"  ❌ 护栏测试失败 — 停止 Session，等待人工指令")
                print(f"     详情: pytest tests/guardrails/ -v")
                stop = True
        else:
            passed_count = sum(1 for l in lines if "passed" in l)
            print(f"  ✅ 全部通过")

    # ────────────────────────────────────────────────────────────
    # 最终摘要
    # ────────────────────────────────────────────────────────────
    print(f"\n{'='*62}")
    if stop:
        print("  结论: ❌ Session 存在阻塞项，等待人工介入后方可继续")
        print(f"{'='*62}\n")
        sys.exit(1)
    else:
        next_hint = ""
        if checkpoint:
            next_hint = checkpoint.get("last_session", {}).get("next_action", "")
        if not next_hint and isinstance(lfs, dict) and lfs:
            next_hint = lfs.get("next_action", "")
        print(f"  结论: ✅ Session 就绪")
        print(f"         当前: {cs.get('phase', '?')} / {cs.get('unit', '?')}  [{cs.get('unit_status', '?')}]")
        if next_hint:
            print(f"         建议: {next_hint}")
        print(f"\n  >> 请声明本次 Session 目标，等待人工确认后开始工作")
        print(f"{'='*62}\n")


if __name__ == "__main__":
    main()

