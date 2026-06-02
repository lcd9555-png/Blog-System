#!/usr/bin/env python3
"""
intent-query.py — 意图拓扑查询器（替代 LLM 手动查 INTENT-TOPOLOGY.yaml）

给定 change_intents，自动展开三层拓扑，输出 Cross-file Impact 候选列表。
直接可粘贴到 SPEC 的 Cross-file Impact 草表。

用法:
  python coding-instructions/scripts/intent-query.py --intents add_service add_persistent_field
  python coding-instructions/scripts/intent-query.py --list                     # 列出所有已知意图
    python coding-instructions/scripts/intent-query.py --spec _dev/phases/P0/specs/P0-U3-SPEC.md  # 从 SPEC 读意图

退出码: 0=成功, 1=失败
"""

import argparse
import pathlib
import re
import sys
from typing import Optional

import yaml
from _stdio import configure_stdio

_ROOT     = pathlib.Path(__file__).resolve().parent.parent.parent
_TOPOLOGY = _ROOT / "_dev" / "INTENT-TOPOLOGY.yaml"


def load_yaml(path: pathlib.Path) -> Optional[dict]:
    if not path.exists():
        return None
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def find_intents_in_spec(spec_path: pathlib.Path) -> list[str]:
    text = spec_path.read_text(encoding="utf-8")
    pattern = re.compile(
        r"change_intents\s*:\s*\n((?:\s+-\s+\S+\n?)+)", re.MULTILINE
    )
    m = pattern.search(text)
    if m:
        parsed = yaml.safe_load("change_intents:\n" + m.group(1)) or {}
        return parsed.get("change_intents", [])
    inline = re.search(r"change_intents\s*:\s*\[([^\]]+)\]", text)
    if inline:
        return [i.strip().strip("\"'") for i in inline.group(1).split(",")]
    return []


def expand_topology(intents: list[str], topology: dict) -> tuple[dict[str, list[str]], list[dict[str, object]], list[str]]:
    """返回 (candidates, high_risk_pairs, unresolved_anchors)"""
    rules   = topology.get("intent_rules", {})
    anchors = topology.get("anchor_mapping", {})
    raw_pairs = topology.get("high_risk_pairs", [])

    candidates: dict[str, list[str]] = {}
    unresolved: list[str] = []

    for intent in intents:
        rule = rules.get(intent, {})
        required = rule.get("must_touch") or rule.get("auto_impact_patterns") or []
        for anchor_key in required:
            mapping = anchors.get(anchor_key)
            files = []

            # v2.4: anchor_mapping.<key>.files
            if isinstance(mapping, dict):
                mapped_files = mapping.get("files", [])
                if isinstance(mapped_files, list):
                    files = mapped_files
                elif isinstance(mapped_files, str):
                    files = [mapped_files]
            # 兼容旧结构：anchor_mapping.<key> 直接是 list/str
            elif isinstance(mapping, list):
                files = mapping
            elif isinstance(mapping, str):
                files = [mapping]

            if files:
                candidates[anchor_key] = files
            else:
                unresolved.append(anchor_key)

    pairs = []
    for item in raw_pairs:
        if not isinstance(item, dict):
            continue
        # v2.4: {pair: [A, B], ...}
        pair = item.get("pair")
        if isinstance(pair, list) and len(pair) >= 2:
            pairs.append({
                "when_touch": pair[0],
                "also_check": pair[1:],
            })
            continue
        # 兼容旧结构: {when_touch, also_check}
        when_touch = item.get("when_touch")
        if when_touch:
            also_check = item.get("also_check", [])
            if isinstance(also_check, str):
                also_check = [also_check]
            pairs.append({
                "when_touch": when_touch,
                "also_check": also_check if isinstance(also_check, list) else [],
            })

    # 层三：高危文件对（不依赖 intent，全量追加提示）
    return candidates, pairs, sorted(set(unresolved))


def fmt_table(candidates: dict, pairs: list, intents: list) -> str:
    """生成可粘贴的 Markdown Impact 草表"""
    lines = [
        f"## Cross-file Impact 草表",
        f"",
        f"> 由 `intent-query.py` 从 INTENT-TOPOLOGY 展开（意图: {', '.join(intents)}）",
        f"> ‼️ 此表为最低范围，禁止缩减；可追加额外文件",
        f"",
        f"| 文件 / 模式 | 原始意图 | 来源层 | 是否必须修改 | 备注 |",
        f"|------------|---------|--------|------------|------|",
    ]

    for pattern, files in candidates.items():
        for f in files:
            lines.append(f"| `{f}` | （见意图查询）| 层二锚点 | ⬜ 待确认 | |")

    if pairs:
        lines += ["", "### ⚠️ 高危文件对（层三，发现联动时检查）", ""]
        lines.append("| 触发文件 | 需同步检查 |")
        lines.append("|---------|----------|")
        for pair in pairs:
            when  = pair.get("when_touch", "?")
            check = pair.get("also_check", [])
            check_str = ", ".join(f"`{c}`" for c in (check if isinstance(check, list) else [check]))
            lines.append(f"| `{when}` | {check_str} |")

    return "\n".join(lines)


