from __future__ import annotations

from pathlib import Path

import pytest


pytestmark = [pytest.mark.guardrail, pytest.mark.guardrails]


def test_p2_u2_request_context_logs_required_fields():
    middleware = Path("app/middleware/request_context.py").read_text(encoding="utf-8")
    assert "request_duration_ms" in middleware
    assert "duration_ms" in middleware
    assert "trace_id" in middleware
    assert "timestamp" in middleware
    assert "path" in middleware
    assert "status" in middleware


def test_p2_u2_perf_assets_publish_required_metric_names():
    load_test = Path("scripts/load_test_runtime.py").read_text(encoding="utf-8")
    perf_report = Path("scripts/perf_report_runtime.py").read_text(encoding="utf-8")
    browser_snippet = Path("scripts/browser_perf_snippet.js").read_text(encoding="utf-8")
    report_doc = Path("docs/performance_test_report.md").read_text(encoding="utf-8")

    assert "load_test_http_5xx_total" in load_test
    assert "request_duration_ms" in perf_report
    assert "dom_content_loaded_ms" in browser_snippet
    assert "P95" in report_doc
    assert "100 并发" in report_doc


def test_p2_u2_windows_scripts_use_repo_local_venv():
    setup_script = Path("scripts/windows_dev_setup.ps1").read_text(encoding="utf-8")
    start_script = Path("scripts/windows_dev_start.ps1").read_text(encoding="utf-8")
    test_script = Path("scripts/windows_dev_test.ps1").read_text(encoding="utf-8")

    assert ".venv" in setup_script
    assert "system-site-packages" in setup_script
    assert ".venv" in start_script
    assert "run.py" in start_script
    assert "pytest -q" in test_script
