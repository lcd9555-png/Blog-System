from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import shutil
from datetime import UTC, datetime
from pathlib import Path


def iso_now() -> str:
    return datetime.now(UTC).isoformat()


def parse_timestamp(value: str | None) -> datetime:
    if not value:
        return datetime.now(UTC)
    parsed = datetime.fromisoformat(value)
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def build_backup_plan(backup_root: Path, db_name: str, timestamp: datetime, weekly_day: int) -> dict:
    stamp = timestamp.strftime("%Y%m%d_%H%M%S")
    file_name = f"blog_backup_{stamp}.sql.gz"
    daily_dir = backup_root / "daily"
    weekly_dir = backup_root / "weekly"
    daily_file = daily_dir / file_name
    weekly_file = weekly_dir / file_name
    return {
        "event_name": "backup.job.completed",
        "db_name": db_name,
        "backup_root": str(backup_root),
        "timestamp": timestamp.isoformat(),
        "file_name": file_name,
        "daily_dir": str(daily_dir),
        "daily_file": str(daily_file),
        "daily_sha256": str(Path(f"{daily_file}.sha256")),
        "weekly_enabled": timestamp.weekday() == weekly_day,
        "weekly_dir": str(weekly_dir),
        "weekly_file": str(weekly_file),
        "retention": {"daily_days": 7, "weekly_weeks": 4},
    }


def _gzip_source(source_file: Path, target_file: Path) -> None:
    target_file.parent.mkdir(parents=True, exist_ok=True)
    with source_file.open("rb") as source, gzip.open(target_file, "wb") as target:
        shutil.copyfileobj(source, target)


def _sha256_file(file_path: Path) -> str:
    digest = hashlib.sha256()
    with file_path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _write_sha256_file(file_path: Path, digest: str) -> Path:
    sha_file = Path(f"{file_path}.sha256")
    sha_file.write_text(f"{digest}  {file_path.name}\n", encoding="utf-8")
    return sha_file


def _cleanup_expired_files(directory: Path, keep_count: int) -> list[str]:
    if not directory.exists():
        return []
    removed: list[str] = []
    candidates = sorted(
        [item for item in directory.glob("blog_backup_*.sql.gz") if item.is_file()],
        key=lambda item: item.stat().st_mtime,
        reverse=True,
    )
    for stale in candidates[keep_count:]:
        sha_file = Path(f"{stale}.sha256")
        stale.unlink(missing_ok=True)
        sha_file.unlink(missing_ok=True)
        removed.append(stale.name)
    return removed


def execute_backup(plan: dict, source_file: Path | None, dry_run: bool) -> dict:
    daily_file = Path(plan["daily_file"])
    weekly_file = Path(plan["weekly_file"])
    if dry_run:
        plan["mode"] = "dry-run"
        return plan
    if source_file is None or not source_file.exists():
        raise FileNotFoundError("执行备份需要存在的 --source-file")

    _gzip_source(source_file, daily_file)
    digest = _sha256_file(daily_file)
    _write_sha256_file(daily_file, digest)

    if plan["weekly_enabled"]:
        weekly_file.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(daily_file, weekly_file)
        _write_sha256_file(weekly_file, digest)

    plan["sha256"] = digest
    plan["removed_daily"] = _cleanup_expired_files(Path(plan["daily_dir"]), keep_count=7)
    plan["removed_weekly"] = _cleanup_expired_files(Path(plan["weekly_dir"]), keep_count=4)
    plan["mode"] = "execute"
    return plan


def main() -> None:
    parser = argparse.ArgumentParser(description="Backup runtime helper")
    parser.add_argument("--backup-root", default="/var/backups/blog")
    parser.add_argument("--db-name", default="blog")
    parser.add_argument("--timestamp")
    parser.add_argument("--weekly-day", type=int, default=0)
    parser.add_argument("--source-file")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    timestamp = parse_timestamp(args.timestamp)
    plan = build_backup_plan(Path(args.backup_root), args.db_name, timestamp, args.weekly_day)
    result = execute_backup(plan, Path(args.source_file) if args.source_file else None, args.dry_run)
    result["generated_at"] = iso_now()
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
