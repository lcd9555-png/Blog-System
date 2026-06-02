#!/usr/bin/env python3
"""
build-manifest-append.py — FREEZE 后追加 BUILD-MANIFEST 条目

从 SPEC 文件的接口签名部分提取函数签名，格式化后追加到
_dev/BUILD-MANIFEST.md。防止 FREEZE 后人工漏写 manifest。

用法:
  python coding-instructions/scripts/build-manifest-append.py --unit P0-U1
  python coding-instructions/scripts/build-manifest-append.py --unit P0-U1 --dry-run

退出码: 0=成功, 1=失败
"""

import argparse
import datetime
import pathlib
import re
import sys
from typing import Optional

import yaml
from _stdio import configure_stdio

_ROOT          = pathlib.Path(__file__).resolve().parent.parent.parent
_DEV_STATE     = _ROOT / "_dev" / "DEV-STATE.yaml"
_MANIFEST_FILE = _ROOT / "_dev" / "BUILD-MANIFEST.md"


def load_yaml(path: pathlib.Path) -> Optional[dict]:
    if not path.exists():
        return None
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def today_date() -> str:
    return datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%d")


def find_spec(unit_id: str) -> Optional[pathlib.Path]:
    """查找 SPEC 文件，按优先级：精确匹配 unit ID > 最新"""
    search_roots = list((_ROOT / "_dev").glob("phases/*/specs")) + [_ROOT / "_dev" / "SPEC"]
    patterns = (
        f"{unit_id}-SPEC.md",
        f"{unit_id}.spec.md",
        f"*{unit_id}*SPEC*.md",
        f"*{unit_id}*.spec.md",
        f"*{unit_id}*.md",
    )

    for parent in search_roots:
        if not parent.exists():
            continue
        for pat in patterns:
            candidates = sorted(
                [p for p in parent.glob(pat) if p.is_file()],
                key=lambda p: p.stat().st_mtime,
                reverse=True,
            )
            if candidates:
                return candidates[0]

    # 兜底：仅在 specs 目录内按单元名模糊匹配，避免扫到无关文档
    fallback = sorted(
        [p for p in _ROOT.glob(f"_dev/**/specs/*{unit_id}*.md") if p.is_file()],
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    if fallback:
        return fallback[0]
    return None


def extract_interface_section(spec_text: str) -> str:
    """提取 SPEC 中 ## ② 接口签名 或 ## Interface 部分"""
    # 匹配从 ②/2. 开头的接口签名段落
    patterns = [
        r"(?m)^#{1,3}\s*[②2][\.\s]*接口签名.*?(?=^#{1,3}\s*[③3])",
        r"(?m)^#{1,3}\s*Interface.*?(?=^#{1,3})",
        r"(?m)^#{1,3}\s*API.*?(?=^#{1,3})",
    ]
    for pat in patterns:
        m = re.search(pat, spec_text, re.DOTALL)
        if m:
            return m.group(0).strip()
    return ""


def extract_functions(section: str) -> list[dict]:
    """从接口签名段落提取函数信息"""
    funcs = []

    # Python 函数签名：def xxx(...) -> ...:
    py_func_re = re.compile(
        r"(?m)^[ \t]*(?:async\s+)?def\s+(\w+)\s*\(([^)]*)\)\s*(?:->\s*([^\n:]+))?",
    )
    for m in py_func_re.finditer(section):
        name    = m.group(1)
        params  = m.group(2).strip()
        ret     = (m.group(3) or "None").strip().rstrip(":")
        funcs.append({
            "type": "function",
            "name": name,
            "signature": f"def {name}({params}) -> {ret}",
        })

    # class 定义
    class_re = re.compile(r"(?m)^[ \t]*class\s+(\w+)\s*(?:\([^)]*\))?")
    for m in class_re.finditer(section):
        funcs.append({
            "type": "class",
            "name": m.group(1),
            "signature": m.group(0).strip().rstrip(":"),
        })

    return funcs


def get_unit_info(dev_state: dict, unit_id: str) -> dict:
    """从 DEV-STATE 获取 unit 元信息"""
    completed = dev_state.get("completed_units", [])
    if isinstance(completed, list):
        for item in completed:
            if isinstance(item, dict) and item.get("unit") == unit_id:
                return {
                    "phase": item.get("phase", "?"),
                    "name": item.get("name", unit_id),
                    "status": "frozen",
                    "frozen_files": item.get("impl_files", []) + item.get("test_files", []),
                }

    cs = dev_state.get("current_state", {})
    if isinstance(cs, dict) and cs.get("unit") == unit_id:
        return {
            "phase": cs.get("phase", "?"),
            "name": unit_id,
            "status": cs.get("unit_status", "?"),
            "frozen_files": dev_state.get("frozen_files", []),
        }

    phases = dev_state.get("phases", {})
    for ph_id, ph_data in phases.items():
        units = ph_data.get("units", {}) if isinstance(ph_data, dict) else {}
        if unit_id in units:
            u = units[unit_id]
            return {
                "phase": ph_id,
                "name": u.get("name", unit_id),
                "status": u.get("status", "?"),
                "frozen_files": u.get("frozen_files", []),
            }
    return {"phase": "?", "name": unit_id, "status": "?", "frozen_files": []}


def format_manifest_entry(
    unit_id: str,
    unit_info: dict,
    funcs: list[dict],
    spec_path: Optional[pathlib.Path],
) -> str:
    """生成 BUILD-MANIFEST 追加内容"""
    lines = [
        "",
        f"## {unit_id} — {unit_info['name']}",
        "",
        f"| 字段 | 值 |",
        f"|------|-----|",
        f"| unit | `{unit_id}` |",
        f"| phase | `{unit_info['phase']}` |",
        f"| status | `{unit_info['status']}` |",
        f"| freeze_date | `{today_date()}` |",
        f"| spec_file | `{spec_path.relative_to(_ROOT).as_posix() if spec_path else 'N/A'}` |",
        "",
    ]

    frozen = unit_info.get("frozen_files", [])
    if frozen:
        lines.append("### 冻结文件")
        lines.append("")
        for f in frozen:
            lines.append(f"- `{f}`")
        lines.append("")

    if funcs:
        lines.append("### 接口签名")
        lines.append("")
        for fn in funcs:
            icon = "🔷" if fn["type"] == "class" else "🔹"
            lines.append(f"{icon} `{fn['signature']}`")
        lines.append("")

    lines.append("---")
    return "\n".join(lines)


def ensure_manifest_header() -> None:
    """如果 BUILD-MANIFEST 不存在，创建头部"""
    if not _MANIFEST_FILE.exists():
        _MANIFEST_FILE.parent.mkdir(parents=True, exist_ok=True)
        _MANIFEST_FILE.write_text(
            "# BUILD-MANIFEST\n\n"
            "> 此文件由 build-manifest-append.py 自动维护，记录每个冻结单元的接口签名。\n\n",
            encoding="utf-8",
        )
        print(f"  📄 创建 {_MANIFEST_FILE.relative_to(_ROOT).as_posix()}")


def unit_already_in_manifest(unit_id: str) -> bool:
    if not _MANIFEST_FILE.exists():
        return False
    text = _MANIFEST_FILE.read_text(encoding="utf-8")
    return bool(re.search(rf"(?m)^##\s+{re.escape(unit_id)}\b", text))


def main() -> None:
    configure_stdio()
    parser = argparse.ArgumentParser(description="FREEZE 后追加 BUILD-MANIFEST 条目")
    parser.add_argument("--unit", required=True,
                        help="原子单元 ID（如 P0-U1）")
    parser.add_argument("--dry-run", action="store_true",
                        help="只打印，不写文件")
    parser.add_argument("--force", action="store_true",
                        help="即使已存在也追加（不去重）")
    args = parser.parse_args()

    unit_id = args.unit.strip()

    print(f"\n{'='*62}")
    print(f"  BUILD-MANIFEST APPEND  —  {unit_id}")
    print(f"{'='*62}")

    dev_state = load_yaml(_DEV_STATE)
    if not dev_state:
        print(f"  ❌ DEV-STATE.yaml 不存在")
        sys.exit(1)

    if not args.force and unit_already_in_manifest(unit_id):
        print(f"\n  ⚠️  {unit_id} 已在 BUILD-MANIFEST 中（用 --force 强制追加）")
        sys.exit(0)

    unit_info = get_unit_info(dev_state, unit_id)
    print(f"  Phase : {unit_info['phase']}")
    print(f"  Name  : {unit_info['name']}")
    print(f"  Status: {unit_info['status']}")

    spec_path = find_spec(unit_id)
    if spec_path:
        print(f"  SPEC  : {spec_path.relative_to(_ROOT).as_posix()}")
        try:
            spec_text = spec_path.read_text(encoding="utf-8")
            section   = extract_interface_section(spec_text)
            funcs     = extract_functions(section)
            print(f"  函数签名: {len(funcs)} 个")
        except (OSError, IOError, UnicodeDecodeError) as exc:
            print(f"  ⚠️  读取 SPEC 失败，跳过函数提取: {exc}")
            funcs = []
    else:
        print(f"  SPEC  : 未找到")
        funcs = []

    entry = format_manifest_entry(unit_id, unit_info, funcs, spec_path)

    if args.dry_run:
        print(f"\n{'─'*62}")
        print(f"  [DRY RUN] 将追加到 {_MANIFEST_FILE.relative_to(_ROOT).as_posix()}:")
        print(f"{'─'*62}\n")
        print(entry)
    else:
        try:
            ensure_manifest_header()
            with _MANIFEST_FILE.open("a", encoding="utf-8") as f:
                f.write(entry + "\n")
            print(f"\n  ✅ 已追加到 {_MANIFEST_FILE.relative_to(_ROOT).as_posix()}")
        except (OSError, IOError, PermissionError) as exc:
            print(f"\n  ❌ 写入 BUILD-MANIFEST 失败: {exc}")
            sys.exit(1)

    print(f"{'='*62}\n")


if __name__ == "__main__":
    main()

