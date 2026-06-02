from __future__ import annotations

import pathlib

import pytest

from scripts.backup_runtime import build_backup_plan, parse_timestamp


pytestmark = [pytest.mark.guardrail, pytest.mark.guardrails]


def test_p2_u1_backup_plan_uses_required_filename_and_directories():
    timestamp = parse_timestamp("2026-04-07T02:00:00+00:00")
    plan = build_backup_plan(
        pathlib.Path("/var/backups/blog"),
        "blog",
        timestamp,
        weekly_day=timestamp.weekday(),
    )
    assert plan["file_name"] == "blog_backup_20260407_020000.sql.gz"
    assert pathlib.Path(plan["daily_dir"]).name == "daily"
    assert pathlib.Path(plan["weekly_dir"]).name == "weekly"
    assert plan["weekly_enabled"] is True


def test_p2_u1_shell_wrappers_delegate_to_python_runtime():
    backup_script = pathlib.Path("scripts/backup.sh").read_text(encoding="utf-8")
    restore_script = pathlib.Path("scripts/restore.sh").read_text(encoding="utf-8")
    assert "backup_runtime.py" in backup_script
    assert "restore_runtime.py" in restore_script
    assert "python3" in backup_script
    assert "python3" in restore_script


def test_p2_u1_recovery_drill_doc_has_required_columns():
    doc = pathlib.Path("docs/recovery_drill_log.md").read_text(encoding="utf-8")
    assert "恢复耗时" in doc
    assert "验证结果" in doc
    assert "演练环境" in doc
    assert "blog_backup_" in doc
