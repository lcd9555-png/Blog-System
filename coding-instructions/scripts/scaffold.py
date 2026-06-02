#!/usr/bin/env python3
"""
scaffold.py — 项目文件脚手架生成器

替代指令文件中内嵌的大段 YAML / Markdown 模板。
从标准模板生成初始文件，确保格式一致。

用法:
  python coding-instructions/scripts/scaffold.py --what dev-state              # 生成 _dev/DEV-STATE.yaml
  python coding-instructions/scripts/scaffold.py --what build-manifest         # 生成 _dev/BUILD-MANIFEST.md
  python coding-instructions/scripts/scaffold.py --what intent-topology        # 生成 _dev/INTENT-TOPOLOGY.yaml
  python coding-instructions/scripts/scaffold.py --what placeholder-ledger     # 生成 _dev/PLACEHOLDER-LEDGER.yaml
  python coding-instructions/scripts/scaffold.py --what frozen-summary --phase P0  # 生成 Px-FROZEN-SUMMARY.md
  python coding-instructions/scripts/scaffold.py --list                        # 列出所有可生成文件

退出码: 0=成功, 1=失败
"""

import argparse
import datetime
import pathlib
import sys
from typing import Optional

import yaml

_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
_DEV  = _ROOT / "_dev"

def today() -> str:
  return datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%d")

# ─── 模板内容 ────────────────────────────────────────────────────────────────

