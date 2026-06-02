# tests/guardrails/test_p3_gate.py
# 入口 gate：验证"已成功进入 P3"
# ⚠️ current_phase 断言必须用 >= P3，禁止 == P3
#    （推进到 P3+1 后此测试仍应 GREEN）
# 生成: python coding-instructions/scripts/gate-gen.py --phase P3
import pathlib
import yaml
from tests.guardrails._phase_compat import phase_ge

_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent


class TestEntryGateP3:
    """验证当前阶段已推进到 P3 或更高。"""

    def setup_method(self):
        state = yaml.safe_load(
            (_ROOT / "_dev" / "DEV-STATE.yaml").read_text(encoding="utf-8")
        )
        self._state = state

    def test_current_phase_is_at_least_p3(self):
        """current_phase >= P3（穿越验证，不得用 ==）"""
        current = self._state.get("current_state", {}).get("phase", "")
        assert phase_ge(current, "P3"), (
            f"current_phase={current!r} 尚未到达 P3，门控未通过"
        )

    def test_p2_phase_status_is_complete(self):
        """P2 阶段级 status 为 complete（gate --execute 写入）"""
        phases = self._state.get("phases", {})
        p_status = phases.get("P2", {}).get("status", "")
        assert p_status == "complete", (
            f"phases.P2.status={p_status!r}，期望 'complete'，"
            f"请运行: gate.py --from P2 --to P3 --execute"
        )

    def test_p2_all_units_frozen(self):
        """所有 P2 单元已冻结"""
        phases = self._state.get("phases", {})
        units = phases.get("P2", {}).get("units", {})
        not_frozen = [
            uid for uid, ud in units.items()
            if not (ud.get("frozen") or ud.get("status") in ("complete", "frozen"))
        ]
        assert not not_frozen, f"以下 P2 单元未冻结: {not_frozen}"
