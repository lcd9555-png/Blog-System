# tests/guardrails/test_p4_gate.py
# 入口 gate：验证"已成功进入 P4"
# ⚠️ current_phase 断言必须用 >= P4，禁止 == P4
#    （推进到 P4+1 后此测试仍应 GREEN）
# 生成: python coding-instructions/scripts/gate-gen.py --phase P4
import pathlib
import yaml
from tests.guardrails._phase_compat import phase_ge

_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent


class TestEntryGateP4:
    """验证当前阶段已推进到 P4 或更高。"""

    def setup_method(self):
        state = yaml.safe_load(
            (_ROOT / "_dev" / "DEV-STATE.yaml").read_text(encoding="utf-8")
        )
        self._state = state

    def test_current_phase_is_at_least_p4(self):
        """current_phase >= P4（穿越验证，不得用 ==）"""
        current = self._state.get("current_state", {}).get("phase", "")
        assert phase_ge(current, "P4"), (
            f"current_phase={current!r} 尚未到达 P4，门控未通过"
        )

    def test_p3_phase_status_is_complete(self):
        """P3 阶段级 status 为 complete（gate --execute 写入）"""
        phases = self._state.get("phases", {})
        p_status = phases.get("P3", {}).get("status", "")
        assert p_status == "complete", (
            f"phases.P3.status={p_status!r}，期望 'complete'，"
            f"请运行: gate.py --from P3 --to P4 --execute"
        )

    def test_p3_all_units_frozen(self):
        """所有 P3 单元已冻结"""
        phases = self._state.get("phases", {})
        units = phases.get("P3", {}).get("units", {})
        not_frozen = [
            uid for uid, ud in units.items()
            if not (ud.get("frozen") or ud.get("status") in ("complete", "frozen"))
        ]
        assert not not_frozen, f"以下 P3 单元未冻结: {not_frozen}"