TEMPLATES: dict[str, dict] = {

    "dev-state": {
        "target":  "_dev/DEV-STATE.yaml",
        "desc":    "DEV-STATE.yaml 起始骨架（项目初始化 / Phase 重置时使用）",
        "content": lambda phase="P0", unit="P0-U1", unit_name="待命名": f"""\
schema_version: 1
current_state:
  phase: "{phase}"
  unit: "{unit}"
  unit_status: "not-started"
  last_updated: "{today()}T00:00:00Z"
  updated_by: "script:scaffold.py"

last_frozen_summary: "尚无冻结单元 — {today()}"

phases:
  {phase}:
    status: in-progress
    units:
      "{unit}":
        name: "{unit_name}"
        status: not-started   # not-started|spec|path|test|impl|wired|frozen
        frozen: false
        files: []
        frozen_files: []
    forbidden: []

frozen_files: []
""",
    },

    "build-manifest": {
        "target":  "_dev/BUILD-MANIFEST.md",
        "desc":    "BUILD-MANIFEST.md 头部（首次初始化时生成，后续由 build-manifest-append.py 追加）",
        "content": lambda **_: f"""\
# BUILD-MANIFEST
# 最后更新: {today()}
# 用途: 已冻结接口签名的唯一正本；Session Step 3 必读；只追加，禁止修改历史条目

---
<!-- 以下条目由 python coding-instructions/scripts/build-manifest-append.py --unit Px-Uy 自动追加 -->
""",
    },

    "intent-topology": {
        "target":  "_dev/INTENT-TOPOLOGY.yaml",
        "desc":    "INTENT-TOPOLOGY.yaml 含四种标准意图的初始拓扑（项目初始化时生成，Phase Gate 时回灌）",
        "content": lambda **_: f"""\
# INTENT-TOPOLOGY.yaml
# 生成时间: {today()}
# 用途: 意图驱动的跨文件联动规则库（三层结构）
#
# 工作流:
#   Step 1: SPEC 时填写 change_intents → 运行 intent-query.py 展开候选
#   Step 2: IMPL 时在 PATH-CARD 记录 Actual Touched Files
#   Step 3: FREEZE 时做三向 Diff 硬门控

# ── 层一：意图规则（项目无关，四种标准意图）────────────────────────────────
intent_rules:
  add_service:
    description: 新增服务类或业务逻辑
    auto_impact_patterns:
      - "routers/**"          # 路由注册
      - "app/main.*"          # 应用入口注入
      - "tests/integration/**"

  add_persistent_field:
    description: 新增持久化字段或 schema 变更
    auto_impact_patterns:
      - "db/migrations/**"    # migration
      - "models/**"           # Model 类更新
      - "schemas/**"          # 序列化 schema
      - "tests/guardrails/**"

  add_event_flow:
    description: 新增事件发布 / 订阅流程
    auto_impact_patterns:
      - "events/**"           # 事件定义
      - "subscribers/**"
      - "app/event_bus.*"     # EventBus 注册

  add_ui_status_flow:
    description: 新增 UI 状态或视图流程
    auto_impact_patterns:
      - "store/**"            # 状态管理
      - "components/**"       # 组件挂载
      - "pages/**"

# ── 层二：锚点映射（项目专属，填写具体注册/注入文件）────────────────────────
# TODO[PH-TOPO] 项目初始化后根据实际文件结构填写
anchor_mapping:
  routers/**:        []       # 例: ["app/routers/__init__.py", "app/main.py"]
  app/event_bus.*:   []       # 例: ["app/core/events.py"]

# ── 层三：高危文件对（稀疏配置，项目发现后追加）─────────────────────────────
high_risk_pairs: []
  # 例:
  # - when_touch: "models/user.py"
  #   also_check:  ["schemas/user.py", "db/migrations/"]
""",
    },

    "placeholder-ledger": {
      "target":  "_dev/PLACEHOLDER-LEDGER.yaml",
        "desc":    "PLACEHOLDER-LEDGER.yaml 占位债务台账（IMPL 结束时批量补登）",
        "content": lambda **_: f"""\
# PLACEHOLDER-LEDGER.yaml
# 生成时间: {today()}
# 用途: 受管占位符 TODO[PH-xxxx] 的显式债务台账
# 更新: scan-placeholders.py 扫描；人工在关闭时补充 resolution
version: v2.4
last_scan: "{today()}T00:00:00Z"
entries: []
  # 条目示例（自动追加，勿手工编造 ID）:
  # - id: "0001"
  #   status: open          # open | closed
  #   phase: P0-U1
  #   file: "app/services/user.py"
  #   line: 42
  #   description: "待实现：用户权限校验逻辑"
  #   created_at: {today()}
  #   closed_at: null
  #   resolution: null
""",
    },

    "dev-state-schema": {
        "target":  "_dev/DEV-STATE-SCHEMA.yaml",
        "desc":    "DEV-STATE-SCHEMA.yaml Schema 约束定义（护栏测试 test_dev_state_health.py 依赖）",
        "content": lambda **_: f"""\
# DEV-STATE-SCHEMA.yaml
# 生成时间: {today()}
# 用途: DEV-STATE.yaml 的字段白名单与黑名单；护栏测试后台使用
# 完整字段说明 → coding-instructions/EXAMPLE-DEV-STATE-SCHEMA.yaml
schema_version: 1
last_updated: "{today()}"

# ── 热数据限制 ─────────────────────────────────────────────────────────────
hot_data:
  max_size_kb: 30
  target_size_kb: 15

# ── 允许的根级键 ───────────────────────────────────────────────────────────
allowed_root_keys:
  - schema_version       # int
  - current_phase        # enum [P0, P1, P2, P3, P4]
  - current_unit         # str, pattern "Px-Uy" or "Px-COMPLETE"
  - phases               # dict, keys P0-P4
  - last_frozen_summary  # scalar, max 200 chars
  - frozen_files         # list[str], file paths only

# ── 禁止的根级键（冷数据 → 迁移到 FROZEN-ARCHIVE/）────────────────────────
prohibited_keys:
  - completed_units   # → FROZEN-ARCHIVE/Px-FROZEN-SUMMARY.md
  - test_history      # → HISTORY/test-execution-log.jsonl
  - sessions          # → HISTORY/session-execution-log.jsonl
  - execution_log     # → HISTORY/
  - issues            # → HISTORY/issues-backlog.md
  - wiring_log        # → HISTORY/wiring-verification.md
  - feature_coverage  # 无脚本维护，scaffold 历史残留，已删除
  - project_progress  # 无脚本维护，永远不准确，已删除
  - current_session   # 会话元数据由 SESSION-CHECKPOINT 管理，DEV-STATE 不存此块

# ── 枚举约束 ──────────────────────────────────────────────────────────────
field_constraints:
  current_phase:
    type: enum
    allowed_values: [P0, P1, P2, P3, P4]
  phases.status:
    type: enum
    allowed_values: [not-started, in-progress, gated, complete]
  phases.units.status:
    type: enum
    allowed_values: [not-started, spec, path, test, impl, wired, frozen]

# ── 护栏测试映射 ──────────────────────────────────────────────────────────
validation_rules:
  - test: test_dev_state_must_be_under_30kb
    check: "file_size < 30KB"
  - test: test_dev_state_has_no_prohibited_keys
    check: "no prohibited_keys present"
  - test: test_current_phase_is_valid_enum
    check: "current_phase in [P0..P4]"
  - test: test_frozen_files_is_list_of_strings
    check: "frozen_files entries are plain strings"
""",
    },

    "session-checkpoint": {
        "target":  "_dev/SESSION-CHECKPOINT.yaml",
        "desc":    "SESSION-CHECKPOINT.yaml Session 快速恢复快照（session-end.py 持续更新）",
        "content": lambda **_: f"""\
# SESSION-CHECKPOINT.yaml
# 生成时间: {today()}
# 用途: 新 Session 启动时首先读取，确认冻结基线完好后才开始开发
# 持续更新: python coding-instructions/scripts/session-end.py（每次 Session 结束自动写入）
schema_version: 1

# ── 上一 Session 终态（session-end.py 自动填写）────────────────────────────
last_session:
  date: "{today()} 00:00"
  session_id: "sess-待填写"
  last_frozen_unit: "P0-U?"
  last_frozen_time: "{today()} 00:00"
  frozen_files_intact: true
  dev_state_size_kb: 0
  dev_state_size_ok: true
  guardrail_baseline:
    total_tests: 0
    passed: 0
    failed: 0
    status: "⏳ 待执行"
  cold_data_migration_status: "complete"

# ── 6 步预检清单（Session 启动时按序执行）──────────────────────────────────
quick_start_checklist:
  step_0_intent_declaration:  "⏸️ 等待用户意图声明"
  step_0_5_checkpoint_read:   "读取本文件 last_session 部分"
  step_1_dev_state_read:      "读 _dev/DEV-STATE.yaml — 确认 current_phase / current_unit"
  step_2_frozen_declaration:  "声明冻结承诺：已冻结文件本 Session 不修改"
  step_3_build_manifest_read: "阅读 _dev/BUILD-MANIFEST.md"
  step_4_instructions_read:   "阅读 .github/instructions/*.instructions.md"
  step_5_guardrail_test:      "pytest tests/guardrails/ -q  →  期望 all-green"

# ── 红旗停止条件（任何一个触发则停止，等待人工指令）────────────────────────
red_flags:
  - condition: "DEV-STATE.yaml > 30KB"
    action: "冷热分离失败，停止"
  - condition: "frozen_files_intact = false"
    action: "冻结文件被修改，停止"
  - condition: "guardrail_baseline.failed > 0"
    action: "基线测试失败，停止"
  - condition: "pytest 护栏测试失败"
    action: "架构约束被违反，停止"

# ── Session 历史（session-end.py 自动追加）────────────────────────────────
session_history: []
""",
    },

    "guardrail-compat": {
        "target":  "tests/guardrails/_phase_compat.py",
        "desc":    "_phase_compat.py 阶段兼容辅助库（gate 测试的 phase_ge / unit_ge / read_dev_state_field）",
        "content": lambda **_: (
        _ROOT / "coding-instructions" / "example" / "_phase_compat.py"
        ).read_text(encoding="utf-8"),
    },

    "frozen-summary": {
        "target":  "_dev/FROZEN-ARCHIVE/{phase}-FROZEN-SUMMARY.md",
        "desc":    "Px-FROZEN-SUMMARY.md 阶段冻结总结（阶段门控时生成）",
        "content": lambda phase="P0", **_: f"""\
# {phase}-FROZEN-SUMMARY
**创建时机**：{phase} 所有单元冻结完毕
**存储位置**：`_dev/FROZEN-ARCHIVE/{phase}-FROZEN-SUMMARY.md`
**生成时间**：{today()}

> 完整示例参考 → `coding-instructions/EXAMPLE-P0-FROZEN-SUMMARY.md`

---

## 一、冻结单元清单

| 原子单元 | 冻结时间 | 核心文件 | 接口数 | 护栏测试 | 状态 |
|---------|--------|--------|-------|--------|------|
| {phase}-U? | {today()} | `（填写）` | ? | ?/? ✅ | ✅ |

**统计**：? 单元 × 100% 冻结 ✅

---

## 二、冻结文件缓存

```
（从 DEV-STATE.yaml frozen_files 迁移到此）
```

---

## 三、共识遵守审计

| 共识 ID | 内容 | 关联单元 | 验证方式 | 状态 |
|--------|------|--------|--------|------|
| #? | （填写） | {phase}-U? | test_xxx | ✅ |

---

## 四、功能覆盖检查

| 功能点 | 所属单元 | 状态 | 备注 |
|--------|--------|------|------|
| FC-xxx | {phase}-U? | ✅ | （填写） |

---

## 五、门控准备清单

- [ ] DEV-STATE.yaml < 30KB ✅
- [ ] 所有冻结文件存在 git 提交 ✅
- [ ] FROZEN-ARCHIVE/HISTORY/ 日志完整 ✅
- [ ] 功能覆盖盘点表已更新（{phase} 行全 ✅）✅
- [ ] {phase} 下一阶段 gate 测试已创建（初始 RED）✅

---

## 六、数据迁移日志

- {today()} — 从 DEV-STATE.yaml 迁移 completed_units
- {today()} — 验证 DEV-STATE.yaml 大小 < 30KB

---

## 七、后续启动提示词

```
python coding-instructions/scripts/prompt-gen.py --template C6
```
""",
    },
}


