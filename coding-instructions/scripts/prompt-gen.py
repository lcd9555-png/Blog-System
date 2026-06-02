#!/usr/bin/env python3
"""
prompt-gen.py — C.1-C.7 操作提示词占位符自动填充

读取 DEV-STATE.yaml，用当前状态填充操作提示词模板中的占位符，
生成可直接粘贴的提示词文本。

用法:
  python coding-instructions/scripts/prompt-gen.py --template C1   # Session Resume
  python coding-instructions/scripts/prompt-gen.py --template C2   # SPEC 生成
  python coding-instructions/scripts/prompt-gen.py --template C3   # SAFE-IMPL
  python coding-instructions/scripts/prompt-gen.py --template C4   # FREEZE 提示词
  python coding-instructions/scripts/prompt-gen.py --template C5   # FREEZE BUILD-MANIFEST
  python coding-instructions/scripts/prompt-gen.py --template C6   # 阶段门控
  python coding-instructions/scripts/prompt-gen.py --template C7   # 盘点表检查
    python coding-instructions/scripts/prompt-gen.py --current        # 按当前状态自动选择模板
  python coding-instructions/scripts/prompt-gen.py --list          # 列出所有模板

退出码: 0=成功, 1=失败
"""

import argparse
import pathlib
import sys
from typing import Optional

import yaml
from _stdio import configure_stdio

_ROOT      = pathlib.Path(__file__).resolve().parent.parent.parent
_DEV_STATE = _ROOT / "_dev" / "DEV-STATE.yaml"

_STATUS_TO_TEMPLATE = {
    "not-started": "C2",
    "ui-spec": "C2",
    "spec": "C2",
    "path": "C3",
    "test": "C3",
    "impl": "C3",
    "wired": "C4",
    "frozen": "C5",
}

_STATUS_NEXT = {
    "not-started": "ui-spec",
    "ui-spec": "spec",
    "spec": "path",
    "path": "test",
    "test": "impl",
    "impl": "wired",
    "wired": "frozen",
    "frozen": "frozen",
}

# ── 模板定义 ──────────────────────────────────────────────────────────────
# {Px}         = 当前阶段    e.g. P0
# {Px-Uy}      = 当前单元    e.g. P0-U1
# {unit_name}  = 单元名称    e.g. 用户身份核心模型
# {unit_status}= 单元状态    e.g. spec / impl / frozen
# {Px-forbidden}= 阶段禁止修改的文件列表（换行）

