#!/usr/bin/env python3
"""
freeze-check.py — FREEZE 前自动核查（五步协议 Step 5 的机械部分）

负责核查:
  Step 2  PATH-CARD 完整性 + Activation Contract 三字段
  Step 4  占位符三护栏扫描（调用 scan-placeholders.py）
  意图拓扑  INTENT-TOPOLOGY.yaml 存在性 + 三向 Diff 辅助

LLM 仍需人工确认的部分（本脚本不做）:
  Step 1  真实入口已确认（语义判断）
  Step 3  注入/注册/挂载/订阅已完成（语义判断）
  Step 5  schema/enum/contract 一致（语义判断）
  Step 6  Activation Test 从入口跑通（需运行测试并判断语义）

用法:
  python coding-instructions/scripts/freeze-check.py
  python coding-instructions/scripts/freeze-check.py --unit P0-U3  # 指定单元（否则从 DEV-STATE 读取）

退出码:
  0 = 机械核查通过（仍需人工完成 Step 1/3/5/6）
  1 = 存在硬阻塞项，禁止 FREEZE
"""

import argparse
import pathlib
import re
import subprocess
import sys
from typing import Optional

import yaml
from _stdio import configure_stdio

_ROOT       = pathlib.Path(__file__).resolve().parent.parent.parent
_DEV_STATE  = _ROOT / "_dev" / "DEV-STATE.yaml"
_TOPOLOGY   = _ROOT / "_dev" / "INTENT-TOPOLOGY.yaml"
_SCAN_SCRIPT = pathlib.Path(__file__).parent / "scan-placeholders.py"


# ─────────────────────────────────────────────────────────────────────────────
# 工具函数
# ─────────────────────────────────────────────────────────────────────────────

def load_yaml(path: pathlib.Path) -> Optional[dict]:
    if not path.exists():
        return None
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def resolve_current_state(dev_state: dict) -> dict:
    """兼容 v2.3/v2.4 两种 DEV-STATE 结构。"""
    cs = dev_state.get("current_state", {})
    if isinstance(cs, dict) and cs:
        return {
            "phase": cs.get("phase", "P?"),
            "unit": cs.get("unit", "?"),
            "unit_status": cs.get("unit_status", "?"),
        }

    phase = dev_state.get("current_phase", "P?")
    unit = dev_state.get("current_unit", "?")
    unit_status = "?"

    phases = dev_state.get("phases", {})
    if isinstance(phases, dict):
        ph = phases.get(phase, {})
        units = ph.get("units", {}) if isinstance(ph, dict) else {}
        if isinstance(units, dict):
            unit_data = units.get(unit, {})
            if isinstance(unit_data, dict):
                unit_status = unit_data.get("status", "?")

    return {
        "phase": phase,
        "unit": unit,
        "unit_status": unit_status,
    }


def find_path_card(unit: str) -> Optional[pathlib.Path]:
    """在 _dev/ 下寻找 PATH-CARD 文件（按单元名匹配或就近）"""
    candidates = (
        # 标准命名：_dev/phases/{Px}/PATH-CARD-{Px-Uy}.md
        list(_ROOT.glob(f"_dev/phases/*/PATH-CARD-{unit}.md"))
        # 兼容历史命名（如 PATH-CARD-P0-U1-*.md）
        + list(_ROOT.glob(f"_dev/**/PATH-CARD*{unit}*.md"))
    )
    # 优先精确匹配
    for c in candidates:
        if unit.upper() in c.name.upper() or unit.upper() in str(c.parent).upper():
            return c
    return candidates[0] if candidates else None


def extract_yaml_block(text: str, section_header: str) -> Optional[dict]:
    """从 Markdown 中提取 '## <section_header>' 后的第一个 YAML 代码块"""
    pattern = re.compile(
        r"##\s+" + re.escape(section_header) + r"\s*\n```yaml\s*\n(.*?)```",
        re.DOTALL | re.IGNORECASE,
    )
    m = pattern.search(text)
    if not m:
        return None
    try:
        return yaml.safe_load(m.group(1))
    except yaml.YAMLError:
        return None


def extract_file_list(text: str, section_header: str) -> list[str]:
    """从 Markdown 中提取 '## <section_header>' 后的文件路径列表"""
    pattern = re.compile(
        r"##\s+" + re.escape(section_header) + r"\s*\n(.*?)(?=\n##|\Z)",
        re.DOTALL | re.IGNORECASE,
    )
    m = pattern.search(text)
    if not m:
        return []
    lines = m.group(1).strip().splitlines()
    files = []
    for line in lines:
        line = line.strip().lstrip("-").strip()
        if line and not line.startswith("```") and not line.startswith("#"):
            # 取第一个 token（路径），忽略注释
            token = line.split()[0].strip("`")
            if "/" in token or "." in token:  # 简单启发式：像文件路径
                files.append(token)
    return files


def has_guardrail_test(unit: str) -> bool:
    unit_token = unit.lower().replace("-", "_")
    patterns = [
        f"tests/guardrails/**/test*{unit_token}*.py",
        f"tests/guardrails/**/test*{unit_token.split('_')[-1]}*.py",
    ]
    for p in patterns:
        if list(_ROOT.glob(p)):
            return True
    return False


