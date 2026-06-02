#!/usr/bin/env python3
"""
scan-placeholders.py — 占位符合规性扫描（对应 04-占位符台账 三护栏）

检查内容：
  护栏 1：无裸词占位符（TODO/FIXME/HACK/PLACEHOLDER 未使用受管格式）
  护栏 2：所有 TODO[PH-xxxx] 均在 PLACEHOLDER-LEDGER.yaml 中注册
  护栏 3：LEDGER 中 open 条目在代码中仍然存在（无幽灵条目）

用法:
  python coding-instructions/scripts/scan-placeholders.py
  python coding-instructions/scripts/scan-placeholders.py --source-dirs models app services api
  python coding-instructions/scripts/scan-placeholders.py --source-dirs models  # 只扫指定目录

退出码:
  0 = 全部通过
  1 = 存在阻塞项
"""

import argparse
import pathlib
import re
import sys
from typing import Dict, List, Optional, Tuple

import yaml  # pyyaml
from _stdio import configure_stdio

_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
_LEDGER_PATH = _ROOT / "_dev" / "PLACEHOLDER-LEDGER.yaml"

# 受管格式：TODO[PH-XXXX]，四位字母数字
_MANAGED_RE = re.compile(r"TODO\[PH-([A-Za-z0-9]{4})\]")
# 裸词：TODO/FIXME/HACK/PLACEHOLDER 后面不是 [PH-
_BARE_RE = re.compile(r"\b(TODO|FIXME|HACK|PLACEHOLDER)\b(?!\[PH-)")

_DEFAULT_SOURCE_DIRS = ["models", "app", "services", "api", "src", "tests"]


# ─────────────────────────────────────────────────────────────────────────────
# 文件收集
# ─────────────────────────────────────────────────────────────────────────────

def collect_source_files(source_dirs: List[pathlib.Path]) -> List[pathlib.Path]:
    files = []
    for d in source_dirs:
        if d.exists():
            for f in d.rglob("*.py"):
                if "__pycache__" not in str(f):
                    files.append(f)
    return sorted(files)


# ─────────────────────────────────────────────────────────────────────────────
# 护栏 1：裸词扫描
# ─────────────────────────────────────────────────────────────────────────────

def check_bare_placeholders(files: List[pathlib.Path]) -> List[str]:
    """返回违规行描述列表"""
    violations = []
    for f in files:
        content = f.read_text(encoding="utf-8", errors="replace")
        for lineno, line in enumerate(content.splitlines(), 1):
            if _BARE_RE.search(line):
                rel = f.relative_to(_ROOT).as_posix()
                violations.append(f"  {rel}:{lineno}  {line.strip()[:90]}")
    return violations


# ─────────────────────────────────────────────────────────────────────────────
# 护栏 2 & 3 辅助
# ─────────────────────────────────────────────────────────────────────────────

def collect_managed_ids(files: List[pathlib.Path]) -> Dict[str, List[str]]:
    """返回 {ph_id: [file:line, ...]}"""
    found: Dict[str, List[str]] = {}
    for f in files:
        content = f.read_text(encoding="utf-8", errors="replace")
        for lineno, line in enumerate(content.splitlines(), 1):
            for m in _MANAGED_RE.finditer(line):
                ph_id = m.group(1)
                loc = f"{f.relative_to(_ROOT).as_posix()}:{lineno}"
                found.setdefault(ph_id, []).append(loc)
    return found


def load_ledger() -> Optional[dict]:
    if not _LEDGER_PATH.exists():
        return None
    try:
        data = yaml.safe_load(_LEDGER_PATH.read_text(encoding="utf-8"))
    except (yaml.YAMLError, OSError) as exc:
        print(f"\n❌ 读取 PLACEHOLDER-LEDGER.yaml 失败: {exc}")
        sys.exit(1)
    if data is None:
        return {}
    if not isinstance(data, dict):
        print("\n❌ PLACEHOLDER-LEDGER.yaml 格式错误：顶层必须是 mapping")
        sys.exit(1)
    return data