TEMPLATES: dict[str, dict] = {
    "C1": {
        "title": "Session Resume 提示词",
        "desc":  "在新 Session 开始时粘贴，帮助 LLM 快速恢复上下文",
        "text": """\
## Session Resume — {Px} / {Px-Uy}

你现在需要继续开发工作。当前状态如下：

- 阶段: **{Px}**
- 当前原子单元: **{Px-Uy}** — {unit_name}
- 单元状态: **{unit_status}**

> **进入前必须执行：**
> ```
> python coding-instructions/scripts/session-start.py
> ```
> 阅读输出中的 ⚠️ 警告，确认所有护栏通过后再继续。

等待你的下一步指令。
""",
    },

    "C2": {
        "title": "SPEC 生成提示词",
        "desc":  "开始为某个原子单元生成 SPEC 文档",
        "text": """\
## SPEC 生成 — {Px-Uy}

请为原子单元 **{Px-Uy}（{unit_name}）** 生成 SPEC 文档。

SPEC 必须包含以下七个部分（严格顺序）：
1. ① 元数据（unit、phase、status: spec、spec_author、created_at）
2. ② 接口签名（函数/类，含参数类型和返回类型）
3. ③ 禁止清单（本单元不能修改的文件列表）
4. ④ 反例代码（展示"错误写法"）
5. ⑤ 盘点表登记（列出本单元覆盖的功能 ID）
6. ⑥ change_intents（本次变更影响的意图列表）
7. ⑦ Cross-file Impact 草表

> 生成完后运行：
> ```
> python coding-instructions/scripts/spec-check.py --latest
> # 将 --latest 输出中的真实 SPEC 路径复制给 --spec，禁止手写猜路径
> python coding-instructions/scripts/intent-query.py --spec <spec-check输出的真实SPEC路径>
> ```

{Px-Uy} 的 Path Card（禁止修改文件）：
{Px-forbidden}
""",
    },

    "C3": {
        "title": "SAFE-IMPL 提示词",
        "desc":  "在 IMPL 阶段指导 LLM 安全实现",
        "text": """\
## SAFE-IMPL — {Px-Uy}

请实现原子单元 **{Px-Uy}（{unit_name}）**。

实现前必须确认：
1. SPEC 文档已通过 `spec-check.py --latest`
2. 当前状态若为 `test`：护栏测试应先 RED 再进入实现
3. 当前状态若为 `impl`：优先补齐接线与可达性验证，不重复写同一实现
4. 以下文件不得被修改（Path Card 禁止清单）：
{Px-forbidden}

实现后必须执行：
```
python coding-instructions/scripts/scan-placeholders.py
python coding-instructions/scripts/state-update.py --unit {Px-Uy} --status {next_status}
```

只修改 SPEC 中列出的接口签名相关文件，不引入额外改动。
""",
    },

    "C4": {
        "title": "FREEZE 核查提示词",
        "desc":  "进入 FREEZE 流程前运行",
        "text": """\
## FREEZE 核查 — {Px-Uy}

准备对 **{Px-Uy}（{unit_name}）** 执行 FREEZE。

运行机械核查脚本：
```
python coding-instructions/scripts/freeze-check.py --unit {Px-Uy}
```

脚本将自动检查:
- PATH-CARD 对比（禁止文件是否被修改）
- Activation Contract（接线合约完整性）
- 三向 Diff（SPEC ↔ 实现 ↔ 测试一致性）
- 占位符扫描（三护栏扫描）

脚本通过后，以下步骤仍需人工确认：
1. 护栏测试全部 GREEN
2. SPEC 接口签名与实现一致
3. 功能盘点表列已更新

确认完成后，更新状态：
```
python coding-instructions/scripts/state-update.py --unit {Px-Uy} --status frozen
```
""",
    },

    "C5": {
        "title": "FREEZE BUILD-MANIFEST 追加",
        "desc":  "FREEZE 完成后追加 BUILD-MANIFEST 条目",
        "text": """\
## BUILD-MANIFEST 追加 — {Px-Uy}

{Px-Uy}（{unit_name}）已 FREEZE，请追加 BUILD-MANIFEST：

```
python coding-instructions/scripts/build-manifest-append.py --unit {Px-Uy}
```

脚本将自动从 SPEC 提取接口签名并写入 `_dev/BUILD-MANIFEST.md`。
写入后确认格式正确，然后将 BUILD-MANIFEST.md 纳入 frozen 文件列表：

```
python coding-instructions/scripts/state-update.py --unit {Px-Uy} --frozen-files _dev/BUILD-MANIFEST.md
```
""",
    },

    "C6": {
        "title": "阶段门控提示词",
        "desc":  "执行阶段切换门控（P0 → P1 等）",
        "text": """\
## 阶段门控 — {Px} 结束

准备执行 **{Px}** 阶段门控。

先做干跑检查：
```
python coding-instructions/scripts/gate.py --from {Px} --to P_NEXT
```

如无问题，执行实际门控：
```
python coding-instructions/scripts/gate.py --from {Px} --to P_NEXT --execute
```

同时检查功能覆盖盘点表：
```
python coding-instructions/scripts/coverage-check.py --phase {Px}
```

门控脚本将：
1. 验证 {Px} 所有单元均已 frozen
2. 运行护栏测试
3. 生成 FROZEN-SUMMARY
4. 清理 DEV-STATE 的禁止字段
5. 迁移 current_state 到下一阶段
""",
    },

    "C7": {
        "title": "共识覆盖检查提示词",
        "desc":  "检查 ARCHITECTURE-CONSENSUS 共识是否全部有测试覆盖",
        "text": """\
## 共识覆盖检查

检查所有共识编号是否有对应的护栏测试函数：

```
python coding-instructions/scripts/consensus-coverage.py
```

如发现未覆盖的共识，需要在 `tests/guardrails/` 中补充对应测试。

补充后重新检查：
```
python coding-instructions/scripts/consensus-coverage.py --strict
```

当前阶段: **{Px}**  
当前单元: **{Px-Uy}** — {unit_name}
""",
    },
}