def list_templates() -> None:
    print(f"\n{'='*60}")
    print(f"  SCAFFOLD  —  可用模板")
    print(f"{'='*60}\n")
    for name, tmpl in sorted(TEMPLATES.items()):
        target = tmpl["target"]
        print(f"  {name:22s}  →  {target}")
        print(f"  {'':22s}     {tmpl['desc']}\n")
    print(f"  用法示例:")
    print(f"    python coding-instructions/scripts/scaffold.py --what dev-state")
    print(f"    python coding-instructions/scripts/scaffold.py --what frozen-summary --phase P0")
    print(f"{'='*60}\n")


def resolve_target(tmpl: dict, phase: str) -> pathlib.Path:
    raw = tmpl["target"].format(phase=phase)
    return _ROOT / raw


def main() -> None:
    parser = argparse.ArgumentParser(description="项目文件脚手架生成器")
    parser.add_argument("--what",  choices=sorted(TEMPLATES.keys()),
                        help="要生成的文件类型")
    parser.add_argument("--phase", default="P0",
                        help="阶段编号（用于 frozen-summary 等需阶段参数的模板，默认 P0）")
    parser.add_argument("--unit", default="P0-U1",
                        help="单元 ID（用于 dev-state 模板，默认 P0-U1）")
    parser.add_argument("--name", default="待命名",
                        help="单元名称（用于 dev-state 模板）")
    parser.add_argument("--dry-run", action="store_true",
                        help="只打印，不写文件")
    parser.add_argument("--list", action="store_true",
                        help="列出所有可用模板")
    parser.add_argument("--force", action="store_true",
                        help="文件已存在时覆盖")
    args = parser.parse_args()

    if args.list or not args.what:
        list_templates()
        sys.exit(0)

    tmpl   = TEMPLATES[args.what]
    target = resolve_target(tmpl, args.phase)

    # 生成内容
    content = tmpl["content"](
        phase=args.phase, unit=args.unit, unit_name=args.name
    )

    print(f"\n{'='*60}")
    print(f"  SCAFFOLD  —  {args.what}")
    print(f"{'='*60}")
    print(f"\n  目标: {target.relative_to(_ROOT).as_posix()}")
    print(f"  描述: {tmpl['desc']}")

    if args.dry_run:
        print(f"\n{'─'*60}")
        print(f"  [DRY RUN] 内容预览:\n")
        print(content)
        print(f"{'─'*60}\n")
        sys.exit(0)

    if target.exists() and not args.force:
        print(f"\n  ⚠️  文件已存在（用 --force 覆盖）: {target.relative_to(_ROOT).as_posix()}")
        sys.exit(1)

    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    print(f"\n  ✅ 已生成: {target.relative_to(_ROOT).as_posix()}")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    main()