def main() -> None:
    configure_stdio()
    parser = argparse.ArgumentParser(description="意图拓扑查询器")
    grp = parser.add_mutually_exclusive_group()
    grp.add_argument("--intents", nargs="+", metavar="INTENT",
                     help="意图列表（如: add_service add_persistent_field）")
    grp.add_argument("--spec", metavar="SPEC_FILE",
                     help="从 SPEC 文件自动读取 change_intents")
    grp.add_argument("--list", action="store_true", help="列出所有已知意图")
    parser.add_argument(
        "--allow-unmapped-anchors",
        action="store_true",
        help="允许未映射锚点回退为通配提示（默认关闭，Fail-Closed）",
    )
    args = parser.parse_args()

    topology = load_yaml(_TOPOLOGY)

    if not topology:
        print(f"❌ INTENT-TOPOLOGY.yaml 不存在（路径: {_TOPOLOGY.relative_to(_ROOT).as_posix()}）")
        print(f"   请在项目初始化阶段创建（可用: python coding-instructions/scripts/scaffold.py --what intent-topology）")
        sys.exit(1)

    rules = topology.get("intent_rules", {})

    # --list
    if args.list:
        print(f"\n{'='*54}")
        print(f"  已知意图（INTENT-TOPOLOGY.yaml）")
        print(f"{'='*54}")
        for name, rule in rules.items():
            desc     = rule.get("description", "")
            patterns = rule.get("must_touch") or rule.get("auto_impact_patterns", [])
            print(f"\n  {name}")
            print(f"    {desc}")
            for p in patterns:
                print(f"    → {p}")
        print()
        return

    # 确定意图列表
    if args.spec:
        spec_path = pathlib.Path(args.spec)
        if not spec_path.is_absolute():
            spec_path = _ROOT / spec_path
        if not spec_path.exists():
            print(f"❌ SPEC 文件不存在: {spec_path}")
            sys.exit(1)
        intents = find_intents_in_spec(spec_path)
        print(f"  从 SPEC 读取意图: {intents}")
    elif args.intents:
        intents = args.intents
    else:
        parser.print_help()
        sys.exit(0)

    if not intents:
        print("❌ 未找到任何意图，请检查 --intents 参数或 SPEC 文件中的 change_intents 字段")
        sys.exit(1)

    # 检查未知意图
    unknown = [i for i in intents if i not in rules]
    if unknown:
        print(f"⚠️  以下意图不在 TOPOLOGY 中（将跳过，不影响已知意图展开）: {unknown}")
        print(f"   已知: {list(rules.keys())}")
        intents = [i for i in intents if i in rules]

    if not intents:
        print("❌ 输入意图均不在 TOPOLOGY 已知集合内，无法展开 Cross-file Impact")
        sys.exit(1)

    candidates, pairs, unresolved = expand_topology(intents, topology)

    if unresolved and not args.allow_unmapped_anchors:
        print(f"\n{'='*62}")
        print("  INTENT QUERY  —  ❌ FAIL-CLOSED")
        print(f"{'='*62}")
        print("\n  以下锚点未在 anchor_mapping 中解析到具体 files：")
        for anchor in unresolved:
            print(f"    - {anchor}")
        print("\n  处理建议：")
        print("    1) 在 _dev/INTENT-TOPOLOGY.yaml -> anchor_mapping.<anchor>.files 补全真实文件")
        print("    2) 重新运行 intent-query.py")
        print("    3) 如仅需临时预览，可加 --allow-unmapped-anchors")
        print()
        sys.exit(1)

    print(f"\n{'='*62}")
    print(f"  INTENT QUERY  —  意图: {', '.join(intents)}")
    print(f"{'='*62}")

    if not candidates:
        print(f"\n  ⚠️  拓扑展开结果为空（意图规则中无 must_touch / auto_impact_patterns）")
    else:
        total = sum(len(v) for v in candidates.values())
        print(f"\n  展开结果: {total} 个候选文件")
        for pattern, files in candidates.items():
            for f in files:
                print(f"    → {f}")

    if pairs:
        print(f"\n  高危文件对（{len(pairs)} 条）:")
        for pair in pairs:
            print(f"    触碰 {pair.get('when_touch')} 时检查: {pair.get('also_check')}")

    print(f"\n{'─'*62}")
    print(f"  粘贴以下内容到 SPEC 的 Cross-file Impact 草表：")
    print(f"{'─'*62}\n")
    print(fmt_table(candidates, pairs, intents))
    print()


if __name__ == "__main__":
    main()

