#!/usr/bin/env python3
"""
gate.py — 阶段门控执行器（替代 30-阶段门控 步骤 ①③④⑤）

步骤:
  ①  冷数据迁移检查：生成 Px-FROZEN-SUMMARY.md，清除 DEV-STATE 禁止字段
  ②  提示需手动创建的 gate 文件（无法自动生成业务内容）
  ③  运行门控测试（pytest）
  ④  更新 DEV-STATE：current_phase → Px+1

安全设计:
  默认为 --dry-run（只打印计划，不修改文件）
  用 --execute 才实际执行文件变更

用法:
  python coding-instructions/scripts/gate.py --from P0 --to P1              # 干运行，只报告
  python coding-instructions/scripts/gate.py --from P0 --to P1 --execute    # 实际执行

退出码:
  0 = 门控通过（或干运行完成）
  1 = 门控测试失败或存在阻塞项
"""

import argparse
import datetime
import pathlib
import subprocess
import sys
from typing import Optional

import yaml
from _stdio import configure_stdio

_ROOT        = pathlib.Path(__file__).resolve().parent.parent.parent
_DEV_STATE   = _ROOT / "_dev" / "DEV-STATE.yaml"
_SCHEMA      = _ROOT / "_dev" / "DEV-STATE-SCHEMA.yaml"
_FROZEN_ARCH = _ROOT / "_dev" / "FROZEN-ARCHIVE"

# 冷热分离禁止字段（来自 DEV-STATE-SCHEMA.yaml）
_PROHIBITED_KEYS = [
    "completed_units",
    "guardrail_tests",
    "execution_log",
    "unit_details",
    "wiring_checklist",
    "issues",
]


# ─────────────────────────────────────────────────────────────────────────────
# 工具函数
# ─────────────────────────────────────────────────────────────────────────────

def load_yaml(path: pathlib.Path) -> Optional[dict]:
    if not path.exists():
        return None
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def dump_yaml(data: dict) -> str:
    return yaml.dump(data, allow_unicode=True, default_flow_style=False, sort_keys=False)


def now_utc() -> str:
    return datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def today_str() -> str:
    return datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%d")


# ─────────────────────────────────────────────────────────────────────────────
# FROZEN-SUMMARY 生成
# ─────────────────────────────────────────────────────────────────────────────

def generate_frozen_summary(phase: str, completed_units: list, frozen_files: list) -> str:
    lines = [
        f"# {phase}-FROZEN-SUMMARY.md",
        f"# 自动生成于: {today_str()}（由 scripts/gate.py 生成）",
        f"",
        f"## 概要",
        f"",
        f"| 项目 | 值 |",
        f"|------|---|",
        f"| 阶段 | {phase} |",
        f"| 单元数 | {len(completed_units)} |",
        f"| 冻结文件 | {len(frozen_files)} 个 |",
        f"| 生成时间 | {today_str()} |",
        f"",
        f"## 冻结单元清单",
        f"",
        f"| 单元 | 名称 | 测试数 | Pass | 冻结时间 |",
        f"|------|------|--------|------|---------|",
    ]
    for u in completed_units:
        stats = u.get("test_stats", {})
        lines.append(
            f"| {u.get('unit', '?')} | {u.get('name', '—')} | "
            f"{stats.get('total_tests', '?')} | {stats.get('passed', '?')} | "
            f"{u.get('frozen_at', '?')} |"
        )
    lines += ["", "## 冻结文件清单", ""]
    for u in completed_units:
        lines.append(f"### {u.get('unit', '?')} — {u.get('name', '—')}")
        for f in u.get("impl_files", []):
            lines.append(f"- `{f}`")
        for f in u.get("test_files", []):
            lines.append(f"- `{f}`  *(test)*")
        lines.append("")
    lines += [
        f"## 共识审计",
        f"",
        f"> {phase} 所有原子单元均已通过护栏测试。",
        f"> 共识编号覆盖详见各单元 SPEC 文件 + `_dev/ARCHITECTURE-CONSENSUS.md`。",
        f"",
        f"## 接口摘要",
        f"",
        f"> 详见 `_dev/BUILD-MANIFEST.md` 对应 [{phase}] 区块。",
        f"",
    ]
    return "\n".join(lines)


# ─────────────────────────────────────────────────────────────────────────────
# 门控测试
# ─────────────────────────────────────────────────────────────────────────────

