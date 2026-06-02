#!/usr/bin/env python3
"""
consensus-coverage.py — 共识编号 ↔ 测试函数覆盖检查

读取 _dev/ARCHITECTURE-CONSENSUS.md 中的共识表，提取 #N 编号，
然后交叉检查 tests/guardrails/ 中的测试函数是否覆盖了每个共识编号。

覆盖判定规则:
  测试文件中出现字符串 "#N" 或 "ARCH-N" 或函数名含 "_cN_" / "_consensus_N" 视为覆盖。

用法:
  python coding-instructions/scripts/consensus-coverage.py                # 检查所有共识
  python coding-instructions/scripts/consensus-coverage.py --strict       # 有缺口则失败
  python coding-instructions/scripts/consensus-coverage.py --list         # 仅列出共识编号

退出码: 0=全覆盖, 1=有缺口
"""

import argparse
import pathlib
import re
import sys
from typing import Optional

from _stdio import configure_stdio

_ROOT       = pathlib.Path(__file__).resolve().parent.parent.parent
_CONSENSUS_CANDIDATES = [
    _ROOT / "_dev" / "ARCHITECTURE-CONSENSUS.md",
    _ROOT / "_dev" / "共识编号表.md",
]
_TEST_DIR   = _ROOT / "tests" / "guardrails"


def resolve_consensus_file() -> pathlib.Path | None:
    for candidate in _CONSENSUS_CANDIDATES:
        if candidate.exists():
            return candidate
    return None


def parse_consensus_table(md_text: str) -> list[dict]:
    """从 ARCHITECTURE-CONSENSUS.md 提取共识条目"""
    rows = []
    header_re  = re.compile(r"^\|(.+)\|$")
    divider_re = re.compile(r"^\|[\s\-:|]+\|$")

    lines   = md_text.splitlines()
    headers = []

    for line in lines:
        line_s = line.strip()
        if not header_re.match(line_s):
            continue
        if divider_re.match(line_s):
            continue
        cells = [c.strip() for c in line_s.strip("|").split("|")]
        if not headers:
            headers = cells
            continue
        if len(cells) != len(headers):
            continue
        row = dict(zip(headers, cells))
        rows.append(row)

    return rows, headers


def extract_consensus_ids(rows: list[dict], headers: list[str]) -> list[dict]:
    """提取 #N 编号与描述"""
    # 寻找编号列
    NUM_COLS   = {"#", "#N", "编号", "ID", "共识编号", "序号", "no"}
    DESC_COLS  = {"共识内容", "内容", "描述", "description", "原则", "规则"}
    TEST_COLS  = {"护栏测试函数", "测试函数", "test_function", "guardrail_test"}

    num_col  = next((h for h in headers if h.strip() in NUM_COLS), None)
    desc_col = next((h for h in headers if h.strip() in DESC_COLS), None)
    test_col = next((h for h in headers if h.strip() in TEST_COLS), None)

    if not num_col:
        # fallback: 第一列
        num_col = headers[0] if headers else None

    results = []
    for row in rows:
        num_raw = row.get(num_col, "").strip() if num_col else ""
        if not num_raw:
            continue
        # 提取 #N 格式
        m = re.search(r"#(\d+)", num_raw)
        if not m:
            # 尝试纯数字
            m2 = re.match(r"^(\d+)$", num_raw)
            if not m2:
                continue
            n_str = m2.group(1)
        else:
            n_str = m.group(1)

        desc  = row.get(desc_col, "")[:60] if desc_col else ""
        tfunc = row.get(test_col, "")      if test_col else ""
        results.append({
            "id": int(n_str),
            "raw": f"#{n_str}",
            "desc": desc,
            "expected_func": tfunc,
        })

    return sorted(results, key=lambda x: x["id"])


def collect_test_content() -> str:
    """合并所有护栏测试文件内容"""
    if not _TEST_DIR.exists():
        return ""
    parts = []
    for f in sorted(_TEST_DIR.rglob("*.py")):
        parts.append(f"# FILE: {f.name}\n")
        parts.append(f.read_text(encoding="utf-8"))
        parts.append("\n")
    return "\n".join(parts)


