from __future__ import annotations

import argparse
import http.cookiejar
import json
import random
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import UTC, datetime
from pathlib import Path


SCENARIOS: dict[str, list[dict]] = {
    "smoke": [
        {"name": "home_page", "method": "GET", "path": "/", "weight": 1},
        {"name": "article_list", "method": "GET", "path": "/api/v1/article/list?page=1&page_size=5", "weight": 3},
        {"name": "category_list", "method": "GET", "path": "/api/v1/category/list", "weight": 1},
    ],
    "acceptance": [
        {"name": "article_list", "method": "GET", "path": "/api/v1/article/list?page=1&page_size=10", "weight": 4},
        {"name": "article_detail", "method": "GET", "path": "/api/v1/article/detail?article_id=1", "weight": 3},
        {"name": "comment_list", "method": "GET", "path": "/api/v1/comment/list?article_id=1&page=1&page_size=10", "weight": 3},
        {
            "name": "article_publish",
            "method": "POST",
            "path": "/api/v1/article/publish",
            "weight": 1,
            "auth_required": True,
            "payload": {
                "title": "Performance Probe Article",
                "content": "This article is created by the acceptance load-test asset.",
                "category_id": 1,
            },
        },
        {"name": "admin_dashboard", "method": "GET", "path": "/api/v1/admin/dashboard", "weight": 1, "auth_required": True},
    ],
}


def iso_now() -> str:
    return datetime.now(UTC).isoformat()


def percentile(values: list[float], ratio: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = max(0, min(len(ordered) - 1, int(round((len(ordered) - 1) * ratio))))
    return round(ordered[index], 2)


def build_request_plan(scenario_name: str, request_count: int) -> list[dict]:
    scenarios = SCENARIOS.get(scenario_name)
    if not scenarios:
        raise ValueError(f"Unknown scenario: {scenario_name}")
    weighted: list[dict] = []
    for spec in scenarios:
        weighted.extend([spec] * max(1, int(spec.get("weight", 1))))
    return [weighted[index % len(weighted)] for index in range(request_count)]


def _make_opener() -> urllib.request.OpenerDirector:
    cookie_jar = http.cookiejar.CookieJar()
    return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cookie_jar))


def _login_if_needed(opener: urllib.request.OpenerDirector, base_url: str, username: str | None, password: str | None) -> None:
    if not username or not password:
        return
    payload = json.dumps(
        {"username": username, "password": password, "remember_me": True},
        ensure_ascii=False,
    ).encode("utf-8")
    request = urllib.request.Request(
        urllib.parse.urljoin(base_url, "/api/v1/user/login"),
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with opener.open(request, timeout=10) as response:
        if response.status >= 400:
            raise RuntimeError("Login bootstrap failed")


def _execute_request(
    opener: urllib.request.OpenerDirector,
    base_url: str,
    spec: dict,
    timeout_seconds: float,
) -> dict:
    url = urllib.parse.urljoin(base_url, spec["path"])
    payload = spec.get("payload")
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None
    request = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"} if data is not None else {},
        method=spec["method"],
    )
    started_at = time.perf_counter()
    try:
        with opener.open(request, timeout=timeout_seconds) as response:
            body = response.read().decode("utf-8")
            status = response.status
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        status = exc.code
    duration_ms = round((time.perf_counter() - started_at) * 1000, 2)
    return {
        "name": spec["name"],
        "path": spec["path"],
        "method": spec["method"],
        "status": status,
        "duration_ms": duration_ms,
        "ok": 200 <= status < 400,
        "body_excerpt": body[:200],
    }


def run_load_test(
    base_url: str,
    scenario_name: str,
    concurrency: int,
    duration_seconds: int,
    think_time_min: float,
    think_time_max: float,
    timeout_seconds: float,
    output_path: Path | None = None,
    request_count: int | None = None,
    username: str | None = None,
    password: str | None = None,
) -> dict:
    total_requests = request_count or max(concurrency, duration_seconds * max(1, concurrency))
    plan = build_request_plan(scenario_name, total_requests)

    requires_auth = any(item.get("auth_required") for item in plan)
    if requires_auth and not (username and password):
        raise ValueError("Scenario requires --username and --password for authenticated requests")

    results: list[dict] = []

    def worker(spec: dict) -> dict:
        opener = _make_opener()
        if spec.get("auth_required"):
            _login_if_needed(opener, base_url, username, password)
        if think_time_max > 0:
            time.sleep(random.uniform(think_time_min, think_time_max))
        return _execute_request(opener, base_url, spec, timeout_seconds)

    with ThreadPoolExecutor(max_workers=max(1, concurrency)) as executor:
        futures = [executor.submit(worker, spec) for spec in plan]
        for future in as_completed(futures):
            results.append(future.result())

    durations = [item["duration_ms"] for item in results]
    status_5xx = sum(1 for item in results if item["status"] >= 500)
    status_4xx = sum(1 for item in results if 400 <= item["status"] < 500)
    grouped: dict[str, list[dict]] = {}
    for item in results:
        grouped.setdefault(item["path"], []).append(item)

    summary = {
        "event_name": "load_test.completed",
        "scenario": scenario_name,
        "generated_at": iso_now(),
        "metrics": {
            "request_count": len(results),
            "request_duration_ms": {
                "p50": percentile(durations, 0.50),
                "p95": percentile(durations, 0.95),
                "max": round(max(durations), 2) if durations else 0.0,
            },
            "load_test_http_4xx_total": status_4xx,
            "load_test_http_5xx_total": status_5xx,
        },
        "paths": [
            {
                "path": path,
                "request_count": len(items),
                "p95": percentile([item["duration_ms"] for item in items], 0.95),
                "status_5xx": sum(1 for item in items if item["status"] >= 500),
            }
            for path, items in sorted(grouped.items())
        ],
    }
    if output_path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Local HTTP load-test runtime")
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--scenario", default="smoke", choices=sorted(SCENARIOS))
    parser.add_argument("--concurrency", type=int, default=4)
    parser.add_argument("--duration-seconds", type=int, default=30)
    parser.add_argument("--requests", type=int, default=None)
    parser.add_argument("--think-time-min", type=float, default=0.0)
    parser.add_argument("--think-time-max", type=float, default=0.0)
    parser.add_argument("--timeout-seconds", type=float, default=5.0)
    parser.add_argument("--username")
    parser.add_argument("--password")
    parser.add_argument("--output")
    args = parser.parse_args()

    result = run_load_test(
        base_url=args.base_url,
        scenario_name=args.scenario,
        concurrency=args.concurrency,
        duration_seconds=args.duration_seconds,
        think_time_min=args.think_time_min,
        think_time_max=args.think_time_max,
        timeout_seconds=args.timeout_seconds,
        output_path=Path(args.output) if args.output else None,
        request_count=args.requests,
        username=args.username,
        password=args.password,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
