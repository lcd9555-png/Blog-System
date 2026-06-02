from __future__ import annotations

from pathlib import Path

import pytest


pytestmark = [pytest.mark.guardrail, pytest.mark.guardrails]


ACTIVATION_FILE = Path("tests/activate/test_p0_u1_activation.py")
GUARDRAIL_FILE = Path("tests/guardrails/test_p0_u1_guardrails.py")


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def test_c01_c08_consensus_traceability_targets_exist():
    activation_text = _read(ACTIVATION_FILE)
    guardrail_text = _read(GUARDRAIL_FILE)

    # #01 #06 #07 #08
    assert "test_p0_u1_http_flow_register_login_publish_comment_and_admin_dashboard" in activation_text

    # #02
    assert "test_p0_u1_publish_requires_login" in guardrail_text

    # #03
    assert "test_p0_u1_register_rejects_invalid_username" in guardrail_text

    # #04
    assert "test_p0_u1_login_lock_after_five_failures" in guardrail_text

    # #05
    assert "test_p0_u1_admin_cannot_disable_self" in guardrail_text