def is_covered(c: dict, test_content: str) -> tuple[bool, str]:
    """检查共识 #N 是否被测试文件覆盖"""
    n    = c["id"]
    raw  = c["raw"]          # e.g. "#3"
    reasons = []

    # 1. 字面 "#N" 出现在测试文件中
    if raw in test_content or f"ARCH-{n}" in test_content:
        reasons.append(f"字面量 {raw}")

    # 2. 规范函数名 test_*_cN_* 或 test_*consensus*N*
    func_pattern = re.compile(
        rf"def\s+test_\w*_c{n}_\w*|def\s+test_\w*consensus\w*{n}\w*",
        re.IGNORECASE,
    )
    if func_pattern.search(test_content):
        reasons.append(f"函数名模式 c{n}")

    # 3. 指名函数 (来自 consensus 表中的 "护栏测试函数" 列)
    expected = c.get("expected_func", "").strip()
    if expected and expected != "-" and expected != "":
        if re.search(re.escape(expected), test_content):
            reasons.append(f"指名函数 {expected}")

    return (bool(reasons), " / ".join(reasons) if reasons else "")


def main() -> None:
    configure_stdio()
    parser = argparse.ArgumentParser(description="共识编号 ↔ 测试函数覆盖检查")
    parser.add_argument("--strict", action="store_true",
                        help="有缺口则以退出码 1 失败")
    parser.add_argument("--list",   action="store_true",
                        help="仅列出共识编号，不检查覆盖")
    args = parser.parse_args()

    print(f"\n{'='*62}")
    print(f"  CONSENSUS COVERAGE  —  共识 ↔ 测试覆盖检查")
    print(f"{'='*62}")

    consensus_file = resolve_consensus_file()
    if not consensus_file:
        print("\n  ❌ _dev/ARCHITECTURE-CONSENSUS.md / _dev/共识编号表.md 均不存在")
        sys.exit(1)

    print(f"\n  共识文件: {consensus_file.relative_to(_ROOT).as_posix()}")
    md_text         = consensus_file.read_text(encoding="utf-8")
    raw_rows, hdrs  = parse_consensus_table(md_text)

    if not raw_rows:
        print(f"\n  ⚠️  未在 ARCHITECTURE-CONSENSUS.md 中找到表格行")
        sys.exit(0)

    consensus_list = extract_consensus_ids(raw_rows, hdrs)
    print(f"\n  共识总数: {len(consensus_list)}")

    if args.list:
        print(f"\n  {'编号':8} {'描述'}")
        print(f"  {'─'*8} {'─'*50}")
        for c in consensus_list:
            print(f"  {c['raw']:8} {c['desc']}")
        print(f"\n{'='*62}\n")
        sys.exit(0)

    test_content = collect_test_content()
    if not test_content:
        print(f"\n  ⚠️  未找到测试文件 ({_TEST_DIR.relative_to(_ROOT).as_posix()})")

    # ─── 覆盖检查 ─────────────────────────────────────────────────────────
    covered_list   = []
    uncovered_list = []
    for c in consensus_list:
        ok, why = is_covered(c, test_content)
        if ok:
            covered_list.append((c, why))
        else:
            uncovered_list.append(c)

    # 打印结果
    print(f"\n  ✅ 已覆盖 ({len(covered_list)}/{len(consensus_list)})")
    for c, why in covered_list:
        print(f"     {c['raw']:8}  [via {why}]  {c['desc'][:40]}")

    if uncovered_list:
        print(f"\n  ❌ 未覆盖 ({len(uncovered_list)}/{len(consensus_list)})")
        for c in uncovered_list:
            efunc = c.get("expected_func", "")
            hint  = f" → 期望函数: {efunc}" if efunc and efunc != "-" else ""
            print(f"     {c['raw']:8}  {c['desc'][:40]}{hint}")

    coverage_pct = 100 * len(covered_list) // max(len(consensus_list), 1)
    print(f"\n  覆盖率: {coverage_pct}%")

    all_ok = len(uncovered_list) == 0
    if all_ok:
        print(f"  ✅ 全覆盖")
    elif args.strict:
        print(f"  ❌ 严格模式：覆盖缺口将导致失败")

    print(f"{'='*62}\n")
    sys.exit(0 if (all_ok or not args.strict) else 1)


if __name__ == "__main__":
    main()

