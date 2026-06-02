from __future__ import annotations

import gzip
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest


pytestmark = pytest.mark.activate


def _write_sample_dump(path: Path) -> None:
    path.write_text("CREATE TABLE demo(id INT);\nINSERT INTO demo VALUES (1);\n", encoding="utf-8")


def _write_gzip_backup(source: Path, target: Path) -> str:
    with source.open("rb") as handle, gzip.open(target, "wb") as gz_handle:
        gz_handle.write(handle.read())
    digest = hashlib.sha256(target.read_bytes()).hexdigest()
    Path(f"{target}.sha256").write_text(f"{digest}  {target.name}\n", encoding="utf-8")
    return digest


def _workspace_tmp(name: str) -> Path:
    base = Path(".test-tmp") / name
    if base.exists():
        shutil.rmtree(base)
    base.mkdir(parents=True, exist_ok=True)
    return base


def test_p2_u1_backup_runtime_dry_run_outputs_daily_and_weekly_plan():
    tmp_path = _workspace_tmp("p2-u1-backup")
    command = [
        sys.executable,
        "scripts/backup_runtime.py",
        "--backup-root",
        str(tmp_path),
        "--db-name",
        "blog",
        "--timestamp",
        "2026-04-06T02:00:00+00:00",
        "--dry-run",
    ]
    result = subprocess.run(command, capture_output=True, text=True, check=True)
    payload = json.loads(result.stdout)
    assert payload["daily_dir"].endswith("daily")
    assert payload["weekly_dir"].endswith("weekly")
    assert payload["weekly_enabled"] is True
    assert payload["event_name"] == "backup.job.completed"


def test_p2_u1_restore_runtime_validates_checksum_and_emits_restore_plan():
    tmp_path = _workspace_tmp("p2-u1-restore")
    dump_file = tmp_path / "blog.sql"
    backup_file = tmp_path / "blog_backup_20260406_020000.sql.gz"
    _write_sample_dump(dump_file)
    digest = _write_gzip_backup(dump_file, backup_file)

    command = [
        sys.executable,
        "scripts/restore_runtime.py",
        "--backup-file",
        str(backup_file),
        "--dry-run",
    ]
    result = subprocess.run(command, capture_output=True, text=True, check=True)
    payload = json.loads(result.stdout)
    assert payload["verified"] is True
    assert payload["sha256"] == digest
    assert payload["event_name"] == "restore.job.completed"