def run_gate_tests(from_phase: str, to_phase: str) -> tuple[Optional[int], str]:
    """运行门控前置检查测试（仅 from_phase 封口 gate）。

    设计说明：
      - from_phase 封口 gate (test_{from}_complete_gate.py): 验证 from_phase 已全部完成，
        必须在阶段切换**前**通过，是阻断 gate 执行的唯一门控。
      - to_phase 入口 gate (test_{to}_gate.py): 验证已成功进入 to_phase，
        是**后置验证**，只能在切换后运行，不在此处检查。
    """
    # 只包含 from_phase 封口 gate 作为前置检查
    test_targets = [
        f"tests/guardrails/test_{from_phase.lower()}_complete_gate.py",
        "tests/guardrails/shared/",
    ]
    existing = [t for t in test_targets if (_ROOT / t).exists()]

    if not existing:
        msg = (
            f"⚠️  未找到 {from_phase} 封口 gate 测试\n"
            f"   期望路径: tests/guardrails/test_{from_phase.lower()}_complete_gate.py\n"
            f"   生成命令: python coding-instructions/scripts/gate-gen.py --phase {from_phase} --complete"
        )
        return None, msg

    cmd = [sys.executable, "-m", "pytest"] + existing + ["--tb=short", "-q"]
    result = subprocess.run(cmd, capture_output=True, text=True, cwd=_ROOT)
    return result.returncode, result.stdout + result.stderr


# ─────────────────────────────────────────────────────────────────────────────
# 主入口
# ─────────────────────────────────────────────────────────────────────────────