def load_yaml(path: pathlib.Path) -> Optional[dict]:
    if not path.exists():
        return None
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def build_context(dev_state: dict) -> dict:
    """从 DEV-STATE 构建模板变量（严格依赖 current_state）"""
    cs = dev_state.get("current_state", {})
    required = ["phase", "unit", "unit_status"]
    missing = [k for k in required if not cs.get(k)]
    if missing:
        print(f"❌ DEV-STATE.current_state 缺少必要字段: {missing}")
        print("   先运行: python coding-instructions/scripts/state-update.py --unit P0-U1 --status <status>")
        sys.exit(1)

    phase   = cs["phase"]
    unit    = cs["unit"]
    status  = cs["unit_status"]

    # 单元名称
    unit_name = "(未知)"
    phases = dev_state.get("phases", {})
    ph_data = phases.get(phase, {}) if isinstance(phases, dict) else {}
    units   = ph_data.get("units", {}) if isinstance(ph_data, dict) else {}
    if unit in units:
        unit_name = units[unit].get("name", unit_name)

    # 禁止文件列表
    forbidden_raw = []
    current_unit_data = units.get(unit, {}) if isinstance(units, dict) else {}
    if isinstance(current_unit_data, dict) and current_unit_data.get("forbidden_files"):
        forbidden_raw.extend(current_unit_data["forbidden_files"])
    forbidden_str = "\n".join(f"  - {f}" for f in forbidden_raw) if forbidden_raw else "  （未定义禁止文件）"

    next_status = _STATUS_NEXT.get(status, status)

    return {
        "{Px}":          phase,
        "{Px-Uy}":       unit,
        "{unit_name}":   unit_name,
        "{unit_status}": status,
        "{next_status}": next_status,
        "{Px-forbidden}": forbidden_str,
    }


def fill_template(template_text: str, ctx: dict) -> str:
    for placeholder, value in ctx.items():
        template_text = template_text.replace(placeholder, value)
    return template_text


def main() -> None:
    configure_stdio()
    parser = argparse.ArgumentParser(description="操作提示词占位符自动填充")
    parser.add_argument("--template", choices=sorted(TEMPLATES.keys()),
                        help="模板编号（C1-C7）")
    parser.add_argument("--list", action="store_true",
                        help="列出所有可用模板")
    parser.add_argument("--all", action="store_true",
                        help="生成所有模板（调试用）")
    parser.add_argument("--current", action="store_true",
                        help="根据 current_state.unit_status 自动选择模板")
    args = parser.parse_args()

    if args.list or (not args.template and not args.all and not args.current):
        print(f"\n{'='*62}")
        print(f"  PROMPT-GEN  —  可用模板列表")
        print(f"{'='*62}\n")
        for tid, tmpl in sorted(TEMPLATES.items()):
            print(f"  {tid:4s}  {tmpl['title']}")
            print(f"        {tmpl['desc']}\n")
        print(f"  用法: python coding-instructions/scripts/prompt-gen.py --template C1")
        print(f"{'='*62}\n")
        sys.exit(0)

    dev_state = load_yaml(_DEV_STATE)
    if not dev_state:
        print(f"❌ DEV-STATE.yaml 不存在")
        sys.exit(1)

    ctx = build_context(dev_state)

    auto_template = None
    if args.current:
        status = ctx["{unit_status}"]
        auto_template = _STATUS_TO_TEMPLATE.get(status)
        if not auto_template:
            print(f"❌ 无法为状态 '{status}' 选择模板")
            print(f"   支持状态: {', '.join(sorted(_STATUS_TO_TEMPLATE.keys()))}")
            sys.exit(1)

    target_templates = (
        sorted(TEMPLATES.keys()) if args.all else [auto_template or args.template]
    )

    if args.current:
        print(f"\n[auto] current_state.unit_status={ctx['{unit_status}']} -> template={auto_template}\n")

    for tid in target_templates:
        tmpl = TEMPLATES[tid]
        filled = fill_template(tmpl["text"], ctx)

        print(f"\n{'='*62}")
        print(f"  {tid} — {tmpl['title']}")
        print(f"{'='*62}\n")
        print(filled)

    if len(target_templates) > 1:
        print(f"\n{'='*62}")
        print(f"  共生成 {len(target_templates)} 个模板")
        print(f"{'='*62}\n")


if __name__ == "__main__":
    main()

