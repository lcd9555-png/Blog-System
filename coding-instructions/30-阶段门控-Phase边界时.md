---
unit: U4
title: 阶段门控
version: v2.4
stage: gate
depends: [U0v24]
provides: [门控规则, gate测试模式, 覆盖表验证, 阶段切换流程, 技术债迁移]
context_budget: ~700 tokens
---

# U4 阶段门控（阶段边界切换时加载）

> 前置：U0-核心原则

---

## 阶段门控规则

- **禁止跨阶段推进**：Px 未完成不得开始 Px+1 的任何 IMPL
- **门控为人工操作**：运行全量护栏测试，全绿后手动更新状态
- **DEV-STATE 同步**：`current_phase` / `current_unit` 实时更新
- **P0 → P1 额外门控**：功能覆盖盘点表所有功能点已分配 → 护栏测试全绿 ≠ 功能已覆盖

---

## 门控体系双语义（不可混淆）

| 类型 | 文件命名 | 验证语义 | 创建时机 |
|------|---------|---------|---------|
| **入口 gate** | `test_pN_gate.py` | "已成功进入 PN" | 阶段切换时 |
| **封口 gate** | `test_pN_complete_gate.py` | "PN 本身已全部完成" | 最后单元 FREEZE 后 |

> `current_phase` 断言必须用 `>= Px`，**禁止** `== Px`（否则推进到 Px+1 后永久失败）。

**DEV-STATE 终态约定**：阶段全部完成时 `current_unit` 设为 `"PN-COMPLETE"`。

---

## Gate 测试文件生成

> **脚本入口**（替代手工复制粘贴 40 行模板代码）：
> ```
> python coding-instructions/scripts/gate-gen.py --phase P1            # 入口 gate：验证"已进入 P1"
> python coding-instructions/scripts/gate-gen.py --phase P1 --complete  # 封口 gate：验证"P1 全部完成"
> python coding-instructions/scripts/gate-gen.py --phase P1 --dry-run   # 预览生成内容不写文件
> ```

**双语义规则**（不可混淆）：

| 类型 | 文件命名 | 验证语义 | 创建时机 |
|------|---------|---------|---------|
| **入口 gate** | `test_pN_gate.py` | "已成功进入 PN" | 阶段切换时 |
| **封口 gate** | `test_pN_complete_gate.py` | "PN 本身已全部完成" | 最后单元 FREEZE 后 |

> **铁律**：`current_phase` 断言必须用 `>= Px`，**禁止** `== Px`（脚本已内置此生成规则）。  
> **DEV-STATE 终态约定**：阶段全部完成时 `current_unit` 设为 `"PN-COMPLETE"`。

> **脚本入口**（推荐）：  
> ```
> python coding-instructions/scripts/gate.py --from Px --to Px+1          # 干运行，先看计划
> python coding-instructions/scripts/gate.py --from Px --to Px+1 --execute # 实际执行
> ```  
> 自动处理步骤 ①③④⑤（冷数据迁移、护栏测试、DEV-STATE 更新）。  
> 步骤②（新 Gate 文件创建）因含业务逻辑，仍需人工完成。

> **前置检查**（切换前先运行）：
> ```
> python coding-instructions/scripts/coverage-check.py --phase Px   # 检查 Px 所有功能行是否完成
> python coding-instructions/scripts/consensus-coverage.py          # 检查共识编号是否全部有测试覆盖
> ```
> **[可选] Agent 并行加速**：上方 3 条前置检查命令互不依赖，可拆分为 3 个 Worker 并行执行。详细分工 → [场景三](13-Agent分工模式-分析和验证时.md#场景三phase-gate-并行前置检查)。

### ① 冷数据迁移与盘点表清理（必须最先完成，v2.2 新增）

**冷数据归档**：
- 创建 `_dev/FROZEN-ARCHIVE/Px-FROZEN-SUMMARY.md`（该 Phase 所有单元冻结摘要）
  ```
  python coding-instructions/scripts/scaffold.py --what frozen-summary --phase Px
  ```
- 将 `DEV-STATE.yaml` 中 `completed_units` 历史迁移到该文件的"冻结单元清单"表
- 执行冷热分离：`DEV-STATE.yaml` 删除历史数据，仅保 current_state + last_frozen_summary（控制文件大小 < 30KB）
  - 验证：`file_size(_dev/DEV-STATE.yaml) < 30KB`

**功能覆盖审计**：

```bash
python coding-instructions/scripts/coverage-check.py --phase Px
```

脚本输出未完成行列表，LLM 按输出结果判断迁移方案：
- **类型 A**（已实现有测试）→ 状态改 ✅
- **类型 B**（未实现无测试）→ Phase 改为目标阶段，状态改 ⬜（技术债迁移）

⏸️ 人工确认迁移方案后继续。

### ② 创建新阶段 gate 文件

> **脚本入口**：
> ```
> python coding-instructions/scripts/gate-gen.py --phase Px+1
> ```
> 生成的 gate 测试使用 `phase_ge()`，兼容 FG*/OM* 等扩展阶段。

`tests/guardrails/test_{px+1}_gate.py` — 此时 Px+1 行均 ⬜，新 gate 应全 RED（正确初态）。

### ③ 运行全量门控测试

**护栏测试验证**（确保冷热分离有效）：
```bash
pytest tests/guardrails/shared/test_dev_state_health.py -v
```
必须通过的关键检查：
- `test_dev_state_must_be_under_30kb` ✅ （DEV-STATE.yaml < 30KB）
- `test_dev_state_has_no_prohibited_keys` ✅ （无历史数据残留）
- `test_frozen_archive_directory_exists` ✅ （Px-FROZEN-SUMMARY.md 已创建）

**阶段门控测试**：
- Px gate → GREEN（已完成）
- Px+1 gate → RED（未开始，正确）
- 其余护栏 → GREEN

### ④ 更新 DEV-STATE.yaml

```
python coding-instructions/scripts/state-update.py --unit Px+1-U1 --status not-started
```

（`gate.py --execute` 自动完成 current_phase / current_unit / phases.Px.status 推进，手动调用时使用上方命令）

### ⑤ 宣布阶段切换
`"已进入 {Px+1}，{Px+1}-U1 等待开始"`

### ⑥ 输出 Session 启动提示词（→ [C.1](40-操作提示词-按需生成时.md#c1-session-启动提示词)）
含附文件清单，末尾标注"请在新对话窗口发送"。

---

## 高频陷阱

### 陷阱①：P0 后功能集体消失
P0 骨架完成后"感觉差不多了"，但大量功能从未分配到任何原子单元。
**修复**：Step B 必须同时产出功能覆盖盘点表 → [StepB](10-项目初始化-新项目时.md#step-b划分阶段--功能覆盖盘点表)

### 陷阱②：占位符系统性积累（v2.1）
每个 Unit 留 TODO/placeholder，后续 Unit 不知其存在，积累为永久死代码。
**修复**：FREEZE 步骤强制占位符扫描 → [FREEZE第四项](01-开发协议-SPEC至FREEZE.md#step-5-freeze)

