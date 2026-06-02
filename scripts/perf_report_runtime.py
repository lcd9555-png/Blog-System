from __future__ import annotations

import argparse
import json
import re
from datetime import UTC, datetime
from pathlib import Path

FRONTEND_METRIC_NAMES = ["dom_content_loaded_ms"]


def iso_now() -> str:
    return datetime.now(UTC).isoformat()


def percentile(values: list[float], ratio: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = max(0, min(len(ordered) - 1, int(round((len(ordered) - 1) * ratio))))
    return round(ordered[index], 2)


def _extract_json_payload(line: str) -> dict | None:
    match = re.search(r"(\{.*\})", line)
    if not match:
        return None
    try:
        return json.loads(match.group(1))
    except json.JSONDecodeError:
        return None


def summarize_request_log(log_file: Path, output_path: Path | None = None) -> dict:
    records: list[dict] = []
    if log_file.exists():
        for line in log_file.read_text(encoding="utf-8", errors="replace").splitlines():
            payload = _extract_json_payload(line)
            if payload and payload.get("metric_name") == "request_duration_ms":
                records.append(payload)

    durations = [float(item.get("duration_ms") or 0.0) for item in records]
    grouped: dict[str, list[dict]] = {}
    for item in records:
        grouped.setdefault(str(item.get("path", "")), []).append(item)

    summary = {
        "event_name": "performance_report.generated",
        "generated_at": iso_now(),
        "request_count": len(records),
        "metrics": {
            "request_duration_ms": {
                "p50": percentile(durations, 0.50),
                "p95": percentile(durations, 0.95),
                "max": round(max(durations), 2) if durations else 0.0,
            },
            "load_test_http_5xx_total": sum(1 for item in records if int(item.get("status", 0)) >= 500),
            "frontend_expected_metrics": FRONTEND_METRIC_NAMES,
        },
        "paths": [
            {
                "path": path,
                "request_count": len(items),
                "p95": percentile([float(item.get("duration_ms") or 0.0) for item in items], 0.95),
                "status_5xx": sum(1 for item in items if int(item.get("status", 0)) >= 500),
            }
            for path, items in sorted(grouped.items())
        ],
    }
    if output_path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Summarize request-duration logs")
    parser.add_argument("--log-file", required=True)
    parser.add_argument("--output")
    args = parser.parse_args()

    result = summarize_request_log(
        Path(args.log_file),
        Path(args.output) if args.output else None,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
