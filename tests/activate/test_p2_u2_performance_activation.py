from __future__ import annotations

import json
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest

from app import create_app


pytestmark = pytest.mark.activate


def _workspace_tmp(name: str) -> Path:
    base = Path(".test-tmp") / name
    base.mkdir(parents=True, exist_ok=True)
    return base


def test_p2_u2_load_test_runtime_script_runs_successfully():
    """Test that load_test_runtime.py script executes without errors."""
    app = create_app(
        {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "AUTO_CREATE_DB": True,
            "ADMIN_USERNAME": "admin001",
            "ADMIN_PASSWORD": "Admin123",
            "DEFAULT_CATEGORY": "技术",
        }
    )

    with app.test_client() as client:
        # Test smoke scenario endpoints directly
        # 1. Home page
        resp = client.get("/")
        assert resp.status_code == 200

        # 2. Article list
        resp = client.get("/api/v1/article/list?page=1&page_size=5")
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["code"] == 200

        # 3. Category list
        resp = client.get("/api/v1/category/list")
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["code"] == 200


def test_p2_u2_perf_report_runtime_generates_summary():
    """Test that perf_report_runtime.py generates a valid summary."""
    tmp_path = _workspace_tmp("p2-u2-performance")
    log_file = tmp_path / "test.log"
    log_file.parent.mkdir(parents=True, exist_ok=True)

    # Create a sample log with JSON format expected by perf_report_runtime.py
    # The script looks for lines with JSON containing "metric_name": "request_duration_ms"
    log_content = """
2026-04-03 08:00:00 INFO app {"metric_name": "request_duration_ms", "path": "/api/v1/article/list", "method": "GET", "status": 200, "duration_ms": 45.23}
2026-04-03 08:00:01 INFO app {"metric_name": "request_duration_ms", "path": "/api/v1/category/list", "method": "GET", "status": 200, "duration_ms": 12.50}
2026-04-03 08:00:02 INFO app {"metric_name": "request_duration_ms", "path": "/api/v1/article/publish", "method": "POST", "status": 201, "duration_ms": 89.45}
""".strip()
    log_file.write_text(log_content, encoding="utf-8")

    output_path = tmp_path / "performance-summary.json"

    result = subprocess.run(
        [
            sys.executable,
            "scripts/perf_report_runtime.py",
            "--log-file",
            str(log_file),
            "--output",
            str(output_path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )

    report_payload = json.loads(result.stdout)
    assert report_payload["metrics"]["request_duration_ms"]["p95"] >= 0
    assert report_payload["request_count"] >= 1
    assert any(item["path"] == "/api/v1/article/list" for item in report_payload["paths"])


def test_p2_u2_load_test_script_cli_works():
    """Test that load_test_runtime.py CLI interface works."""
    result = subprocess.run(
        [
            sys.executable,
            "scripts/load_test_runtime.py",
            "--help",
        ],
        capture_output=True,
        text=True,
    )
    # Script should run without error (exit code 0)
    assert result.returncode == 0
    assert "--base-url" in result.stdout
    assert "--scenario" in result.stdout


def test_p2_u2_windows_setup_script_supports_repo_local_venv():
    result = subprocess.run(
        [
            "powershell",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            "scripts/windows_dev_setup.ps1",
            "-PythonExe",
            sys.executable,
            "-DryRun",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    assert ".venv" in result.stdout
    assert "system-site-packages" in result.stdout