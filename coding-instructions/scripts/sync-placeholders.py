#!/usr/bin/env python3
"""
sync-placeholders.py — 受管占位符台账自动同步器

作用：
  1) 扫描源码中的 TODO[PH-xxxx]
  2) 将未注册 PH-ID 增量写入 _dev/PLACEHOLDER-LEDGER.yaml
  3) 可选：关闭代码中已不存在的 open 条目

用法：
  python coding-instructions/scripts/sync-placeholders.py
  python coding-instructions/scripts/sync-placeholders.py --dry-run
  python coding-instructions/scripts/sync-placeholders.py --close-missing
  python coding-instructions/scripts/sync-placeholders.py --source-dirs src tests

退出码：
  0 = 执行成功
  1 = 输入或文件结构错误
"""

from __future__ import annotations

import argparse
import datetime
import pathlib
import re
import sys
from typing import Dict, List, Optional, Tuple

import yaml
from _stdio import configure_stdio

_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
_LEDGER_PATH = _ROOT / "_dev" / "PLACEHOLDER-LEDGER.yaml"

_MANAGED_RE = re.compile(r"TODO\[PH-([A-Za-z0-9]{4})\]")
_DEFAULT_SOURCE_DIRS = ["models", "app", "services", "api", "src", "tests"]


def today() -> str:
    return datetime.date.today().isoformat()


def now_utc() -> str:
    return datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def collect_source_files(source_dirs: List[pathlib.Path]) -> List[pathlib.Path]:
    files: List[pathlib.Path] = []
    for d in source_dirs:
        if d.exists():
            for f in d.rglob("*.py"):
                if "__pycache__" not in str(f):
                    files.append(f)
    return sorted(files)


# 匹配 docstring 首行形如 """P1-U3: ..." 或注释 # P2-U1
_PHASE_CONTENT_RE = re.compile(r"\bP(\d+)-U(\d+)\b")


def infer_phase_from_path(rel_path: str) -> str:
    # 优先：文件名形态 test_p0_u1_wiring.py
    m = re.search(r"p(\d+)_u(\d+)", rel_path.lower())
    if m:
        return f"P{int(m.group(1))}-U{int(m.group(2))}"
    return "UNKNOWN"


def infer_phase_from_content(content: str) -> str:
    """
    从文件内容前 5 行推断 phase。
    识别模式：模块 docstring 或注释行含 P1-U3 形式标记。
    例如: triple-quote P1-U3: MCPConnector ... -> P1-U3
    """
    for line in content.splitlines()[:5]:
        m = _PHASE_CONTENT_RE.search(line)
        if m:
            return f"P{int(m.group(1))}-U{int(m.group(2))}"
    return "UNKNOWN"


def extract_description(line: str, match_end: int) -> str:
    tail = line[match_end:].strip()
    tail = tail.lstrip(":-# \t")
    return tail or "auto-synced placeholder"


def collect_managed_entries(files: List[pathlib.Path]) -> Dict[str, Dict[str, object]]:
    """
    返回：
      {
        "0101": {
          "file": "tests/activate/x.py",
          "line": 34,
          "description": "...",
          "occurrences": ["tests/activate/x.py:34", ...]
        }
      }
    """
    found: Dict[str, Dict[str, object]] = {}
    for f in files:
        rel = f.relative_to(_ROOT).as_posix()
        content = f.read_text(encoding="utf-8", errors="replace")
        # phase 推断：先试路径，不行再扫内容前 5 行
        path_phase = infer_phase_from_path(rel)
        content_phase = infer_phase_from_content(content) if path_phase == "UNKNOWN" else path_phase
        for lineno, line in enumerate(content.splitlines(), 1):
            for m in _MANAGED_RE.finditer(line):
                ph_id = m.group(1)
                loc = f"{rel}:{lineno}"
                if ph_id not in found:
                    found[ph_id] = {
                        "file": rel,
                        "line": lineno,
                        "description": extract_description(line, m.end()),
                        "occurrences": [loc],
                        "_phase": content_phase,
                    }
                else:
                    occ = found[ph_id]["occurrences"]
                    assert isinstance(occ, list)
                    occ.append(loc)
    return found


