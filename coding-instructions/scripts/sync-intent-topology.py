#!/usr/bin/env python3
"""
sync-intent-topology.py — 自动补全 INTENT-TOPOLOGY 的 anchor_mapping

作用：
  1) 扫描 intent_rules 中声明的锚点
  2) 对 anchor_mapping 中缺失/空映射的锚点自动补候选 files
  3) 保留已有人工映射（默认不覆盖）

用法：
  python coding-instructions/scripts/sync-intent-topology.py
  python coding-instructions/scripts/sync-intent-topology.py --dry-run
  python coding-instructions/scripts/sync-intent-topology.py --force-rebuild

退出码：
  0 = 成功
  1 = 失败
"""

from __future__ import annotations

import argparse
import datetime
import pathlib
import re
import sys
from typing import Dict, List

import yaml
from _stdio import configure_stdio

_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
_TOPOLOGY = _ROOT / "_dev" / "INTENT-TOPOLOGY.yaml"


def now_utc() -> str:
    return datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_topology() -> dict:
    if not _TOPOLOGY.exists():
        print("❌ INTENT-TOPOLOGY.yaml 不存在，请先运行 scaffold.py --what intent-topology")
        sys.exit(1)
    try:
        data = yaml.safe_load(_TOPOLOGY.read_text(encoding="utf-8")) or {}
    except (yaml.YAMLError, OSError) as exc:
        print(f"❌ 读取 INTENT-TOPOLOGY.yaml 失败: {exc}")
        sys.exit(1)
    if not isinstance(data, dict):
        print("❌ INTENT-TOPOLOGY.yaml 格式错误：顶层必须是 mapping")
        sys.exit(1)
    data.setdefault("intent_rules", {})
    data.setdefault("anchor_mapping", {})
    data.setdefault("high_risk_pairs", [])
    return data


def collect_anchor_keys(topology: dict) -> List[str]:
    rules = topology.get("intent_rules", {})
    if not isinstance(rules, dict):
        return []

    anchors: List[str] = []
    for rule in rules.values():
        if not isinstance(rule, dict):
            continue
        patterns = rule.get("must_touch") or rule.get("auto_impact_patterns") or []
        if not isinstance(patterns, list):
            continue
        for p in patterns:
            if isinstance(p, str) and p not in anchors:
                anchors.append(p)
    return anchors


def find_existing_dirs_by_name(name: str) -> List[str]:
    matches: List[str] = []

    # 优先 src/ 与 tests/ 下的目录
    preferred = [
        _ROOT / "src" / name,
        _ROOT / "tests" / name,
        _ROOT / name,
    ]
    for p in preferred:
        if p.exists() and p.is_dir():
            matches.append(p.relative_to(_ROOT).as_posix() + "/")

    # 兜底：全仓检索同名目录（跳过 .git 和 __pycache__）
    for p in _ROOT.rglob(name):
        s = p.as_posix()
        if "/.git/" in s or "__pycache__" in s:
            continue
        if p.exists() and p.is_dir():
            rel = p.relative_to(_ROOT).as_posix() + "/"
            if rel not in matches:
                matches.append(rel)

    return matches


def find_app_main_candidates() -> List[str]:
    candidates = [
        "src/api/app.py",
        "src/app/main.py",
        "app/main.py",
        "app.py",
    ]
    found: List[str] = []
    for item in candidates:
        p = _ROOT / item
        if p.exists() and p.is_file():
            found.append(item)

    # 兜底: main.py / app.py
    for p in _ROOT.rglob("main.py"):
        rel = p.relative_to(_ROOT).as_posix()
        if rel.startswith(("src/", "app/")) and rel not in found:
            found.append(rel)
    for p in _ROOT.rglob("app.py"):
        rel = p.relative_to(_ROOT).as_posix()
        if rel.startswith(("src/", "app/")) and rel not in found:
            found.append(rel)

    return found


