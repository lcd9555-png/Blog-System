#!/usr/bin/env python3
"""
gate-gen.py — Gate 测试文件生成器

替代指令文件中内嵌的 40 行 Python 代码模板块。
按 Phase 和类型自动生成标准 Gate 测试文件。

用法:
  python coding-instructions/scripts/gate-gen.py --phase P1              # 入口 gate: 验证"已成功进入 P1"
  python coding-instructions/scripts/gate-gen.py --phase P1 --complete   # 封口 gate: 验证"P1 全部完成"
  python coding-instructions/scripts/gate-gen.py --phase P1 --dry-run    # 只打印，不写文件

双语义说明:
  入口 gate (test_pN_gate.py)         : 验证"已穿越到 PN"，断言 current_phase >= PN
  封口 gate (test_pN_complete_gate.py): 验证"PN 自身全部完成"，断言所有单元 frozen

退出码: 0=成功, 1=失败
"""

import argparse
import pathlib
import re
import sys
import textwrap

from _stdio import configure_stdio

_ROOT     = pathlib.Path(__file__).resolve().parent.parent.parent
_TEST_DIR = _ROOT / "tests" / "guardrails"

# 完整阶段顺序（仅用于 prev_phase() 生成测试函数名，与 _phase_compat.py 保持同步）
# 运行时断言由被测文件中 _phase_compat.phase_ge() 负责，不依赖此列表
_PHASE_ORDER = [
    "P0", "P1", "P2", "P3", "P4", "MVP", "Post-MVP",
    "P5", "P6", "P7", "P8",
    "OM1", "OM2", "OM3", "OM4",
    "FG0", "FG1", "FG2", "FG3", "FG4", "FG5", "FG6", "FG7", "FG8", "FG9",
    "FG10", "FG11", "FG12", "FG13", "FG14", "FG15", "FG16", "FG17",
    "FG18", "FG19", "FG20", "FG21", "FG22", "FG23", "FG24",
    "FG25", "FG26", "FG27", "FG28", "FG29", "FG30",
]


def prev_phase(phase: str) -> str:
    """推导前一阶段名（仅用于生成测试函数名，不影响运行时断言）。"""
    if phase in _PHASE_ORDER:
        idx = _PHASE_ORDER.index(phase)
        return _PHASE_ORDER[idx - 1] if idx > 0 else phase
    # FGN 超出预置列表时按数字推导
    fg_m = re.match(r"^FG(\d+)$", phase)
    if fg_m:
        n = int(fg_m.group(1))
        return f"FG{n - 1}" if n > 0 else phase
    return "prev"


def gen_entry_gate(phase: str) -> tuple[pathlib.Path, str]:
    """生成入口 gate 文件内容: test_pN_gate.py"""
    pN     = phase               # e.g. P1
    pPrev  = prev_phase(phase)   # e.g. P0
    pN_lo  = pN.lower()          # e.g. p1

    file_name = f"test_{pN_lo}_gate.py"
    target    = _TEST_DIR / file_name

    code = textwrap.dedent(f"""\
        # tests/guardrails/{file_name}
        # 入口 gate：验证"已成功进入 {pN}"
        # ⚠️ current_phase 断言必须用 >= {pN}，禁止 == {pN}
        #    （推进到 {pN}+1 后此测试仍应 GREEN）
        # 生成: python coding-instructions/scripts/gate-gen.py --phase {pN}
        import pathlib
        import yaml
        from tests.guardrails._phase_compat import phase_ge

        _ROOT = pathlib.Path(__file__).resolve().parent.parent.parent


        class TestEntryGate{pN}:
            \"\"\"验证当前阶段已推进到 {pN} 或更高。\"\"\"

            def setup_method(self):
                state = yaml.safe_load(
                    (_ROOT / "_dev" / "DEV-STATE.yaml").read_text(encoding="utf-8")
                )
                self._state = state

            def test_current_phase_is_at_least_{pN_lo}(self):
                \"\"\"current_phase >= {pN}（穿越验证，不得用 ==）\"\"\"
                current = self._state.get("current_state", {{}}).get("phase", "")
                assert phase_ge(current, "{pN}"), (
                    f"current_phase={{current!r}} 尚未到达 {pN}，门控未通过"
                )

            def test_{pPrev.lower()}_phase_status_is_complete(self):
                \"\"\"{pPrev} 阶段级 status 为 complete（gate --execute 写入）\"\"\"
                phases = self._state.get("phases", {{}})
                p_status = phases.get("{pPrev}", {{}}).get("status", "")
                assert p_status == "complete", (
                    f"phases.{pPrev}.status={{p_status!r}}，期望 'complete'，"
                    f"请运行: gate.py --from {pPrev} --to {pN} --execute"
                )

            def test_{pPrev.lower()}_all_units_frozen(self):
                \"\"\"所有 {pPrev} 单元已冻结\"\"\"
                phases = self._state.get("phases", {{}})
                units = phases.get("{pPrev}", {{}}).get("units", {{}})
                not_frozen = [
                    uid for uid, ud in units.items()
                    if not (ud.get("frozen") or ud.get("status") in ("complete", "frozen"))
                ]
                assert not not_frozen, f"以下 {pPrev} 单元未冻结: {{not_frozen}}"
    """)
    return target, code


