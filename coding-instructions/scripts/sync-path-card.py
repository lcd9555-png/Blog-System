#!/usr/bin/env python3
"""
sync-path-card.py — 自动回填 PATH-CARD 的 Actual Touched Files

作用：
  1) 读取指定单元 PATH-CARD
  2) 收集当前工作区改动文件（staged/unstaged/untracked）
  3) 结合 change_intents -> INTENT-TOPOLOGY anchor_mapping 过滤相关文件
  4) 自动更新 `## Actual Touched Files` 段落

用法：
  python coding-instructions/scripts/sync-path-card.py --unit P1-U3
  python coding-instructions/scripts/sync-path-card.py --unit P1-U3 --dry-run

退出码：
  0 = 成功
  1 = 失败
"""

from __future__ import annotations

import argparse
import fnmatch
import pathlib
import re
import subprocess
import sys
from typing import Optional

import yaml
from _stdio import configure_stdio

_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
_DEV_STATE = _ROOT / "_dev" / "DEV-STATE.yaml"
_TOPOLOGY = _ROOT / "_dev" / "INTENT-TOPOLOGY.yaml"


def load_yaml(path: pathlib.Path) -> Optional[dict]:
    if not path.exists():
        return None
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (yaml.YAMLError, OSError) as exc:
        print(f"❌ YAML 读取失败: {path} -> {exc}")
        sys.exit(1)
    return data if isinstance(data, dict) else None


def resolve_current_unit() -> str:
    state = load_yaml(_DEV_STATE) or {}
    cs = state.get("current_state", {}) if isinstance(state, dict) else {}
    phase = cs.get("phase")
    unit = cs.get("unit")
    if isinstance(unit, str) and unit.startswith("P"):
        return unit
    if isinstance(phase, str) and isinstance(unit, str):
        return f"{phase}-{unit}"
    print("❌ 无法从 DEV-STATE 解析当前 unit，请显式传入 --unit")
    sys.exit(1)


def find_path_card(unit: str) -> pathlib.Path:
    candidates = list(_ROOT.glob(f"_dev/phases/*/PATH-CARD-{unit}.md"))
    if not candidates:
        candidates = list(_ROOT.glob(f"_dev/**/PATH-CARD*{unit}*.md"))
    if not candidates:
        print(f"❌ 未找到 PATH-CARD: {unit}")
        sys.exit(1)
    return candidates[0]


def extract_section_lines(text: str, header: str) -> list[str]:
    pattern = re.compile(
        r"##\s+" + re.escape(header) + r"\s*\n(.*?)(?=\n##|\Z)",
        re.DOTALL | re.IGNORECASE,
    )
    m = pattern.search(text)
    if not m:
        return []
    out: list[str] = []
    for line in m.group(1).splitlines():
        stripped = line.strip().lstrip("-").strip().strip("`")
        if stripped and not stripped.startswith("#") and not stripped.startswith("```"):
            out.append(stripped)
    return out


def extract_change_intents(text: str) -> list[str]:
    m = re.search(r"change_intents\s*:\s*\n((?:\s+-\s+\S+\n?)+)", text)
    if not m:
        return []
    parsed = yaml.safe_load("change_intents:\n" + m.group(1)) or {}
    intents = parsed.get("change_intents", [])
    return intents if isinstance(intents, list) else []


def parse_spec_file(text: str) -> Optional[str]:
    for line in text.splitlines():
        if "| 关联 SPEC |" in line:
            parts = [p.strip() for p in line.split("|")]
            if len(parts) >= 3:
                val = parts[2].strip("`")
                return val or None
    return None


def git_list_changed_files() -> list[str]:
    def run(args: list[str]) -> list[str]:
        ret = subprocess.run(
            args,
            cwd=_ROOT,
            capture_output=True,
            text=True,
        )
        if ret.returncode != 0:
            return []
        return [line.strip() for line in ret.stdout.splitlines() if line.strip()]

    unstaged = run(["git", "diff", "--name-only"])
    staged = run(["git", "diff", "--cached", "--name-only"])
    untracked = run(["git", "ls-files", "--others", "--exclude-standard"])

    merged = sorted({p.replace("\\", "/") for p in [*unstaged, *staged, *untracked]})
    return merged


def build_allowed_patterns(change_intents: list[str]) -> list[str]:
    topology = load_yaml(_TOPOLOGY) or {}
    rules = topology.get("intent_rules", {}) if isinstance(topology, dict) else {}
    anchors = topology.get("anchor_mapping", {}) if isinstance(topology, dict) else {}

    patterns: list[str] = []
    for intent in change_intents:
        rule = rules.get(intent, {}) if isinstance(rules, dict) else {}
        must_touch = rule.get("must_touch") or rule.get("auto_impact_patterns") or []
        if not isinstance(must_touch, list):
            continue
        for anchor_key in must_touch:
            mapping = anchors.get(anchor_key) if isinstance(anchors, dict) else None
            files: list[str] = []
            if isinstance(mapping, dict):
                mapped = mapping.get("files", [])
                if isinstance(mapped, list):
                    files = [str(x) for x in mapped]
                elif isinstance(mapped, str):
                    files = [mapped]
            elif isinstance(mapping, list):
                files = [str(x) for x in mapping]
            elif isinstance(mapping, str):
                files = [mapping]

            if files:
                patterns.extend(f.replace("\\", "/") for f in files)
            else:
                patterns.append(str(anchor_key).replace("\\", "/"))

    # 去重且保持顺序
    dedup: list[str] = []
    for p in patterns:
        if p not in dedup:
            dedup.append(p)
    return dedup