def check_unregistered(found_ids: Dict[str, List[str]], ledger: dict) -> List[Tuple[str, List[str]]]:
    registered = {
        str(e.get("id", ""))
        for e in ledger.get("entries", [])
        if isinstance(e, dict) and e.get("id") is not None
    }
    return [(id_, locs) for id_, locs in found_ids.items() if id_ not in registered]


def check_stale(found_ids: Dict[str, List[str]], ledger: dict) -> List[str]:
    stale = []
    for entry in ledger.get("entries", []):
        if not isinstance(entry, dict):
            continue
        entry_id = entry.get("id")
        if entry_id is None:
            continue
        if entry.get("status") == "open" and str(entry_id) not in found_ids:
            stale.append(str(entry_id))
    return stale


# ─────────────────────────────────────────────────────────────────────────────
# 主入口
# ─────────────────────────────────────────────────────────────────────────────

def main() -> None:
    configure_stdio()
    parser = argparse.ArgumentParser(description="占位符合规性扫描")
    parser.add_argument(
        "--source-dirs",
        nargs="+",
        default=_DEFAULT_SOURCE_DIRS,
        metavar="DIR",
        help=f"扫描目录（相对项目根，默认: {' '.join(_DEFAULT_SOURCE_DIRS)}）",
    )
    args = parser.parse_args()

    source_dirs = [_ROOT / d for d in args.source_dirs]
    files = collect_source_files(source_dirs)

    print(f"\n{'='*62}")
    print(f"  PLACEHOLDER SCAN   ({len(files)} 个源文件)")
    print(f"{'='*62}")

    has_blocker = False

    # ── 护栏 1 ────────────────────────────────────────────────
    bare = check_bare_placeholders(files)
    status1 = "❌ FAIL" if bare else "✅ PASS"
    print(f"\n[护栏 1] 裸词占位符扫描          {status1}")
    for v in bare:
        print(v)
    if bare:
        has_blocker = True

    # ── 护栏 2 & 3 ────────────────────────────────────────────
    found_ids = collect_managed_ids(files)
    ledger = load_ledger()

    if ledger is None:
        print(f"\n[护栏 2] PH-ID 注册检查           ⚠️  SKIP（PLACEHOLDER-LEDGER.yaml 不存在）")
        print(f"[护栏 3] 幽灵条目检查             ⚠️  SKIP（PLACEHOLDER-LEDGER.yaml 不存在）")
        if found_ids:
            print(f"\n  ⚠️  代码中存在 {len(found_ids)} 个 TODO[PH-*] 条目，但无 LEDGER 文件")
            print(f"      请创建 _dev/PLACEHOLDER-LEDGER.yaml 并注册这些 ID：")
            for id_, locs in sorted(found_ids.items()):
                print(f"      PH-{id_}  →  {', '.join(locs[:2])}")
    else:
        # 护栏 2
        unregistered = check_unregistered(found_ids, ledger)
        status2 = "❌ FAIL" if unregistered else "✅ PASS"
        print(f"\n[护栏 2] PH-ID 注册检查           {status2}")
        for id_, locs in unregistered:
            print(f"  PH-{id_} 未在 LEDGER 注册  →  {', '.join(locs[:2])}")
        if unregistered:
            has_blocker = True

        # 护栏 3
        stale = check_stale(found_ids, ledger)
        status3 = "❌ FAIL" if stale else "✅ PASS"
        print(f"\n[护栏 3] 幽灵条目检查             {status3}")
        for id_ in stale:
            print(f"  PH-{id_} 在 LEDGER 中为 open，但代码中已不存在（须关闭或删除）")
        if stale:
            has_blocker = True

    # ── 小结 ──────────────────────────────────────────────────
    if found_ids and not has_blocker:
        print(f"\n  受管占位符统计: {len(found_ids)} 个 PH-ID（{'无' if not ledger else '已注册'}）")

    print(f"\n{'='*62}")
    if has_blocker:
        print("  结论: ❌ 存在阻塞项 — 禁止 FREEZE，请处理后重新扫描")
        sys.exit(1)
    else:
        print("  结论: ✅ 占位符扫描通过 — 可继续 FREEZE 步骤 4 核查")
    print(f"{'='*62}\n")


if __name__ == "__main__":
    main()

