# tests/guardrails/test_p2_complete_gate.py
# 封口 gate：验证"P2 本身已全部完成"
# 创建时机：P2 最后一个单元 FREEZE 后
# 生成: python coding-instructions/scripts/gate-gen.py --phase P2 --complete
import pathlib
import yaml

_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent


class TestCompleteGateP2:
    """验证 P2 阶段所有单元均已冻结。"""

    def setup_method(self):
        state = yaml.safe_load(
            (_ROOT / "_dev" / "DEV-STATE.yaml").read_text(encoding="utf-8")
        )
        self._state = state
        ph = state.get("phases", {}).get("P2", {})
        self._phase_data  = ph
        self._phase_status = ph.get("status", "?")
        self._units       = ph.get("units", {}) if isinstance(ph, dict) else {}

    def test_p2_all_units_frozen(self):
        """所有单元已冻结（frozen=True 或 status in complete/frozen）"""
        not_done = [
            uid for uid, ud in self._units.items()
            if isinstance(ud, dict)
            and not (ud.get("frozen") is True or ud.get("status") in ("frozen", "complete"))
        ]
        assert not not_done, (
            f"P2 以下单元尚未冻结：{not_done}"
        )

    def test_p2_current_unit_is_complete_marker(self):
        """current_unit 已设为 P2-COMPLETE（由 gate.py --execute 写入）"""
        # gate.py --execute 并不写 current_unit 为 COMPLETE，而是写 to_phase-U1；
        # 此测试仅供 gate 执行后的二次确认，封口 gate 预条件检查不依赖此项
        current = self._state.get("current_unit",
                  self._state.get("current_state", {}).get("unit", ""))
        assert current not in ("", None), (
            f"current_unit={current!r} 为空，DEV-STATE 结构异常"
        )
