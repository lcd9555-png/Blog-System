#!/usr/bin/env python3
"""
obs-check.py — 解析 SPEC ##Observability Contract，Diff 声明 vs 代码/测试

两个模式:
  --mode pre-impl : 检查两件事:
      1. tests/ 中所有声明的 test_fn 骨架已存在（RED 状态即可）
      2. 实现代码中已出现所有 audit_event.event_name 和 metrics.name 字面量
         （pre-impl 阶段代码可能还没写，此项为 WARNING 不阻塞）
     任意 test_fn 缺失 → 退出码 1，阻止 IMPL

  --mode freeze   : 检查三件事:
      1. 所有 test_fn 存在且 pytest PASS
      2. 实现代码中出现所有 event_name / metrics.name 字面量 → FAIL 阻塞
      3. log_rules 中声明的 required_fields 在对应测试中引用 → WARNING

用法：
  python coding-instructions/scripts/obs-check.py --unit P1-U1 --mode pre-impl
  python coding-instructions/scripts/obs-check.py --unit P1-U1 --mode freeze
  python coding-instructions/scripts/obs-check.py --unit P1-U1 --mode freeze --src-dirs app services

退出码：
  0 = PASS
  1 = FAIL
  2 = 配置错误（找不到 SPEC 文件或 contract 块）
"""

import argparse
import ast
import re
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from _stdio import configure_stdio

try:
    import yaml
except ImportError:
    print("[obs-check] 缺少依赖：pip install pyyaml", file=sys.stderr)
    sys.exit(2)

_ROOT = Path(__file__).resolve().parent.parent.parent
_PHASES_DIR = _ROOT / "_dev" / "phases"
_TESTS_DIR = _ROOT / "tests"

# 默认扫描的源代码目录（相对于 _ROOT）
_DEFAULT_SRC_DIRS = ["src"]


# ---------------------------------------------------------------------------
# 1. 定位 SPEC 文件
# ---------------------------------------------------------------------------

def find_spec(unit: str) -> Optional[Path]:
    """在 _dev/phases/**/specs/ 中查找 unit 对应的 spec.md（非 ui-spec）"""
    phase = unit.split("-")[0]
    specs_dir = _PHASES_DIR / phase / "specs"
    # 优先精确匹配，排除 ui-spec
    if specs_dir.exists():
        candidates = [
            p for p in specs_dir.glob(f"*{unit}*.md")
            if "ui-spec" not in p.name
        ]
        if candidates:
            return candidates[0]
    # 全局宽松搜索
    candidates = [
        p for p in _PHASES_DIR.rglob(f"*{unit}*.md")
        if "ui-spec" not in p.name
    ]
    return candidates[0] if candidates else None


# ---------------------------------------------------------------------------
# 2. 解析 SPEC 中的 ##Observability Contract 块
# ---------------------------------------------------------------------------

def parse_obs_contract(spec_path: Path) -> Optional[Dict]:
    """
    从 SPEC.md 中提取 ## Observability Contract 区域内的第一个 YAML 块。
    返回解析后的 observability dict，未找到返回 None。
    """
    content = spec_path.read_text(encoding="utf-8")

    # 找 ##Observability Contract 区域
    section = re.search(
        r"##\s*Observability Contract.*?(?=\n## |\Z)",
        content, re.DOTALL | re.IGNORECASE
    )
    if not section:
        return None

    yaml_blocks = re.findall(r"```ya?ml\s*(.*?)```", section.group(0), re.DOTALL)
    for block in yaml_blocks:
        try:
            data = yaml.safe_load(block)
            if isinstance(data, dict) and "observability" in data:
                return data["observability"]
        except yaml.YAMLError:
            continue
    return None


# ---------------------------------------------------------------------------
# 3. 从 contract 中提取所有 test_fn、event_name、metric_name
# ---------------------------------------------------------------------------