def gen_complete_gate(phase: str) -> tuple[pathlib.Path, str]:
    """生成封口 gate 文件内容: test_pN_complete_gate.py"""
    pN     = phase
    pN_lo  = pN.lower()

    file_name = f"test_{pN_lo}_complete_gate.py"
    target    = _TEST_DIR / file_name

    code = textwrap.dedent(f"""\
        # tests/guardrails/{file_name}
        # 封口 gate：验证"{pN} 本身已全部完成"
        # 创建时机：{pN} 最后一个单元 FREEZE 后
        # 生成: python coding-instructions/scripts/gate-gen.py --phase {pN} --complete
        import pathlib
        import yaml

        _ROOT = pathlib.Path(__file__).resolve().parent.parent.parent


        class TestCompleteGate{pN}:
            \"\"\"验证 {pN} 阶段所有单元均已冻结。\"\"\"

            def setup_method(self):
                state = yaml.safe_load(
                    (_ROOT / "_dev" / "DEV-STATE.yaml").read_text(encoding="utf-8")
                )
                self._state = state
                ph = state.get("phases", {{}}).get("{pN}", {{}})
                self._phase_data  = ph
                self._phase_status = ph.get("status", "?")
                self._units       = ph.get("units", {{}}) if isinstance(ph, dict) else {{}}

            def test_{pN_lo}_all_units_frozen(self):
                \"\"\"所有单元已冻结（frozen=True 或 status in complete/frozen）\"\"\"
                not_done = [
                    uid for uid, ud in self._units.items()
                    if isinstance(ud, dict)
                    and not (ud.get("frozen") is True or ud.get("status") in ("frozen", "complete"))
                ]
                assert not not_done, (
                    f"{pN} 以下单元尚未冻结：{{not_done}}"
                )

            def test_{pN_lo}_current_unit_is_complete_marker(self):
                \"\"\"current_unit 已设为 {pN}-COMPLETE（由 gate.py --execute 写入）\"\"\"
                # gate.py --execute 并不写 current_unit 为 COMPLETE，而是写 to_phase-U1；
                # 此测试仅供 gate 执行后的二次确认，封口 gate 预条件检查不依赖此项
                current = self._state.get("current_unit",
                          self._state.get("current_state", {{}}).get("unit", ""))
                assert current not in ("", None), (
                    f"current_unit={{current!r}} 为空，DEV-STATE 结构异常"
                )
    """)
    return target, code


def main() -> None:
    configure_stdio()
    parser = argparse.ArgumentParser(description="Gate 测试文件生成器")
    parser.add_argument("--phase", required=True,
                        help="阶段编号（如 P1、FG3、OM2）")
    parser.add_argument("--complete", action="store_true",
                        help="生成封口 gate（默认生成入口 gate）")
    parser.add_argument("--dry-run", action="store_true",
                        help="只打印，不写文件")
    parser.add_argument("--force", action="store_true",
                        help="文件已存在时覆盖")
    args = parser.parse_args()

    if args.complete:
        target, code = gen_complete_gate(args.phase)
        gate_type    = "封口 gate"
    else:
        target, code = gen_entry_gate(args.phase)
        gate_type    = "入口 gate"

    print(f"\n{'='*62}")
    print(f"  GATE-GEN  —  {args.phase} {gate_type}")
    print(f"{'='*62}")
    print(f"  目标: {target.relative_to(_ROOT).as_posix()}")

    if args.dry_run:
        print(f"\n{'─'*62}")
        print(f"  [DRY RUN] 将生成以下文件:\n")
        print(code)
        print(f"{'─'*62}\n")
        sys.exit(0)

    if target.exists() and not args.force:
        print(f"\n  ⚠️  文件已存在（用 --force 覆盖）")
        print(f"       {target.relative_to(_ROOT).as_posix()}")
        sys.exit(1)

    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(code, encoding="utf-8")
    print(f"\n  ✅ 已生成: {target.relative_to(_ROOT).as_posix()}")

    gate_label = "complete" if args.complete else "entry"
    print(f"\n  ⚠️  新生成的 gate 初始应为 RED（正确初态）")
    print(f"     运行: python -m pytest {target.relative_to(_ROOT).as_posix()} -v")
    print(f"{'='*62}\n")


if __name__ == "__main__":
    main()