def main() -> None:
    configure_stdio()
    parser = argparse.ArgumentParser(description="阶段门控执行器")
    parser.add_argument("--from", dest="from_phase", required=True,
                        help="当前阶段（如 P0）")
    parser.add_argument("--to",   dest="to_phase",   required=True,
                        help="目标阶段（如 P1）")
    parser.add_argument("--execute", action="store_true",
                        help="实际执行文件变更（默认为干运行）")
    args = parser.parse_args()

    from_phase = args.from_phase.upper()
    to_phase   = args.to_phase.upper()
    is_dry     = not args.execute

    mode = "DRY RUN（只报告，不修改文件）" if is_dry else "EXECUTE ⚠️  正在修改文件"
    print(f"\n{'='*62}")
    print(f"  GATE: {from_phase} → {to_phase}   [{mode}]")
    print(f"{'='*62}")

    blockers = []

    # 读取 DEV-STATE
    dev_state = load_yaml(_DEV_STATE)
    if dev_state is None:
        print(f"\n❌ DEV-STATE.yaml 不存在，退出")
        sys.exit(1)

    cs              = dev_state.get("current_state", {})
    completed_units = dev_state.get("completed_units", [])
    frozen_files    = dev_state.get("frozen_files", [])

    # 过滤出属于 from_phase 的已完成单元
    phase_units = [u for u in completed_units if u.get("phase") == from_phase]

    # ── ① 冷数据迁移 ────────────────────────────────────────────
    print(f"\n[ ① ]  冷数据迁移")
    summary_path = _FROZEN_ARCH / f"{from_phase}-FROZEN-SUMMARY.md"

    # 检查禁止字段
    schema_data    = load_yaml(_SCHEMA) or {}
    prohibited_in_schema = schema_data.get("prohibited_keys", _PROHIBITED_KEYS)
    present_prohibited   = [k for k in prohibited_in_schema if k in dev_state]

    if summary_path.exists():
        print(f"  ✅ {summary_path.relative_to(_ROOT).as_posix()} 已存在")
    elif not phase_units and not present_prohibited:
        print(f"  ✅ 无需迁移（DEV-STATE 中无 {from_phase} 已完成单元）")
    else:
        unit_count = len(phase_units)
        print(f"  📋 需生成 {summary_path.relative_to(_ROOT).as_posix()} ({unit_count} 个单元)")
        if is_dry:
            print(f"     → 将包含: {[u.get('unit') for u in phase_units]}")
        else:
            _FROZEN_ARCH.mkdir(parents=True, exist_ok=True)
            content = generate_frozen_summary(from_phase, phase_units, frozen_files)
            summary_path.write_text(content, encoding="utf-8")
            print(f"  ✅ 已写入 {summary_path.relative_to(_ROOT).as_posix()}")

    if present_prohibited:
        print(f"\n  ⚠️  DEV-STATE 含禁止字段（违反冷热分离）: {present_prohibited}")
        if is_dry:
            print(f"     → 将删除这些字段（迁移后 DEV-STATE 只保留热数据）")
        else:
            for k in present_prohibited:
                del dev_state[k]
            # 立即写回磁盘，让步骤③的测试读到干净文件
            _DEV_STATE.write_text(dump_yaml(dev_state), encoding="utf-8")
            print(f"  ✅ 已从 DEV-STATE 删除禁止字段，并写回磁盘")
    else:
        print(f"  ✅ DEV-STATE 无禁止字段")

    # DEV-STATE 大小核查
    state_size = _DEV_STATE.stat().st_size
    if state_size >= 30_000:
        blockers.append(f"DEV-STATE 超过 30KB ({state_size/1024:.1f} KB)")
        print(f"  ❌ DEV-STATE 超过 30KB（{state_size/1024:.1f} KB），须先瘦身")
    else:
        print(f"  ✅ DEV-STATE 大小: {state_size/1024:.1f} KB（< 30KB）")

    # ── ② 新阶段 Gate 文件提示 ──────────────────────────────────
    print(f"\n[ ② ]  {to_phase} Gate 文件")
    new_gate = _ROOT / "tests" / "guardrails" / f"test_{to_phase.lower()}_gate.py"
    if new_gate.exists():
        print(f"  ✅ {new_gate.relative_to(_ROOT).as_posix()} 已存在")
    else:
        print(f"  ⚠️  {new_gate.relative_to(_ROOT).as_posix()} 不存在")
        print(f"      → 请参考 30-阶段门控 §Gate测试代码模式 手动创建")
        print(f"         (内含 {to_phase} 目标的业务验证逻辑，需人工定义)")

    # ── ③ 运行门控测试 ──────────────────────────────────────────
    print(f"\n[ ③ ]  门控测试")
    ret, output = run_gate_tests(from_phase, to_phase)

    test_passed = False
    if ret is None:
        # 封口 gate 文件不存在 — 硬阻断
        for line in output.splitlines():
            print(f"  {line}")
        blockers.append(
            f"{from_phase} 封口 gate 不存在 — 必须先运行: "
            f"gate-gen.py --phase {from_phase} --complete"
        )
        print(f"  ❌ {from_phase} 封口 gate 文件缺失，禁止执行阶段切换")
    else:
        lines = output.splitlines()
        summary_lines = [
            l for l in lines
            if any(k in l for k in ["passed", "failed", "error", "PASSED", "FAILED", "ERROR"])
        ]
        for line in summary_lines[-5:]:
            print(f"  {line.strip()}")
        if ret != 0:
            blockers.append("门控测试失败（一条或多条 pytest 测试未通过）")
            print(f"  ❌ 测试失败")
        else:
            test_passed = True
            print(f"  ✅ 测试通过")

    # ── ④ 更新 DEV-STATE ────────────────────────────────────────
    print(f"\n[ ④ ]  DEV-STATE 阶段切换  {from_phase} → {to_phase}")
    if is_dry:
        print(f"     → current_state.phase  : {from_phase} → {to_phase}")
        print(f"     → current_state.unit   : {to_phase}-U1")
        print(f"     → current_state.unit_status: not-started")
    elif test_passed:
        # 步骤①已写回干净 DEV-STATE，这里只需追加 phase 变更
        dev_state_fresh = load_yaml(_DEV_STATE) or {}
        cs_fresh = dev_state_fresh.get("current_state", {})
        cs_fresh["phase"]        = to_phase
        cs_fresh["unit"]         = f"{to_phase}-U1"
        cs_fresh["unit_status"]  = "not-started"
        cs_fresh["last_updated"] = now_utc()
        cs_fresh["updated_by"]   = "script: gate.py"
        dev_state_fresh["current_state"]      = cs_fresh
        dev_state_fresh["version_updated_at"] = now_utc()
        # 将 from_phase 的阶段级 status 标记为 complete
        phases = dev_state_fresh.setdefault("phases", {})
        from_phase_data = phases.setdefault(from_phase, {})
        from_phase_data["status"] = "complete"
        _DEV_STATE.write_text(dump_yaml(dev_state_fresh), encoding="utf-8")
        print(f"  ✅ DEV-STATE 已更新：current_phase → {to_phase}")
        print(f"  ✅ phases.{from_phase}.status → complete")
    else:
        print(f"  ⏭️  跳过（门控测试失败，不更新 DEV-STATE）")
        print(f"  ⏭️  跳过（干运行，不修改 DEV-STATE）")

    # ── 最终结论 ────────────────────────────────────────────────
    print(f"\n{'='*62}")
    if blockers:
        print(f"  结论: ❌ 阶段切换被阻塞\n")
        for b in blockers:
            print(f"    🔴 {b}")
        print(f"{'='*62}\n")
        sys.exit(1)
    elif is_dry:
        needs_action = present_prohibited or (not summary_path.exists() and phase_units)
        print(f"  结论: 📋 干运行完成")
        if needs_action:
            print(f"\n  执行以下命令以真正执行切换:")
            print(f"    python coding-instructions/scripts/gate.py --from {from_phase} --to {to_phase} --execute")
        else:
            print(f"  无需冷数据迁移，执行切换:")
            print(f"    python coding-instructions/scripts/gate.py --from {from_phase} --to {to_phase} --execute")
        print(f"{'='*62}\n")
    else:
        print(f"  结论: ✅  {from_phase} → {to_phase} 阶段切换完成")
        print(f"         下一步: 创建 {to_phase}-U1 SPEC")
        print(f"{'='*62}\n")


if __name__ == "__main__":
    main()