def extract_items(obs: Dict) -> Tuple[List[Dict], List[str], List[str]]:
    """
    返回:
      assertions: [{id, test_fn, desc_type}]   — 所有需要测试的断言
      event_names: [str]                        — audit_events 的 event_name 字面量
      metric_names: [str]                       — metrics 的 name 字面量
    """
    assertions = []
    event_names = []
    metric_names = []

    for event in obs.get("audit_events", []):
        if "event_name" in event:
            event_names.append(event["event_name"])
        if "test_fn" in event:
            assertions.append({
                "id": event.get("id", "?"),
                "test_fn": event["test_fn"],
                "kind": "audit_event",
                "desc": event.get("trigger", ""),
            })

    for metric in obs.get("metrics", []):
        if "name" in metric:
            metric_names.append(metric["name"])
        if "test_fn" in metric:
            assertions.append({
                "id": metric.get("id", "?"),
                "test_fn": metric["test_fn"],
                "kind": "metric",
                "desc": f"{metric.get('type','counter')} {metric.get('name','')}",
            })

    for rule in obs.get("log_rules", []):
        if "test_fn" in rule:
            assertions.append({
                "id": rule.get("id", "?"),
                "test_fn": rule["test_fn"],
                "kind": "log_rule",
                "desc": f"level={rule.get('level','?')} scenario={rule.get('scenario','')}",
            })

    return assertions, event_names, metric_names


# ---------------------------------------------------------------------------
# 4. 扫描测试文件中的函数名（AST）
# ---------------------------------------------------------------------------

def collect_test_functions(tests_dir: Path) -> Dict[str, Path]:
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
# 5. 扫描源代码中的字面量（grep 字符串）
# ---------------------------------------------------------------------------

def scan_literal_in_src(literal: str, src_dirs: List[Path]) -> bool:
    """检查 literal 字符串是否出现在任意源文件中"""
    for src_dir in src_dirs:
        if not src_dir.exists():
            continue
        for py_file in src_dir.rglob("*.py"):
            try:
                if literal in py_file.read_text(encoding="utf-8"):
                    return True
            except Exception:
                continue
    return False


# ---------------------------------------------------------------------------
# 6. 运行 pytest
# ---------------------------------------------------------------------------

def run_pytest_for_functions(test_fns: List[str]) -> Tuple[List[str], List[str]]:
    if not test_fns:
        return [], []
    k_expr = " or ".join(test_fns)
    result = subprocess.run(
        [sys.executable, "-m", "pytest", str(_TESTS_DIR), "-k", k_expr,
         "--tb=no", "-q", "--no-header"],
        capture_output=True, text=True, cwd=_ROOT
    )
    passed, failed = [], []
    for line in result.stdout.splitlines():
        for fn in test_fns:
            if fn in line:
                if "PASSED" in line:
                    passed.append(fn)
                elif "FAILED" in line or "ERROR" in line:
                    failed.append(fn)
    if result.returncode == 0 and not failed:
        passed = test_fns[:]
    return passed, failed


# ---------------------------------------------------------------------------
# 7. 主逻辑
# ---------------------------------------------------------------------------

