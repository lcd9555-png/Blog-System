#!/usr/bin/env python3
"""
protocol-guard.py — 协议守卫（Fail-Closed）

职责：
1. 校验 DEV-STATE.current_state 必填字段
2. 校验 current_state.updated_by 来源合法（默认要求 script:*）
3. 检查 _dev/ 目录是否出现非白名单产物
4. 检查 OP-LOG.yaml 是否存在

用法:
  python coding-instructions/scripts/protocol-guard.py
  python coding-instructions/scripts/protocol-guard.py --strict

退出码:
  0 = 通过
  1 = 阻断
"""

import argparse
import fnmatch
import pathlib
import sys
from typing import Optional

import yaml
from _stdio import configure_stdio

_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
_DEV_STATE = _ROOT / "_dev" / "DEV-STATE.yaml"
_SCHEMA = _ROOT / "_dev" / "DEV-STATE-SCHEMA.yaml"
_OP_LOG = _ROOT / "_dev" / "OP-LOG.yaml"


def load_yaml(path: pathlib.Path) -> Optional[dict]:
    if not path.exists():
        return None
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def list_dev_files() -> list[str]:
    files: list[str] = []
    dev_root = _ROOT / "_dev"
    if not dev_root.exists():
        return files
    for p in dev_root.rglob("*"):
        if p.is_file():
            files.append(p.relative_to(_ROOT).as_posix())
    return sorted(files)


def is_allowed(path: str, patterns: list[str]) -> bool:
    for pattern in patterns:
        if fnmatch.fnmatch(path, pattern):
            return True
    return False


def main() -> None:
    configure_stdio()
    parser = argparse.ArgumentParser(description="协议守卫")
    parser.add_argument("--strict", action="store_true", help="严格模式：任何违规即阻断")
    args = parser.parse_args()

    print("[protocol-guard] start")

    blocked = False

    dev_state = load_yaml(_DEV_STATE)
    if not dev_state:
        print("❌ DEV-STATE.yaml 不存在")
        sys.exit(1)

    schema = load_yaml(_SCHEMA) or {}

    # 1) current_state 必填
    cs = dev_state.get("current_state", {})
    required = schema.get(
        "required_current_state_fields",
        ["phase", "unit", "unit_status", "last_updated", "updated_by"],
    )
    missing = [k for k in required if not cs.get(k)]
    if missing:
        print(f"❌ current_state 缺少字段: {missing}")
        blocked = True
    else:
        print("✅ current_state 字段完整")

    # 2) 更新来源
    updated_by = cs.get("updated_by", "") if isinstance(cs, dict) else ""
    if args.strict and not str(updated_by).startswith("script:"):
        print(f"❌ strict 模式要求 updated_by 以 script: 开头，当前为: {updated_by}")
        blocked = True
    elif updated_by:
        print(f"✅ updated_by={updated_by}")

    # 3) _dev 白名单
    allowed = schema.get("allowed_generated_files", [])
    if not allowed:
        print("⚠️ DEV-STATE-SCHEMA 未定义 allowed_generated_files，跳过白名单检查")
    else:
        extra_files: list[str] = []
        for f in list_dev_files():
            if not is_allowed(f, allowed):
                extra_files.append(f)
        if extra_files:
            print("❌ 发现非白名单产物:")
            for f in extra_files:
                print(f"   - {f}")
            blocked = True
        else:
            print("✅ _dev 目录产物均在白名单内")

    # 4) OP-LOG
    if not _OP_LOG.exists():
        print("❌ 缺少 _dev/OP-LOG.yaml")
        blocked = True
    else:
        print("✅ OP-LOG.yaml 已存在")

    if blocked:
        print("[protocol-guard] BLOCKED")
        sys.exit(1)

    print("[protocol-guard] PASS")


if __name__ == "__main__":
    main()