def load_or_init_ledger() -> dict:
    if _LEDGER_PATH.exists():
        try:
            data = yaml.safe_load(_LEDGER_PATH.read_text(encoding="utf-8")) or {}
        except (yaml.YAMLError, OSError) as exc:
            print(f"❌ 无法读取 PLACEHOLDER-LEDGER.yaml: {exc}")
            sys.exit(1)
        if not isinstance(data, dict):
            print("❌ PLACEHOLDER-LEDGER.yaml 结构错误：顶层必须是 mapping")
            sys.exit(1)
        data.setdefault("version", "v2.4")
        data.setdefault("entries", [])
        if not isinstance(data["entries"], list):
            print("❌ PLACEHOLDER-LEDGER.yaml 结构错误：entries 必须是 list")
            sys.exit(1)
        return data

    return {
        "version": "v2.4",
        "last_scan": now_utc(),
        "entries": [],
    }


def normalize_entry_id(entry: dict) -> str:
    return str(entry.get("id", "")).upper().replace("PH-", "")


def build_new_entry(ph_id: str, record: Dict[str, object]) -> dict:
    file_path = str(record["file"])
    # 优先使用采集时已计算好的 _phase（含内容兜底），否则回退到路径推断
    phase = str(record.get("_phase") or infer_phase_from_path(file_path))
    return {
        "id": ph_id,
        "status": "open",
        "phase": phase,
        "file": file_path,
        "line": int(record["line"]),
        "description": str(record["description"]),
        "created_at": today(),
        "closed_at": None,
        "resolution": None,
    }


def sort_entries(entries: List[dict]) -> List[dict]:
    return sorted(entries, key=lambda e: str(e.get("id", "")))


def sync_entries(
    ledger: dict,
    found: Dict[str, Dict[str, object]],
    close_missing: bool,
) -> Tuple[List[str], List[str]]:
    entries: List[dict] = list(ledger.get("entries", []))
    by_id: Dict[str, dict] = {normalize_entry_id(e): e for e in entries if isinstance(e, dict)}

    added: List[str] = []
    for ph_id, record in sorted(found.items()):
        if ph_id not in by_id:
            new_entry = build_new_entry(ph_id, record)
            entries.append(new_entry)
            by_id[ph_id] = new_entry
            added.append(ph_id)

    closed: List[str] = []
    if close_missing:
        for ph_id, entry in by_id.items():
            if ph_id not in found and entry.get("status") == "open":
                entry["status"] = "closed"
                entry["closed_at"] = today()
                if not entry.get("resolution"):
                    entry["resolution"] = "auto-closed by sync-placeholders.py"
                closed.append(ph_id)

    ledger["entries"] = sort_entries(entries)
    ledger["last_scan"] = now_utc()
    return added, sorted(closed)


def write_ledger(ledger: dict) -> None:
    try:
        _LEDGER_PATH.write_text(
            yaml.dump(ledger, allow_unicode=True, default_flow_style=False, sort_keys=False),
            encoding="utf-8",
        )
    except OSError as exc:
        print(f"❌ 写入 PLACEHOLDER-LEDGER.yaml 失败: {exc}")
        sys.exit(1)


def main() -> None:
    configure_stdio()
    parser = argparse.ArgumentParser(description="占位符台账自动同步")
    parser.add_argument(
        "--source-dirs",
        nargs="+",
        default=_DEFAULT_SOURCE_DIRS,
        metavar="DIR",
        help=f"扫描目录（相对项目根，默认: {' '.join(_DEFAULT_SOURCE_DIRS)}）",
    )
    parser.add_argument("--dry-run", action="store_true", help="只预览变更，不写回 ledger")
    parser.add_argument(
        "--close-missing",
        action="store_true",
        help="将代码中已不存在的 open 条目标记为 closed",
    )
    args = parser.parse_args()

    source_dirs = [_ROOT / d for d in args.source_dirs]
    files = collect_source_files(source_dirs)
    found = collect_managed_entries(files)

    ledger = load_or_init_ledger()
    added, closed = sync_entries(ledger, found, close_missing=args.close_missing)

    print(f"\n{'='*62}")
    print(f"  PLACEHOLDER SYNC   ({len(files)} 个源文件)")
    print(f"{'='*62}")
    print(f"  发现 PH-ID: {len(found)}")
    print(f"  新增登记:   {len(added)}")
    print(f"  关闭条目:   {len(closed)}")

    if added:
        print("\n  新增列表:")
        for ph_id in added:
            rec = found[ph_id]
            print(f"    PH-{ph_id} -> {rec['file']}:{rec['line']}")

    if closed:
        print("\n  关闭列表:")
        for ph_id in closed:
            print(f"    PH-{ph_id}")

    if args.dry_run:
        print("\n  模式: DRY-RUN（未写回文件）")
    else:
        write_ledger(ledger)
        print(f"\n  已写回: {_LEDGER_PATH.relative_to(_ROOT).as_posix()}")

    print(f"{'='*62}\n")


if __name__ == "__main__":
    main()