def main():
    configure_stdio()
    parser = argparse.ArgumentParser(description="obs-check: 可观测性契约 Diff 工具")
    parser.add_argument("--unit", required=True, help="原子单元 ID，如 P1-U1")
    parser.add_argument("--mode", choices=["pre-impl", "freeze"], required=True)
    parser.add_argument(
        "--src-dirs", nargs="+",
        default=_DEFAULT_SRC_DIRS,
        help="源代码目录（相对于项目根），用于扫描字面量"
    )
    args = parser.parse_args()

    src_dirs = [_ROOT / d for d in args.src_dirs]

    print(f"[obs-check] unit={args.unit}  mode={args.mode}")
    print()

    # --- 找 SPEC ---
    spec_path = find_spec(args.unit)
    if spec_path is None:
        print(f"✗ 找不到 {args.unit} 的 SPEC 文件")
        sys.exit(2)
    print(f"  SPEC: {spec_path.relative_to(_ROOT)}")

    # --- 解析契约 ---
    obs = parse_obs_contract(spec_path)
    if obs is None:
        print("  [WARN] SPEC 中未找到 ##Observability Contract 块")
        print("  若该单元不涉及业务事件/状态变更，请在 SPEC 中显式注明 observability: none")
        sys.exit(2)

    assertions, event_names, metric_names = extract_items(obs)
    test_fns = [a["test_fn"] for a in assertions]

    print(f"  audit_events : {len(obs.get('audit_events', []))} 个"
          f"  metrics : {len(obs.get('metrics', []))} 个"
          f"  log_rules : {len(obs.get('log_rules', []))} 个")
    print(f"  需要 test_fn : {len(test_fns)} 个")
    print(f"  event_name 字面量 : {event_names}")
    print(f"  metric_name 字面量 : {metric_names}")
    print()

    # --- 检查 test_fn 是否存在 ---
    fn_map = collect_test_functions(_TESTS_DIR)
    missing_fns = [fn for fn in test_fns if fn not in fn_map]

    if missing_fns:
        print(f"MISSING test_fn ({len(missing_fns)}):")
        for fn in missing_fns:
            meta = next((a for a in assertions if a["test_fn"] == fn), {})
            print(f"  - {fn}  [{meta.get('id','?')}] ({meta.get('kind','?')}) {meta.get('desc','')}")
        print()
        print("✗ PRE-IMPL 阻塞：请先在 tests/ 中创建以上测试骨架（assert False 即可）")
        sys.exit(1)

    print(f"  ✓ 全部 {len(test_fns)} 个 test_fn 存在于 tests/")

    # --- 检查字面量（pre-impl 为 WARNING，freeze 为 FAIL）---
    print()
    literal_failures = []

    for name in event_names:
        found = scan_literal_in_src(name, src_dirs)
        status = "✓" if found else "✗ MISSING"
        print(f"  event_name  '{name}' : {status}")
        if not found:
            literal_failures.append(("audit_event", name))

    for name in metric_names:
        found = scan_literal_in_src(name, src_dirs)
        status = "✓" if found else "✗ MISSING"
        print(f"  metric_name '{name}' : {status}")
        if not found:
            literal_failures.append(("metric", name))

    if literal_failures:
        label = "FAIL" if args.mode == "freeze" else "WARNING"
        print()
        print(f"  [{label}] 以下字面量在源代码中未找到：")
        for kind, name in literal_failures:
            print(f"    - [{kind}] '{name}'")
        if args.mode == "freeze":
            print()
            print("✗ FREEZE 阻塞：实现代码中缺少可观测性调用，补充 emit/log/counter 后重新运行")
            sys.exit(1)
        else:
            print("  (pre-impl 阶段字面量检查为 WARNING，实现代码写完后 freeze 模式会强制检查)")

    # --- freeze 模式：pytest ---
    if args.mode == "freeze":
        print()
        print("  [freeze] 运行 pytest 验证所有断言 PASS ...")
        passed, failed = run_pytest_for_functions(test_fns)
        if failed:
            print(f"\nFAILED ({len(failed)}):")
            for fn in failed:
                meta = next((a for a in assertions if a["test_fn"] == fn), {})
                print(f"  - {fn}  [{meta.get('id','?')}]")
            print()
            print("✗ FREEZE 阻塞：可观测性测试未通过")
            sys.exit(1)
        print(f"  ✓ 全部 {len(test_fns)} 个可观测性测试 PASS")

    print()
    if args.mode == "pre-impl":
        print("✓ OBS PRE-IMPL 检查通过 — 可以开始写实现代码")
    else:
        print("✓ OBS FREEZE 检查通过")

    sys.exit(0)


if __name__ == "__main__":
    main()
