#!/usr/bin/env python3
"""
ui-spec-check.py — 解析 ui-spec §6 YAML 断言，Diff 声明 vs 测试文件

两个模式：
  --mode pre-impl : 检查 tests/ 中是否存在所有 test_fn（函数体存在即可，RED 状态允许）
                   任意 test_fn 缺失 → 退出码 1，阻止 IMPL 开始
  --mode freeze   : 在 pre-impl 基础上，还要求所有 test_fn 在 pytest 中 PASS
                   任意失败/缺失 → 退出码 1，阻止 FREEZE

用法：
  python coding-instructions/scripts/ui-spec-check.py --unit P1-U1 --mode pre-impl
  python coding-instructions/scripts/ui-spec-check.py --unit P1-U1 --mode freeze

退出码：
  0 = PASS
  1 = FAIL（有 MISSING 断言或测试未通过）
  2 = 配置错误（找不到 ui-spec 文件）
"""

import argparse
import ast
import re
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

try:
    import yaml
except ImportError:
    print("[ui-spec-check] 缺少依赖：pip install pyyaml", file=sys.stderr)
    sys.exit(2)

_ROOT = Path(__file__).resolve().parent.parent.parent
_PHASES_DIR = _ROOT / "_dev" / "phases"
_TESTS_DIR = _ROOT / "tests"


# ---------------------------------------------------------------------------
# 1. 定位 ui-spec 文件
# ---------------------------------------------------------------------------

def find_ui_spec(unit: str) -> Optional[Path]:
    """在 _dev/phases/**/specs/ 中查找 unit 对应的 ui-spec.md"""
    phase = unit.split("-")[0]  # e.g. P1-U1 → P1
    pattern = f"*{unit}*.ui-spec.md"
    candidates = list((_PHASES_DIR / phase / "specs").glob(pattern))
    if not candidates:
        # 宽松匹配：全局搜索
        candidates = list(_PHASES_DIR.rglob(pattern))
    return candidates[0] if candidates else None


# ---------------------------------------------------------------------------
# 2. 解析 ui-spec §6 中的 YAML assertions 块
# ---------------------------------------------------------------------------

def parse_assertions(ui_spec_path: Path) -> List[Dict]:
    """
    从 ui-spec.md 中提取 ## 6. 验收断言 区域内的 YAML 块。

    期望格式（code fence 内）：
        assertions:
          - id: S01
            type: state
            desc: "..."
            test_fn: test_xxx
    """
    content = ui_spec_path.read_text(encoding="utf-8")

    # 找到 §6 区域（到下一个 ## 或文件末尾）
    section_match = re.search(r"## 6[.\s]+验收断言.*?(?=\n## |\Z)", content, re.DOTALL)
    if not section_match:
        return []

    section_text = section_match.group(0)

    # 提取所有 ```yaml ... ``` 块
    yaml_blocks = re.findall(r"```yaml\s*(.*?)```", section_text, re.DOTALL)
    assertions = []
    for block in yaml_blocks:
        try:
            data = yaml.safe_load(block)
            if isinstance(data, dict) and "assertions" in data:
                assertions.extend(data["assertions"])
        except yaml.YAMLError as e:
            print(f"  [WARN] YAML 解析失败：{e}", file=sys.stderr)

    return assertions


# ---------------------------------------------------------------------------
# 3. 检查 test_fn 是否存在于测试文件中
# ---------------------------------------------------------------------------

def collect_test_functions(tests_dir: Path) -> Dict[str, Path]:
    """扫描 tests/ 下所有 .py 文件，收集所有函数名 → 文件路径的映射"""
    fn_map: Dict[str, Path] = {}
    for py_file in tests_dir.rglob("*.py"):
        try:
            tree = ast.parse(py_file.read_text(encoding="utf-8"))
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                fn_map[node.name] = py_file
    return fn_map


# ---------------------------------------------------------------------------
# 4. 运行 pytest 检查测试是否 PASS
# ---------------------------------------------------------------------------