def matches_pattern(path: str, pattern: str) -> bool:
    path = path.replace("\\", "/")
    pattern = pattern.replace("\\", "/")

    if pattern.endswith("/"):
        return path.startswith(pattern)
    if "*" in pattern or "?" in pattern:
        return fnmatch.fnmatch(path, pattern)
    if path == pattern:
        return True
    return path.startswith(pattern.rstrip("/") + "/")


def materialize_from_patterns(patterns: list[str], unit_token: str) -> list[str]:
    resolved: list[str] = []
    for pattern in patterns:
        norm = pattern.replace("\\", "/")

        # 精确文件
        exact = _ROOT / norm
        if exact.exists() and exact.is_file():
            resolved.append(exact.relative_to(_ROOT).as_posix())
            continue

        # 目录模式：优先补全该 unit 相关文件
        if norm.endswith("/"):
            base_dir = _ROOT / norm.rstrip("/")
            if base_dir.exists() and base_dir.is_dir():
                resolved.append(norm)
                for f in base_dir.rglob("*"):
                    if not f.is_file() or "__pycache__" in str(f):
                        continue
                    rel = f.relative_to(_ROOT).as_posix()
                    if unit_token in rel.lower():
                        resolved.append(rel)
            continue

        # 通配模式
        if "*" in norm or "?" in norm:
            for f in _ROOT.glob(norm):
                if f.exists() and f.is_file():
                    rel = f.relative_to(_ROOT).as_posix()
                    if unit_token in rel.lower() or rel.startswith("_dev/"):
                        resolved.append(rel)

    return sorted(set(resolved))


def update_actual_touched_section(text: str, paths: list[str]) -> str:
    section_header = "## Actual Touched Files"
    section_pattern = re.compile(
        r"(##\s+Actual Touched Files\s*\n)(.*?)(?=\n##|\Z)",
        re.DOTALL | re.IGNORECASE,
    )

    lines = [f"- {p}" for p in paths]
    block = "\n".join(lines) + "\n"

    m = section_pattern.search(text)
    if m:
        return text[: m.start(2)] + block + text[m.end(2) :]

    # 缺失则追加到末尾
    suffix = "\n" if text.endswith("\n") else "\n\n"
    return text + f"{suffix}{section_header}\n\n{block}"


def main() -> None:
    configure_stdio()
    parser = argparse.ArgumentParser(description="PATH-CARD 实触文件自动回填")
    parser.add_argument("--unit", help="单元（如 P1-U3），不填则从 DEV-STATE 读取")
    parser.add_argument("--dry-run", action="store_true", help="只预览，不写回")
    args = parser.parse_args()

    unit = args.unit or resolve_current_unit()
    unit_token = unit.lower().replace("-", "_")

    path_card = find_path_card(unit)
    rel_card = path_card.relative_to(_ROOT).as_posix()
    content = path_card.read_text(encoding="utf-8")

    existing_actual = extract_section_lines(content, "Actual Touched Files")
    required_existing = extract_section_lines(content, "必须修改的既有文件")
    intents = extract_change_intents(content)
    spec_file = parse_spec_file(content)

    changed_files = git_list_changed_files()
    allowed_patterns = build_allowed_patterns(intents)
    pattern_materialized = materialize_from_patterns(allowed_patterns, unit_token)

    relevant_changed: list[str] = []
    for p in changed_files:
        if p in required_existing:
            relevant_changed.append(p)
            continue
        if unit_token in p.lower():
            relevant_changed.append(p)
            continue
        if any(matches_pattern(p, pat) for pat in allowed_patterns):
            relevant_changed.append(p)
            continue

    merged = sorted(
        {
            *[x.replace("\\", "/") for x in existing_actual],
            *[x.replace("\\", "/") for x in required_existing],
            *[x.replace("\\", "/") for x in relevant_changed],
            *pattern_materialized,
            rel_card,
            *( [spec_file.replace("\\", "/")] if spec_file else [] ),
        }
    )

    print(f"\n{'='*62}")
    print(f"  PATH-CARD SYNC   ({unit})")
    print(f"{'='*62}")
    print(f"  PATH-CARD: {rel_card}")
    print(f"  已有实触: {len(existing_actual)}")
    print(f"  Git 改动: {len(changed_files)}")
    print(f"  相关改动: {len(relevant_changed)}")
    print(f"  拓扑补全: {len(pattern_materialized)}")
    print(f"  同步后总数: {len(merged)}")

    old_set = {x.replace('\\', '/') for x in existing_actual}
    new_only = [p for p in merged if p not in old_set]
    if new_only:
        print("\n  新增条目:")
        for p in new_only:
            print(f"    + {p}")

    if args.dry_run:
        print("\n  模式: DRY-RUN（未写回文件）")
        print(f"{'='*62}\n")
        return

    new_content = update_actual_touched_section(content, merged)
    if new_content != content:
        path_card.write_text(new_content, encoding="utf-8")
        print("\n  已写回 Actual Touched Files")
    else:
        print("\n  无需更新（内容无变化）")

    print(f"{'='*62}\n")


if __name__ == "__main__":
    main()