def has_activation_test(unit: str) -> bool:
    unit_token = unit.lower().replace("-", "_")
    patterns = [
        f"tests/activate/**/test*{unit_token}*.py",
        f"tests/activate/**/test*{unit_token.split('_')[-1]}*.py",
    ]
    for p in patterns:
        if list(_ROOT.glob(p)):
            return True
    return False


# ─────────────────────────────────────────────────────────────────────────────
# 主逻辑
# ─────────────────────────────────────────────────────────────────────────────

def main() -> None:
    configure_stdio()
    parser = argparse.ArgumentParser(description="FREEZE 前机械核查")
    parser.add_argument("--unit", help="当前单元（如 P0-U3），不填则从 DEV-STATE 读取")
    args = parser.parse_args()

    # 确定当前单元
    dev_state = load_yaml(_DEV_STATE) or {}
    cs = resolve_current_state(dev_state)
    if args.unit:
        unit = args.unit
    else:
        phase = cs.get("phase", "P?")
        u     = cs.get("unit", "?")
        # unit 字段可能已含 phase 前缀（如 "P0-U2"），也可能不含
        unit = u if u.startswith(phase) else f"{phase}-{u}"

    print(f"\n{'='*62}")
    print(f"  FREEZE CHECK  —  {unit}")
    print(f"{'='*62}")

    blockers  = []
    warnings  = []
    contract  = None  # Activation Contract，后面最终摘要用

    # ── PATH-CARD 核查 ──────────────────────────────────────────
    print(f"\n[ Step 2 ]  PATH-CARD 完整性")
    path_card_file = find_path_card(unit)

    if path_card_file is None:
        blockers.append(f"PATH-CARD-{unit}.md 不存在（五步协议 Step 2 未完成）")
        print(f"  ❌ 未找到 PATH-CARD（应创建：_dev/phases/{{Px}}/PATH-CARD-{unit}.md）")
    else:
        print(f"  ✅ {path_card_file.relative_to(_ROOT).as_posix()}")
        content = path_card_file.read_text(encoding="utf-8")

        # Activation Contract
        contract = extract_yaml_block(content, "Activation Contract")
        if contract is None:
            blockers.append("PATH-CARD 缺少 'Activation Contract' YAML 块")
            print(f"  ❌ Activation Contract 块缺失（需在 PATH-CARD 中添加 ```yaml 块）")
        else:
            required_fields = [
                "activation_entry_type",
                "minimum_activation_level",
                "forbidden_test_shortcuts",
            ]
            missing = [f for f in required_fields if f not in contract]
            if missing:
                blockers.append(f"Activation Contract 缺少字段: {missing}")
                print(f"  ❌ Activation Contract 缺少字段: {missing}")
            else:
                entry_type = contract["activation_entry_type"]
                min_level  = contract["minimum_activation_level"]
                shortcuts  = contract["forbidden_test_shortcuts"]
                print(f"  ✅ entry_type={entry_type}  min_level={min_level}")
                print(f"     forbidden_shortcuts={len(shortcuts) if isinstance(shortcuts, list) else '?'} 条")

        # Actual Touched Files
        actual_files = extract_file_list(content, "Actual Touched Files")
        if not actual_files:
            blockers.append("PATH-CARD 未填写 Actual Touched Files（FREEZE 前必须完整回填）")
            print(f"  ❌ Actual Touched Files 为空（FREEZE 前必须记录）")
        else:
            print(f"  ✅ Actual Touched Files: {len(actual_files)} 个")

        # 必须修改的既有文件检查（非空警告）
        existing_files = extract_file_list(content, "必须修改的既有文件")
        if not existing_files:
            blockers.append("PATH-CARD 未声明'必须修改的既有文件'（仅新建文件不构成 PATH）")
            print(f"  ❌ '必须修改的既有文件' 为空（只写新建文件不构成完整 PATH）")

    # ── 意图拓扑 / 三向 Diff ────────────────────────────────────
    print(f"\n[ 三向 Diff ]  INTENT-TOPOLOGY 检查")
    if not _TOPOLOGY.exists():
        warnings.append(
            "INTENT-TOPOLOGY.yaml 不存在，跳过三向 Diff（项目初始化时须创建）"
        )
        print(f"  ⚠️  INTENT-TOPOLOGY.yaml 不存在，跳过（U1 初始化阶段正常；后续阶段须补建）")
    else:
        topology = load_yaml(_TOPOLOGY)
        intent_rules = topology.get("intent_rules", {}) if topology else {}
        print(f"  ✅ INTENT-TOPOLOGY.yaml 存在（{len(intent_rules)} 条意图规则）")
        anchor_mapping = topology.get("anchor_mapping", {}) if topology else {}

        if not isinstance(anchor_mapping, dict) or not anchor_mapping:
            blockers.append("INTENT-TOPOLOGY.anchor_mapping 为空（禁止回退通配模式）")
            print("  ❌ anchor_mapping 为空（请补齐 anchor_mapping.<anchor>.files 具体文件）")

        # 尝试从 PATH-CARD 读取 change_intents
        if path_card_file and path_card_file.exists():
            card_content = path_card_file.read_text(encoding="utf-8")
            intents_block = extract_yaml_block(card_content, "change_intents") or {}
            # change_intents 可能是顶层列表而不是 dict，尝试直接解析
            intents_pattern = re.search(
                r"change_intents\s*:\s*\n((?:\s+-\s+\S+\n?)+)", card_content
            )
            if intents_pattern:
                raw = yaml.safe_load(
                    "change_intents:\n" + intents_pattern.group(1)
                ) or {}
                declared_intents = raw.get("change_intents", [])
                print(f"  📋 已声明意图: {declared_intents}")

                # 检查每个意图对应的拓扑锚点是否在 actual_files 中有覆盖
                if 'actual_files' in dir() and actual_files:
                    for intent in declared_intents:
                        rule = intent_rules.get(intent, {})
                        required = rule.get("must_touch") or rule.get("auto_impact_patterns") or []
                        for anchor_key in required:
                            mapping = anchor_mapping.get(anchor_key)
                            if isinstance(mapping, dict):
                                mapped_files = mapping.get("files", [])
                                if isinstance(mapped_files, list):
                                    concrete = mapped_files
                                elif isinstance(mapped_files, str):
                                    concrete = [mapped_files]
                                else:
                                    concrete = []
                            elif isinstance(mapping, list):
                                concrete = mapping
                            elif isinstance(mapping, str):
                                concrete = [mapping]
                            else:
                                concrete = []

                            if not concrete:
                                blockers.append(
                                    f"三向 Diff ③: 锚点 '{anchor_key}' 未映射到具体文件（意图: {intent}）"
                                )
                                print(f"  ❌ Diff③: 锚点 `{anchor_key}` 未映射具体文件（意图: {intent}）")
                                continue

                            for f in concrete:
                                if not any(f in af for af in actual_files):
                                    blockers.append(
                                        f"三向 Diff ③: '{f}' 在意图 '{intent}' 拓扑中，"
                                        f"但未在 Actual Touched Files 中（请确认是否需要修改）"
                                    )
                                    print(f"  ❌ Diff③: `{f}` 在拓扑中但未在实触文件里（意图: {intent}）")
            else:
                warnings.append("PATH-CARD 未找到 change_intents 字段，无法执行三向 Diff")
                print(f"  ⚠️  PATH-CARD 中未找到 change_intents，跳过三向 Diff")
        else:
            print(f"  ⚠️  PATH-CARD 不可读，跳过三向 Diff")

    # ── 测试目录结构门禁 ──────────────────────────────────────────
    print(f"\n[ 测试目录门禁 ]  Guardrail / Activation")
    if has_guardrail_test(unit):
        print("  ✅ Guardrail 测试已位于 tests/guardrails")
    else:
        blockers.append("缺少 tests/guardrails 下的 Guardrail 测试")
        print("  ❌ 缺少 Guardrail 测试（应放在 tests/guardrails）")

    if has_activation_test(unit):
        print("  ✅ Activation 测试已位于 tests/activate")
    else:
        blockers.append("缺少 tests/activate 下的 Activation 测试")
        print("  ❌ 缺少 Activation 测试（应放在 tests/activate）")

    # ── 占位符扫描 ──────────────────────────────────────────────
    print(f"\n[ Step 4 ]  占位符三护栏扫描")
    if not _SCAN_SCRIPT.exists():
        warnings.append("scan-placeholders.py 不存在，跳过占位符扫描")
        print(f"  ⚠️  scan-placeholders.py 不存在（scripts/ 目录问题）")
    else:
        ret = subprocess.run(
            [sys.executable, str(_SCAN_SCRIPT)],
            cwd=_ROOT,
        ).returncode
        if ret != 0:
            blockers.append("占位符扫描失败（见上方详情）")

    # ── 最终结论 ────────────────────────────────────────────────
    min_level = contract.get("minimum_activation_level", "L?") if contract else "L?"

    print(f"\n{'='*62}")
    if blockers:
        print(f"  结论: ❌ 存在 {len(blockers)} 个硬阻塞项 — 禁止 FREEZE\n")
        for b in blockers:
            print(f"    🔴 {b}")
        if warnings:
            print()
            for w in warnings:
                print(f"    🟡 {w}")
        print(f"{'='*62}\n")
        sys.exit(1)
    else:
        print(f"  结论: ✅ 机械核查通过（Step 2 / Step 4）")
        if warnings:
            print()
            for w in warnings:
                print(f"    🟡 {w}")
        print(f"""
  仍需人工确认（本脚本不覆盖）:
    Step 1:  真实入口已确认
    Step 3:  注入 / 注册 / 挂载 / 订阅已完成
    Step 5:  schema / enum / contract / event payload 一致
    Step 6:  至少 1 条 Activation Test 从入口跑通（达到 {min_level}）
        """)
    print(f"{'='*62}\n")


if __name__ == "__main__":
    main()

