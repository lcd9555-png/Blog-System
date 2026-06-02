#!/usr/bin/env python3
"""
spec-check.py — SPEC 文件完整性验证（对应 01-开发协议 Step 1 七项必须）

检查内容:
  ① 元数据块（unit / change_intents 字段）
  ② 接口签名章节（类名 + 方法）
  ③ 禁止清单（What NOT to do）
  ④ 反例代码（至少一个 ```python 块）
  ⑤ 盘点表行登记（功能点引用）
  ⑥ change_intents 字段非空，且值在 INTENT-TOPOLOGY 已知意图内
  ⑦ Cross-file Impact 草表

用法:
    python coding-instructions/scripts/spec-check.py _dev/phases/P0/specs/P0-U3-SPEC.md
  python coding-instructions/scripts/spec-check.py --latest            # 自动找最新 SPEC 文件

退出码: 0=通过, 1=有阻塞项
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

# 关键 section 关键词（大小写不敏感，Markdown 标题或字段名）
_SECTION_PATTERNS = {
    "接口签名":    [r"##.*接口", r"##.*interface", r"##.*签名", r"class\s+\w+", r"def\s+\w+"],
    "禁止清单":    [r"##.*禁止", r"##.*what.?not", r"##.*not.?to.?do", r"##.*forbidden"],
    "反例代码":    [r"```python"],
    "盘点表登记":  [r"##.*盘点", r"##.*coverage", r"fc-\d+", r"功能点"],
    "Cross-file":  [r"##.*cross.?file", r"##.*跨文件", r"change_intents", r"impact"],
}


def load_yaml(path: pathlib.Path) -> Optional[dict]:
    if not path.exists():
        return None
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def extract_frontmatter(text: str) -> tuple[dict, str]:
    """分离 YAML frontmatter 和正文"""
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) >= 3:
            try:
                fm = yaml.safe_load(parts[1]) or {}
                return fm, parts[2]
            except yaml.YAMLError:
                pass
    return {}, text


def find_change_intents(text: str) -> list[str]:
    """从正文中提取 change_intents 列表"""
    pattern = re.compile(
        r"change_intents\s*:\s*\n((?:\s+-\s+\S+\n?)+)", re.MULTILINE
    )
    m = pattern.search(text)
    if not m:
        # 尝试内联格式
        inline = re.search(r"change_intents\s*:\s*\[([^\]]+)\]", text)
        if inline:
            return [i.strip().strip("\"'") for i in inline.group(1).split(",")]
        return []
    parsed = yaml.safe_load("change_intents:\n" + m.group(1)) or {}
    return parsed.get("change_intents", [])


def get_known_intents() -> list[str]:
    topology = load_yaml(_TOPOLOGY)
    if not topology:
        return []
    return list(topology.get("intent_rules", {}).keys())


def find_latest_spec() -> Optional[pathlib.Path]:
    candidates = []
    for pattern in (
        "_dev/**/specs/*-SPEC.md",
        "_dev/**/specs/*.spec.md",
        "_dev/**/specs/*SPEC*.md",
    ):
        candidates.extend(_ROOT.glob(pattern))
    specs = sorted(
        {p.resolve() for p in candidates if p.is_file()},
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    return specs[0] if specs else None


def check_spec(spec_path: pathlib.Path) -> bool:
    """返回 True 表示全通过"""
    text = spec_path.read_text(encoding="utf-8")
    fm, body = extract_frontmatter(text)
    full_text = text  # 检查 frontmatter 也用全文
    lower = full_text.lower()

    print(f"\n{'='*62}")
    print(f"  SPEC CHECK  —  {spec_path.relative_to(_ROOT).as_posix()}")
    print(f"{'='*62}")

    blockers = []

    # ① 元数据
    print(f"\n[①] 元数据块")
    unit_val = fm.get("unit") or re.search(r"\bunit\s*:\s*(\S+)", full_text)
    if unit_val:
        print(f"  ✅ unit: {unit_val if isinstance(unit_val, str) else unit_val.group(1)}")
    else:
        print(f"  ❌ 缺少 unit 字段")
        blockers.append("缺少 unit 元数据字段")

    # ② 接口签名
    print(f"\n[②] 接口签名")
    sig_found = any(
        re.search(p, full_text, re.IGNORECASE)
        for p in _SECTION_PATTERNS["接口签名"]
    )
    # 至少需要有类定义或方法签名（宽松：有 section 标题也算）
    has_sig_section = bool(re.search(r"##.*(?:接口|签名|interface|class|method)", full_text, re.IGNORECASE))
    has_class_or_def = bool(re.search(r"(?:class|def)\s+\w+", full_text))
    if has_sig_section or has_class_or_def:
        print(f"  ✅ 接口签名 section 或代码定义存在")
    else:
        print(f"  ❌ 未找到接口签名（需要 '## 接口' 标题或 class/def 定义）")
        blockers.append("缺少接口签名")

    # ③ 禁止清单
    print(f"\n[③] 禁止清单")
    has_not_do = any(
        re.search(p, full_text, re.IGNORECASE)
        for p in _SECTION_PATTERNS["禁止清单"]
    )
    if has_not_do:
        print(f"  ✅ 禁止清单 section 存在")
    else:
        print(f"  ❌ 未找到禁止清单（需要 '## 禁止' 或 'What NOT to do' 标题）")
        blockers.append("缺少禁止清单")

    # ④ 反例代码
    print(f"\n[④] 反例代码")
    code_blocks = re.findall(r"```python(.*?)```", full_text, re.DOTALL)
    if len(code_blocks) >= 1:
        print(f"  ✅ 找到 {len(code_blocks)} 个 Python 代码块")
    else:
        print(f"  ❌ 缺少反例代码（需要至少 1 个 ```python 块）")
        blockers.append("缺少反例代码")

    # ⑤ 盘点表登记
    print(f"\n[⑤] 盘点表行登记")
    has_coverage = any(
        re.search(p, full_text, re.IGNORECASE)
        for p in _SECTION_PATTERNS["盘点表登记"]
    )
    if has_coverage:
        print(f"  ✅ 盘点表登记 / 功能覆盖引用存在")
    else:
        print(f"  ⚠️  未找到盘点表登记（FC-xx 引用或覆盖 section）")
        # 警告不阻断，因为部分小型 Unit 可能无新功能点

    # ⑥ change_intents 非空且合法
    print(f"\n[⑥] change_intents 字段")
    intents = find_change_intents(full_text)
    known   = get_known_intents()
    if not intents:
        # 允许显式注明"无意图"
        if re.search(r"change_intents.*null|change_intents.*none|change_intents.*\[\]", full_text, re.IGNORECASE):
            print(f"  ⚠️  change_intents 为空（已显式注明，需说明原因）")
        else:
            print(f"  ❌ change_intents 字段缺失或为空（必须声明或显式 null + 原因）")
            blockers.append("change_intents 缺失（会导致跳过 Cross-file 检查）")
    else:
        if known:
            unknown = [i for i in intents if i not in known]
            if unknown:
                print(f"  ❌ 以下意图不在 INTENT-TOPOLOGY 中: {unknown}")
                print(f"       已知意图: {known}")
                blockers.append(f"change_intents 含未知意图: {unknown}")
            else:
                print(f"  ✅ change_intents: {intents}")
        else:
            print(f"  ✅ change_intents: {intents}  （TOPOLOGY 不存在，跳过合法性验证）")

    # ⑦ Cross-file Impact 草表
    print(f"\n[⑦] Cross-file Impact 草表")
    has_cf = any(
        re.search(p, full_text, re.IGNORECASE)
        for p in _SECTION_PATTERNS["Cross-file"]
    ) and re.search(r"\|.+\|.+\|", full_text)  # 至少有一个 Markdown 表格
    if has_cf:
        print(f"  ✅ Cross-file Impact 草表存在")
    else:
        print(f"  ❌ 缺少 Cross-file Impact 草表（需要表格格式）")
        blockers.append("缺少 Cross-file Impact 草表")

    # 结论
    print(f"\n{'='*62}")
    if blockers:
        print(f"  结论: ❌ SPEC 不完整（{len(blockers)} 个阻塞项），禁止进入 PATH\n")
        for b in blockers:
            print(f"    🔴 {b}")
        print(f"{'='*62}\n")
        return False
    else:
        print(f"  结论: ✅ SPEC 完整性通过，可进入 PATH（Step 2）")
        print(f"{'='*62}\n")
        return True


def main() -> None:
    configure_stdio()
    parser = argparse.ArgumentParser(description="SPEC 完整性验证")
    parser.add_argument("spec_file", nargs="?", help="SPEC 文件路径")
    parser.add_argument("--latest", action="store_true", help="自动检查最新 SPEC 文件")
    args = parser.parse_args()

    if args.latest:
        spec = find_latest_spec()
        if not spec:
            print("❌ 未在 _dev/**/specs/ 找到任何 SPEC 文件（支持 *-SPEC.md / *.spec.md）")
            sys.exit(1)
        print(f"  自动选择最新 SPEC: {spec.relative_to(_ROOT).as_posix()}")
    elif args.spec_file:
        spec = pathlib.Path(args.spec_file)
        if not spec.is_absolute():
            spec = _ROOT / spec
        if not spec.exists():
            print(f"❌ 文件不存在: {spec}")
            sys.exit(1)
    else:
        parser.print_help()
        sys.exit(0)

    ok = check_spec(spec)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()