def run_pytest_for_functions(test_fns: List[str], tests_dir: Path) -> Tuple[List[str], List[str]]:
    """
    对给定 test_fn 列表运行 pytest -k 过滤。
    返回 (passed, failed) 两个列表。
    """
    if not test_fns:
        return [], []

    k_expr = " or ".join(test_fns)
    result = subprocess.run(
        [sys.executable, "-m", "pytest", str(tests_dir), "-k", k_expr,
         "--tb=no", "-q", "--no-header"],
        capture_output=True, text=True, cwd=_ROOT
    )
    passed, failed = [], []
    # 解析 pytest 输出中的 PASSED/FAILED
    for line in result.stdout.splitlines():
        for fn in test_fns:
            if fn in line:
                if "PASSED" in line or " passed" in line:
                    passed.append(fn)
                elif "FAILED" in line or "ERROR" in line:
                    failed.append(fn)
    # 补充：returncode=0 且没有出现 failed 字样则全 passed
    if result.returncode == 0 and not failed:
        passed = test_fns[:]
    return passed, failed


# ---------------------------------------------------------------------------
# 5. 主逻辑
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="ui-spec-check: 断言 Diff 工具")
    parser.add_argument("--unit", required=True, help="原子单元 ID，如 P1-U1")
    parser.add_argument("--mode", choices=["pre-impl", "freeze"], required=True)
    args = parser.parse_args()

    print(f"[ui-spec-check] unit={args.unit}  mode={args.mode}")
    print()

    # --- 找 ui-spec ---
    ui_spec_path = find_ui_spec(args.unit)
    if ui_spec_path is None:
        print(f"✗ 找不到 {args.unit} 的 ui-spec.md，请先完成 Step 0 UI-SPEC")
        sys.exit(2)

    print(f"  ui-spec: {ui_spec_path.relative_to(_ROOT)}")

    # --- 解析断言 ---
    assertions = parse_assertions(ui_spec_path)
    if not assertions:
        print("  [WARN] §6 中未找到 assertions YAML 块，请使用规定格式")
        sys.exit(2)

    test_fns = [a["test_fn"] for a in assertions if "test_fn" in a]
    counts_by_type = {}
    for a in assertions:
        t = a.get("type", "unknown")
        counts_by_type[t] = counts_by_type.get(t, 0) + 1

    type_summary = ", ".join(f"{t} {n} 个" for t, n in sorted(counts_by_type.items()))
    print(f"  解析断言：共 {len(assertions)} 条（{type_summary}）")
    print(f"  需要存在的 test_fn：{len(test_fns)} 个")
    print()

    # --- 扫描测试文件 ---
    fn_map = collect_test_functions(_TESTS_DIR)

    missing = [fn for fn in test_fns if fn not in fn_map]
    found = [fn for fn in test_fns if fn in fn_map]

    if missing:
        print(f"MISSING ({len(missing)}):")
        for fn in missing:
            # 找对应断言的 id 和 desc
            meta = next((a for a in assertions if a.get("test_fn") == fn), {})
            aid = meta.get("id", "?")
            desc = meta.get("desc", "")
            print(f"  - {fn}  [{aid}]  {desc}")
        print()
        print(f"✗ PRE-IMPL 阈值未达到：请先在 tests/ 中创建以上测试骨架（RED 状态即可）")
        sys.exit(1)

    print(f"  ✓ 全部 {len(found)} 个 test_fn 在 tests/ 中存在")

    # --- freeze 模式追加：要求全部 PASS ---
    if args.mode == "freeze":
        print()
        print("  [freeze] 运行 pytest 验证所有断言 PASS ...")
        passed, failed = run_pytest_for_functions(test_fns, _TESTS_DIR)

        if failed:
            print(f"\nFAILED ({len(failed)}):")
            for fn in failed:
                meta = next((a for a in assertions if a.get("test_fn") == fn), {})
                print(f"  - {fn}  [{meta.get('id', '?')}]")
            print()
            print("✗ FREEZE 阻塞：以上测试未通过，修复后重新运行")
            sys.exit(1)

        print(f"  ✓ 全部 {len(test_fns)} 个断言测试 PASS")

    print()
    if args.mode == "pre-impl":
        print("✓ PRE-IMPL 检查通过 — 可以开始写实现代码")
    else:
        print("✓ FREEZE UI 检查通过")

    sys.exit(0)


if __name__ == "__main__":
    main()