def infer_candidates_for_anchor(anchor: str) -> List[str]:
    # 特例先处理
    if anchor == "app/main.*":
        return find_app_main_candidates() or ["src/api/app.py"]

    if anchor == "app/event_bus.*":
        if (_ROOT / "src/events").exists():
            return ["src/events/"]
        return ["src/services/"] if (_ROOT / "src/services").exists() else []

    # tests/integration 在本仓可能由 tests/activate 代理
    if anchor == "tests/integration/**":
        if (_ROOT / "tests/integration").exists():
            return ["tests/integration/"]
        if (_ROOT / "tests/activate").exists():
            return ["tests/activate/"]
        return ["tests/"] if (_ROOT / "tests").exists() else []

    # 通用规则: foo/** -> src/foo/ | tests/foo/ | foo/
    m = re.match(r"^([A-Za-z0-9_-]+)/\*\*$", anchor)
    if m:
        name = m.group(1)
        dirs = find_existing_dirs_by_name(name)
        if dirs:
            return dirs

        # 语义兜底
        if name == "routers" and (_ROOT / "src/services").exists():
            return ["src/services/"]
        if name == "schemas" and (_ROOT / "src/events").exists():
            return ["src/events/"]
        if name == "subscribers" and (_ROOT / "src/services").exists():
            return ["src/services/"]
        if name in {"components", "pages", "store"} and (_ROOT / "tests/activate").exists():
            return ["tests/activate/"]

    return []


def normalize_files(files: List[str]) -> List[str]:
    out: List[str] = []
    for f in files:
        norm = f.replace("\\", "/")
        if norm not in out:
            out.append(norm)
    return out


def sync_anchor_mapping(topology: dict, force_rebuild: bool) -> tuple[List[str], List[str]]:
    anchors = collect_anchor_keys(topology)
    mapping = topology.get("anchor_mapping", {})
    if not isinstance(mapping, dict):
        mapping = {}

    updated: List[str] = []
    unresolved: List[str] = []

    for anchor in anchors:
        existing = mapping.get(anchor)
        has_existing = False

        if isinstance(existing, dict):
            files = existing.get("files", [])
            has_existing = isinstance(files, list) and len(files) > 0
        elif isinstance(existing, list):
            has_existing = len(existing) > 0
        elif isinstance(existing, str):
            has_existing = len(existing.strip()) > 0

        if has_existing and not force_rebuild:
            continue

        candidates = normalize_files(infer_candidates_for_anchor(anchor))
        if candidates:
            mapping[anchor] = {"files": candidates}
            updated.append(anchor)
        else:
            # 保持显式空映射，便于 fail-closed 可见
            mapping[anchor] = {"files": []}
            unresolved.append(anchor)

    topology["anchor_mapping"] = mapping
    return updated, unresolved


def write_topology(topology: dict) -> None:
    topology["last_sync"] = now_utc()
    try:
        _TOPOLOGY.write_text(
            yaml.dump(topology, allow_unicode=True, default_flow_style=False, sort_keys=False),
            encoding="utf-8",
        )
    except OSError as exc:
        print(f"❌ 写入 INTENT-TOPOLOGY.yaml 失败: {exc}")
        sys.exit(1)


def main() -> None:
    configure_stdio()
    parser = argparse.ArgumentParser(description="INTENT-TOPOLOGY 锚点映射自动同步")
    parser.add_argument("--dry-run", action="store_true", help="只预览变更，不写回")
    parser.add_argument("--force-rebuild", action="store_true", help="覆盖已有映射并重建")
    args = parser.parse_args()

    topology = load_topology()
    updated, unresolved = sync_anchor_mapping(topology, force_rebuild=args.force_rebuild)

    print(f"\n{'='*62}")
    print("  INTENT TOPOLOGY SYNC")
    print(f"{'='*62}")
    print(f"  更新锚点: {len(updated)}")
    print(f"  未解析锚点: {len(unresolved)}")

    if updated:
        print("\n  已更新:")
        for a in updated:
            files = topology.get("anchor_mapping", {}).get(a, {}).get("files", [])
            print(f"    {a} -> {files}")

    if unresolved:
        print("\n  未解析（需人工补充 files）:")
        for a in unresolved:
            print(f"    {a}")

    if args.dry_run:
        print("\n  模式: DRY-RUN（未写回文件）")
    else:
        write_topology(topology)
        print("\n  已写回: _dev/INTENT-TOPOLOGY.yaml")

    print(f"{'='*62}\n")


if __name__ == "__main__":
    main()
