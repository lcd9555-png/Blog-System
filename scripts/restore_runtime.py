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


def _sha256_file(file_path: Path) -> str:
    digest = hashlib.sha256()
    with file_path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _expected_sha256(sha_file: Path) -> str:
    return sha_file.read_text(encoding="utf-8").strip().split()[0]


def build_restore_plan(backup_file: Path, output_dump: Path | None, dry_run: bool) -> dict:
    output_path = output_dump or backup_file.with_suffix("").with_suffix(".sql")
    return {
        "event_name": "restore.job.completed",
        "backup_file": str(backup_file),
        "sha256_file": str(Path(f"{backup_file}.sha256")),
        "output_dump": str(output_path),
        "mode": "dry-run" if dry_run else "execute",
    }


def execute_restore(plan: dict, dry_run: bool) -> dict:
    backup_file = Path(plan["backup_file"])
    sha_file = Path(plan["sha256_file"])
    output_dump = Path(plan["output_dump"])

    if not backup_file.exists():
        raise FileNotFoundError("备份文件不存在")
    if not sha_file.exists():
        raise FileNotFoundError("校验文件不存在")

    actual = _sha256_file(backup_file)
    expected = _expected_sha256(sha_file)
    if actual != expected:
        raise ValueError("SHA256 校验失败")

    plan["sha256"] = actual
    plan["verified"] = True
    if dry_run:
        return plan

    output_dump.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(backup_file, "rb") as source, output_dump.open("wb") as target:
        shutil.copyfileobj(source, target)
    return plan


def main() -> None:
    parser = argparse.ArgumentParser(description="Restore runtime helper")
    parser.add_argument("--backup-file", required=True)
    parser.add_argument("--output-dump")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    plan = build_restore_plan(
        Path(args.backup_file),
        Path(args.output_dump) if args.output_dump else None,
        args.dry_run,
    )
    result = execute_restore(plan, args.dry_run)
    result["generated_at"] = iso_now()
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
