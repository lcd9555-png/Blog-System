---
applyTo: "**"
name: 开发方法论完整指令
description: 开发方法论 v2.4 merged，单文件执行模式
---

# 开发方法论 v2.4

**核心目标**：使上下文丢失、架构漂移、接线遗漏、占位残留在结构上不可能发生，不依赖 LLM 记忆或自律。凡"依赖 LLM 主动执行副作用"的机制，必须改为"协议节点触发 + 机器检查 + 门控阻断"。

---

## 五柱模型

| 支柱 | 机制文件 | 防止的失败模式 |
|------|---------|--------------|
| 静态约束层 | `.github/instructions/*.instructions.md` | 架构约束漂移 |
| 动态状态层 | `_dev/DEV-STATE.yaml` + `BUILD-MANIFEST.md` | 会话间上下文丢失 |
| 验证门控层 | SPEC→PATH→TEST→IMPL→FREEZE 五步协议 | 阶段边界穿透 |
| 运行可达层 | `PATH-CARD-{Px-Uy}.md` + Activation Tests | 代码存在但不可达 |
| 债务清零层 | `PLACEHOLDER-LEDGER.yaml` | TODO/placeholder 残留 |

> **铁律**："存在某段代码"≠"系统具备该能力"。只有**已接线、可达、可验证、已清债**才算完成。

> **单文件执行模式**：执行本文件时，不要求跳转或读取其他说明文档；仅允许调用 `coding-instructions/scripts/` 下脚本。所需格式与模板均以本文件为准。

---

## 原子单元状态机

```
not-started → spec → path → test → impl → wired → complete(frozen)
```

- `impl`：代码完成，**尚未证明可达**
- `wired`：Activation Tests 通过，已接入真实执行链
- `complete(frozen)`：债务清零、接口冻结、状态文件更新

> **铁律**：`impl ≠ wired`，`wired ≠ complete`。

---

## 全局禁止行为

| 禁止行为 | 后果 |
|---------|------|
| 修改未解冻的 frozen 文件 | git revert，视为架构违规 |
| 跳过 SPEC/PATH 直接写 IMPL | IMPL 作废，补写后重做 |
| 修改测试迁就实现 | 测试和代码同时作废 |
| 护栏测试失败时自行修复后继续 | 停止，报告，等待人工指令 |
| 新增能力但未修改必需的既有接线文件 | 不得 FREEZE |
| 新增表/字段/索引但未绑定 migration | 不得 FREEZE |
| 写入裸词 `TODO`/`FIXME`/`placeholder`/"即将上线" | 债务违规，触发护栏失败 |
| 将 impl-done 冒充 complete | 状态造假 |
| BUILD-MANIFEST 写入未 FREEZE 的接口 | 必须撤销 |

---

## 共识编号格式

```
#N  [内容摘要]  [约束类型]  [关联测试函数名]
```

约束类型：`绝对约束` | `阶段边界` | `数据不变式` | `人机协作边界` | `技术选型锁定` | `接线约束` | `可达性约束` | `债务闭环约束`

> **铁律**：每条共识必须对应至少一个护栏测试或激活测试。

---

## 护栏测试 vs 激活测试

**护栏测试**：防止架构漂移。测试名即文档（描述"禁止"/"必须"）；必须先 RED；反例验证；约束语义而非实现细节。

**激活测试**：证明代码已真实接入执行链。**三条件缺一不可**：
1. **入口**：从 PATH-CARD 声明的 `activation_entry_type` 启动
2. **穿越**：经过至少一个既有文件中的接线边界（不得只在新建文件内自证）
3. **效果**：可观察副作用（HTTP 响应/DB 写入/状态变化/UI 渲染）

> 任何 `import service → call method → assert` 不得计入 Activation 覆盖。

### 激活分级

| 级别 | 定义 |
|------|------|
| L1 Wiring | 从目标外部发起，穿越≥1 条注册/注入边界，有可见副作用 |
| L2 Flow | L1 基础上经过完整业务路径（路由→服务→存储/输出） |
| L3 System | L2 基础上跨 Unit 或跨进程（E2E/集成测试） |

### 最低等级要求（不得由 LLM 自行降档）

| 接线对象类型 | 最低级别 |
|------------|---------|
| 新路由 / API Endpoint | L2 |
| Worker / 后台任务 | L2 |
| `app.state` / 全局状态 | L1（路由触发，不可直接赋值断言） |
| EventBus 注册/订阅 | L1（发布事件后断言订阅者响应） |
| UI 状态 Store | L1（组件渲染路径触发） |
| DB Migration | L2（应用层 API 验证 schema 已生效） |

### 全局禁止捷径（命中即测试无效）

| 捷径 ID | 描述 |
|---------|------|
| `direct_import_as_first_call` | `from module import service; service.method(...)` 绕过路由入口 |
| `repository_direct_call_without_route` | 未经路由直接调 Repository |
| `reducer_direct_call_without_render` | 未经 dispatch/render 直调 reducer |

---

## 五步协议

```
Step 1 SPEC ⏸️审核 → Step 2 PATH ⏸️确认 → Step 3 TEST(RED) → Step 4 IMPL(GREEN) → Step 5 FREEZE ⏸️确认
```

每个原子单元 **3 个人工卡点**：SPEC 审核 + PATH 确认 + FREEZE 确认。

### Step 1: SPEC

产出：`_dev/phases/Px/specs/Px-Uy-{name}.spec.md`

**必须包含（缺一不可）**：

| # | 内容 |
|---|------|
| ① | 引用章节号 + 共识编号（架构可追溯） |
| ② | 完整接口签名（类名 + 公开方法 + 字段类型） |
| ③ | 禁止清单（逐条说明原因） |
| ④ | 反例代码（能让护栏测试失败的具体代码） |
| ⑤ | `change_intents` 字段（多选，查 INTENT-TOPOLOGY.yaml 生成联动候选） |
| ⑥ | Cross-file Impact 草表（不低于拓扑建议范围） |
| ⑦ | 盘点表行登记（新增 class/函数逐一核查） |

> `change_intents` 为空须注明原因，否则等同于跳过 Cross-file 检查。

> **[可选] Agent 并行加速**：SPEC 撰写前的信息收集可拆分为 3 个只读 Worker 并行执行（共识扫描 / 意图拓扑查询 / 盘点表冲突检查）；不依赖外部文档。

```bash
python coding-instructions/scripts/spec-check.py --latest                          # 7 项完整性检查
python coding-instructions/scripts/state-update.py --unit Px-Uy --status spec      # 推进状态
```

### Step 2: PATH

产出：`_dev/phases/{Px}/PATH-CARD-{Px-Uy}.md`

**必须写清（6 项）**：
1. 真实入口（HTTP / Worker / CLI / UI / Event）
2. 执行路径（入口→服务→状态/存储/输出）
3. 接线点（注入/注册/挂载/订阅/状态映射）
4. **必须修改的既有文件**（不得只列新建文件）
5. Activation Proof（哪些测试证明不是孤儿代码）
6. Activation Contract（见下方模板）

```markdown
## Entry
- POST /api/v1/tasks

## Execution Path
- router → service → repository → event bus → frontend store

## Wiring Points
- backend/app.py: app.state.svc = Svc(...)
- backend/routes/tasks.py: call service
- frontend/store/appStore.ts: consume event

## Must Modify Existing Files
- backend/app.py
- backend/routes/tasks.py
- frontend/store/appStore.ts

## Activation Proof
- test_post_tasks_calls_service

## Change Intents
- add_service

## Activation Contract
activation_entry_type: http_route
minimum_activation_level: L2
forbidden_test_shortcuts:
  - direct_import_as_first_call
  - repository_direct_call_without_route

## Actual Touched Files   ← IMPL 结束后追加
- path: backend/app.py
  change_type: modified
```

> 只写"新建哪些文件"而未列"必须修改哪些旧文件"，PATH 不成立。

### Step 3: TEST

产出：Guardrail Tests + Activation Tests + RED 运行记录。规则：先 RED；反例验证；测试名即文档。

### Step 4: IMPL

产出：实现代码 + 接线修改 + migration/schema/contract 同步 + `Actual Touched Files` 追加到 PATH-CARD。

```bash
python coding-instructions/scripts/scan-placeholders.py                       # 离开 IMPL 前必须全部通过
python coding-instructions/scripts/state-update.py --unit Px-Uy --status impl
```

> 占位符唯一合法格式：`TODO[PH-xxxx]`（PH-ID 由工具自动分配，禁止 LLM 编造）

### Step 5: FREEZE

```bash
python coding-instructions/scripts/freeze-check.py   # 自动核查 PATH-CARD 完整性 + 占位符三护栏，输出 ✅/❌
```

> **[可选] Agent 并行加速**：第 7 项（覆盖率）和第 8 项（安全）可同时交给 2 个 Worker 并行验证，主 agent 处理第 ①~⑥ 项；不依赖外部文档。

**六项必须明确回答 YES（否则不得 FREEZE）**：
1. 真实入口是什么？
2. 所有必要的既有文件是否已修改？（Cross-file 三向 diff 无第③组硬阻塞）
3. 注入/注册/挂载/订阅是否完成？
4. 是否存在未登记占位符？（三条扫描护栏通过，无裸词残留）
5. schema/enum/contract/event payload 是否一致？
6. 至少 1 条 Activation Test 是否从入口跑到可见效果？（达到 minimum_activation_level，无禁止捷径）
7. **核心路径测试覆盖率是否达到 80%？**（只计入从真实入口可达的核心业务路径）
8. **是否存在明显安全风险？**（输入校验 / 权限检查 / 敏感数据暴露 / 注入可能）

```bash
python coding-instructions/scripts/state-update.py --unit Px-Uy --status frozen --frozen-files <路径>
python coding-instructions/scripts/build-manifest-append.py --unit Px-Uy
```

---

## Cross-file 联动三段制

```
[SPEC] 查 INTENT-TOPOLOGY → [IMPL] 记录实触文件 → [FREEZE] 三向 Diff 硬门控
```

### INTENT-TOPOLOGY.yaml 三层结构

```bash
python coding-instructions/scripts/scaffold.py --what intent-topology   # 项目初始化时生成
```

| 层 | 键 | 性质 | 维护时机 |
|----|-----|------|---------|
| 层一 `intent_rules` | 四种标准意图 + `auto_impact_patterns` | 项目无关，初始化即有 | Phase Gate 时扩展 |
| 层二 `anchor_mapping` | patterns → 具体文件路径 | 项目专属 | Phase Gate 时回灌 |
| 层三 `high_risk_pairs` | 易遗漏的联动文件对 | 稀疏配置 | 每次发现遗漏后追加 |

**四种标准意图**：

| 变更意图 | 必检联动面 |
|---------|-----------|
| `add_service` | app_startup / dependency_registration / caller_route_or_worker / activation_tests |
| `add_persistent_field` | migration / schema / repository / serializer / contract_tests |
| `add_event_flow` | publisher / subscriber / payload_schema / retry_or_error_path / activation_tests |
| `add_ui_status_flow` | store / event_adapter / component_render / interaction_tests |

```bash
python coding-instructions/scripts/intent-query.py --intents add_service add_persistent_field
# 输出：三层展开候选 + 可直接粘贴的 Cross-file Impact 草表
```

### 三向 Diff 硬门控（FREEZE 前执行）

| 组 | 比较对象 | 阻塞规则 |
|----|---------|---------|
| ① | 意图拓扑候选 vs SPEC 草表 | 警告，人工确认 |
| ② | SPEC 草表 vs 实际触达文件 | 警告，人工确认 |
| **③** | **意图拓扑候选 vs 实际触达文件** | **硬阻塞，不得 FREEZE** |

> 第③组触发时，必须写明"已确认无需修改"的理由并经人工审核，方可解除阻塞。

---

## 占位符台账

**唯一合法格式**：`TODO[PH-xxxx]`（四位字母数字 ID，工具自动分配）

```python
# ✅ 合法
# TODO[PH-0012] 待实现：用户权限校验逻辑

# ❌ 禁止（裸词）
# TODO: 待实现 / FIXME 临时跳过 / placeholder
```

### IMPL 结束三护栏（离开 IMPL 前必须全部通过）

```bash
python coding-instructions/scripts/scan-placeholders.py   # 自动输出 PASS/FAIL 及违规位置
```

| 护栏 | 检查逻辑 |
|------|----------|
| 护栏 1 无裸词 | `TODO/FIXME/HACK/PLACEHOLDER` 不带 `[PH-` 前缀则失败 |
| 护栏 2 ID 已注册 | 每个 `PH-xxxx` 必须在 LEDGER `entries` 有对应条目 |
| 护栏 3 无幽灵条目 | LEDGER status=open 但代码中已无该 ID 则失败 |

```bash
python coding-instructions/scripts/scaffold.py --what placeholder-ledger   # 初始化 LEDGER
```

LEDGER 条目格式：

```yaml
- id: PH-P4-U1-003
  file: frontend/src/views/TaskDetailView.tsx
  marker: "PLACEHOLDER[PH-P4-U1-003]"
  reason: ReactFlow deferred to P4-U2
  created_in: P4-U1
  must_close_in: P4-U2
  closing_test: test_task_detail_renders_dag_nodes
  status: open
```

### Phase Gate 台账四项核查（LEDGER 为硬输入，不接受 LLM 目视）

| # | 触发阻塞条件 |
|---|------------|
| G1 | open 条目超过承诺交付期限 |
| G2 | `closed_at` 已填但 `resolution` 为空（脏关闭） |
| G3 | status=open 但代码中已无该 PH-ID（幽灵条目） |
| G4 | 当前 phase 仍有 open 条目且未在 SPEC 声明为跨阶段债务 |

---

## 持久化绑定规则

凡新增/修改 表/字段/索引/唯一约束/外键/枚举持久化值，必须：
1. SPEC 中声明 migration 名称或责任
2. TEST 中至少 1 条验证 schema 已生效的测试
3. IMPL 中 migration 与代码同 Unit 落地
4. FREEZE 前确认 migration 已纳入执行路径

> **铁律**：持久化变更不能作为"后续补充项"留空。

---

## 完成判定

`complete(frozen)` 要求**同时满足**：共识已定义 / PATH-CARD 完整（含 Activation Contract）/ Guardrail Tests 通过 / Activation Tests 通过（达到 minimum_activation_level）/ 代码已接线 / Cross-file 三向 diff 无第③组硬阻塞 / migration 已同步 / 占位符三护栏通过 / BUILD-MANIFEST + DEV-STATE 已更新。

---

## 生命周期触发器

| 触发事件 | 要做什么 |
|---------|---------|
| **Session 启动** | `session-start.py` → 声明冻结 → 读模块约束 |
| **SPEC / PATH** | 五步协议 Step 1-2，填 `change_intents`，运行 `intent-query.py` |
| **TEST / IMPL** | 五步协议 Step 3-4，先 RED，后 GREEN |
| **出现占位符** | 使用受管格式；离开 IMPL 前批量扫描三护栏 |
| **FREEZE** | `freeze-check.py` + 六项核查 + 三向 diff |
| **Phase 最后 Unit FREEZE** | Phase Gate 流程，全通过后才推进 |
| **项目初始化** | 提取共识 + scaffold 批量生成 + 创建 INTENT-TOPOLOGY |
| **排障** | 按本文件「方法论局限性」与当前脚本输出定位 |

> **铁律**：Phase 最后 Unit FREEZE 后，禁止直接开始下一阶段 SPEC。

---

## 脚本速查（coding-instructions/scripts/）

| 脚本 | 触发时机 | 核心作用 |
|------|---------|---------|
| `session-start.py` | Session 启动 | Resume Step 0.5/1/3/5 机械核查 |
| `session-end.py` | Session 结束 | 护栏测试 + 写 SESSION-CHECKPOINT |
| `spec-check.py` | Step 1 完成后 | 7 项 SPEC 完整性检查 |
| `state-update.py` | 每步状态变更 | 原子推进 DEV-STATE 单元状态 |
| `scan-placeholders.py` | Step 4 IMPL 结束 | 三护栏占位符扫描 |
| `freeze-check.py` | Step 5 FREEZE 前 | PATH-CARD + 三向 Diff + 占位符核查 |
| `build-manifest-append.py` | FREEZE 后 | 从 SPEC 提取签名追加 BUILD-MANIFEST |
| `intent-query.py` | SPEC 填 change_intents 后 | 拓扑展开 + Cross-file Impact 草表 |
| `coverage-check.py` | Phase Gate 前 | 盘点表健康检查，找未完成行 |
| `consensus-coverage.py` | Phase Gate 前 | 共识编号 ↔ 测试函数覆盖检查 |
| `gate.py` | Phase 边界 | Gate 干运行/执行（自动①③④⑤） |
| `prompt-gen.py` | 按需 | C.1-C.7 提示词占位符自动填充 |
| `scaffold.py` | 项目初始化/按需 | 生成 DEV-STATE/INTENT-TOPOLOGY/LEDGER 等 |
| `gate-gen.py` | Phase 边界前 | 生成 entry/complete Gate 测试文件 |

---

## Session 管理

### Session Resume（6 步，顺序不可颠倒）

```bash
python coding-instructions/scripts/session-start.py
# 自动：CHECKPOINT验证 → DEV-STATE读取 → BUILD-MANIFEST基线 → 护栏pytest
# 输出 ❌ → 停止等待人工；全 ✅ → 继续
```

**Step 0（首先）**：声明本次目标（1-2 句），等待人工确认"意图正确"  
**Step 2**：声明冻结承诺："以下文件本 Session 不会修改：[脚本输出的 frozen_files]"  
**Step 4**：回读本文件中的「全局禁止行为 / 持久化绑定规则 / Gate 双语义」（LLM 理解语义，无法脚本化）

### 文件定位

| 文件 | 定位 | 读取频率 |
|------|------|---------|
| `_dev/DEV-STATE.yaml` | LLM 工作台（< 30KB，只看现在） | 每步读写 |
| `_dev/BUILD-MANIFEST.md` | 接口合约（防 LLM 推翻已定接口） | Session启动 + FREEZE |
| `_dev/SESSION-CHECKPOINT.yaml` | 交班日志（上次做到哪） | Session 启动 |
| `_dev/DEV-STATE-SCHEMA.yaml` | 格式警察（护栏后台用，人工不主动看） | 护栏测试时 |
| `_dev/FROZEN-ARCHIVE/` | 档案室（不删但不每次读） | Phase Gate 归档 |
| `_dev/FROZEN-ARCHIVE/Px-FROZEN-SUMMARY.md` | 档案室目录页（Phase 交付物） | PR/审查/回溯时 |

> DEV-STATE 膨胀 → Session 启动慢 → LLM 跳过阅读 → 上下文丢失。热数据 < 30KB，历史迁入 FROZEN-ARCHIVE。

### Session 结束

```bash
python coding-instructions/scripts/session-end.py --next-action "继续 Px-Uy IMPL"
# 护栏测试 → 提取状态 → 写 SESSION-CHECKPOINT.yaml
```

---

## Phase Gate 流程

```bash
# 前置检查
# [可选] 下方3条命令互不依赖，可拆分为 3 个 Worker 并行执行
python coding-instructions/scripts/coverage-check.py --phase Px
python coding-instructions/scripts/consensus-coverage.py

# 执行
python coding-instructions/scripts/gate.py --from Px --to Px+1            # 干运行
python coding-instructions/scripts/gate.py --from Px --to Px+1 --execute  # 实际执行（自动完成①③④⑤）
```

### ① 冷数据迁移 + 盘点表清理

```bash
python coding-instructions/scripts/scaffold.py --what frozen-summary --phase Px
```
- 将 DEV-STATE `completed_units` 历史迁移到 `Px-FROZEN-SUMMARY.md`
- DEV-STATE 仅保 current_state（验证 < 30KB）
- `coverage-check.py` 输出未完成行 → 类型 A 改 ✅ / 类型 B 迁移 ⬜
- ⏸️ 人工确认迁移方案

### ② 创建新阶段 gate 文件

```bash
python coding-instructions/scripts/gate-gen.py --phase Px+1
# 生成的 gate 测试使用 phase_ge()，兼容 FG*/OM* 等扩展阶段
```

`tests/guardrails/test_{px+1}_gate.py` — 新 gate 应全 RED（正确初态）。

### ③ 运行全量门控测试

```bash
pytest tests/guardrails/shared/test_dev_state_health.py -v
```

- `test_dev_state_must_be_under_30kb` ✅
- `test_dev_state_has_no_prohibited_keys` ✅
- `test_frozen_archive_directory_exists` ✅
- Px gate → GREEN，Px+1 gate → RED，其余护栏 → GREEN

### ④ 更新 DEV-STATE + ⑤ 宣布切换 + ⑥ 输出 C.1

```bash
python coding-instructions/scripts/state-update.py --unit Px+1-U1 --status not-started
```

### Gate 双语义（不可混淆）

| 类型 | 文件命名 | 验证语义 | 创建时机 |
|------|---------|---------|---------|
| 入口 gate | `test_pN_gate.py` | "已成功进入 PN" | 阶段切换时 |
| 封口 gate | `test_pN_complete_gate.py` | "PN 本身已全部完成" | 最后单元 FREEZE 后 |

> `current_phase` 断言必须用 `>= Px`，**禁止** `== Px`（推进到 Px+1 后会永久失败）。  
> 阶段全部完成时 `current_unit` 设为 `"PN-COMPLETE"`。

---

## 项目初始化

### 基础设施结构

```
{项目根}/
├── .github/instructions/            ← 静态约束层
├── _dev/
│   ├── DEV-STATE.yaml               ← 热数据（< 30KB）
│   ├── DEV-STATE-SCHEMA.yaml        ← Schema 约束（护栏后台）
│   ├── SESSION-CHECKPOINT.yaml      ← Session 断点快照
│   ├── BUILD-MANIFEST.md            ← 已冻结接口签名
│   ├── RESUME-PROTOCOL.md           ← Session 启动协议（只读）
│   ├── 共识编号表.md / 功能覆盖盘点表.md
│   ├── FROZEN-ARCHIVE/
│   │   ├── README.md + Px-FROZEN-SUMMARY.md
│   │   └── HISTORY/ (test-execution-log.jsonl / session-execution-log.jsonl)
│   ├── phases/Px/ (atomic-units.md / gate-criteria.md / specs/)
├── coding-instructions/scripts/      ← 开发自动化脚本（统一调用入口）
├── tests/guardrails/
│   ├── _phase_compat.py              ← phase_ge() 兼容助手（FG*/OM* 支持）
│   ├── shared/test_dev_state_health.py
│   └── test_pX_*.py
```

### 快速启动五步

**Step A**：提取共识 → 赋予共识编号 → 填入共识编号表

### 共识编号表格式

```markdown
| 共识编号 | 内容摘要 | 约束类型 | 关联测试函数 | 失败判据（一句话） |
|---------|---------|---------|-------------|------------------|
| #01 | 例如：新增服务必须完成注册接线 | 接线约束 | test_service_wired_from_entry | 未经入口触发仍可通过测试 |
```

约束类型固定枚举：绝对约束 / 阶段边界 / 数据不变式 / 人机协作边界 / 技术选型锁定 / 接线约束 / 可达性约束 / 债务闭环约束

最小要求：每条共识至少 1 个测试函数，且可映射到「失败判据」。

**Step B**：划分阶段 + **同时**产出功能覆盖盘点表（所有功能点必须归属 Phase）

| 阶段 | 目标 | 典型 forbidden |
|------|------|---------------|
| P0 骨架 | 数据结构 + 框架 | LLM/向量库/外部 API |
| P1 核心集成 | 第一个核心外部依赖 | 其他外部依赖 |
| P2 深化 | 完整业务流 | 超出阶段的优化 |
| P3 闭环 | 完整用户工作流 | 提前优化 |
| P4 打磨 | 稳定性/覆盖率≥80% | 新功能 |

**Step C**：为每条共识生成护栏测试函数名，说明失败条件

**Step D**：脚本批量生成基础设施文件

```bash
python coding-instructions/scripts/scaffold.py --what dev-state --phase P0 --unit P0-U1 --name 待命名
python coding-instructions/scripts/scaffold.py --what dev-state-schema
python coding-instructions/scripts/scaffold.py --what session-checkpoint
python coding-instructions/scripts/scaffold.py --what build-manifest
python coding-instructions/scripts/scaffold.py --what intent-topology
python coding-instructions/scripts/scaffold.py --what guardrail-compat
```

手工创建：`RESUME-PROTOCOL.md`（可选）；模块约束可直接复用本文件下方「.instructions.md 模板」

**Step E**：按五步协议从 P0-U1 开始，先生成 SPEC

### 功能覆盖盘点表格式

```markdown
| 功能点 | 来源章节 | 归属 Phase | 对应原子单元 | 状态 |
|-------|---------|-----------|------------|------|
| [描述] | Section X.Y | P1 | P1-U2 | ⬜ |

状态：⬜ 未开始 / 🔄 进行中 / ✅ 已冻结
```

### .instructions.md 模板

```markdown
---
applyTo: "{模块路径 glob}"
---
# {模块名} 模块约束

## 本模块边界
本模块 ← 接收来自:  [上游]
本模块 → 输出给:    [下游]
本模块 ✗ 禁止直接依赖: [禁止耦合的模块]

## 接线点声明
| 本模块组件 | 接线文件 | 接线方式 | 接线时机 |
|-----------|---------|---------|---------|
| `XxxService` | `src/api/app.py` | `app.state.xxx = Xxx(...)` | lifespan |

## Literal 值清单（若有 Literal 字段必须包含）
| 字段 | 合法值 | ⚠️ 禁用值 |

## 绝对禁止
- [字段/方法] 不得 [行为]（共识 #N）

## {当前阶段} 额外限制
- 本阶段不得引入 [依赖]
```

---

## 操作提示词（C.1–C.7）

> 自动填充占位符：`python coding-instructions/scripts/prompt-gen.py --template C1`（读 DEV-STATE）

占位符：`{Px}` = current_phase | `{Px-Uy}` = current_unit | `{unit_name}` / `{unit_status}` / `{Px-forbidden}`

### C.1 Session 启动

**输入来源**：以脚本输出为准（`session-start.py` + `DEV-STATE.yaml` + `BUILD-MANIFEST.md`）

```
请执行 Session 启动协议（步骤不可省略不可颠倒）：
① 运行 python coding-instructions/scripts/session-start.py，阅读输出
   - 有 ❌ → 停止等待人工；全 ✅ → 继续
② 声明冻结承诺："以下文件本 Session 不会修改：[输出中的 frozen_files]"
③ 对照本文件「全局禁止行为 / 持久化绑定规则 / Gate 双语义」执行

当前：phase={Px}, unit={Px-Uy}({unit_name}), status={unit_status}, forbidden={Px-forbidden}

完成后按 status 输出：not-started/spec→C.2 | test→C.4 | impl→C.5 | complete→下一单元C.2
```

### C.2 SPEC（Step 1）

**输入来源**：TRD + 脚本输出（`spec-check.py` / `intent-query.py`）+ 本文件

```
请为 {Px-Uy}({unit_name}) 生成 SPEC：_dev/phases/{Px}/specs/{Px-Uy}-{unit_name}.spec.md

必须含：① 引用章节号+共识编号 ② 接口签名 ③ 禁止清单 ④ 反例代码
        ⑤ change_intents字段 ⑥ Cross-file Impact草表 ⑦ 盘点表行登记

SPEC通过后自动链式 TEST(RED)→IMPL(GREEN)→冻结摘要等待确认。仅受阻时停止报告。
```

### C.3 TEST 恢复（status=spec）

```
{Px-Uy} SPEC已通过，进入 Step 3 TEST。
护栏测试 → tests/guardrails/test_{Px}_{abbr}.py
必须先 RED → 反例验证 → RED后自动链式 IMPL。
```

### C.4 IMPL 恢复（status=test）

```
{Px-Uy} 测试已 RED，进入 Step 4 IMPL。
实现文件：{files_list}
约束：让测试 GREEN / 不破坏 frozen / 不引入 forbidden={Px-forbidden}
全绿后 status→impl，输出冻结摘要等待确认。
```

### C.5 FREEZE（Step 5，status=impl）

```
{Px-Uy} 全量测试已绿，执行 Step 5 FREEZE（按顺序）：
① python -m pytest tests/guardrails/ -v
② 接线清单验证（对照 PATH-CARD 目视确认）
③ python coding-instructions/scripts/coverage-check.py --phase {Px}
④ python coding-instructions/scripts/scan-placeholders.py
⑤ python coding-instructions/scripts/state-update.py --unit {Px-Uy} --status frozen
⑥ python coding-instructions/scripts/build-manifest-append.py --unit {Px-Uy}
⑦ 宣布冻结："✅ {Px-Uy} 已冻结"
⑧ 输出后续提示词（下一单元 C.2 或阶段切换 C.6）
```

### C.6 阶段切换（Px→Px+1）

```
{Px} 全部 FROZEN，执行切换：
① 盘点表清理（技术债迁移）⏸️人工确认
② gate-gen.py --phase {Px+1}（创建初始 RED gate）
③ 全量测试（{Px} gate GREEN，{Px+1} gate RED，其余 GREEN）
④ DEV-STATE: current_phase→{Px+1}, current_unit→{Px+1}-U1
⑤ 宣布切换 ⑥ 输出 C.1 含 {Px+1} 的输入项清单
```

### C.7 流程图

```
新对话 → C.1 Session启动
  ├─ spec → C.2 SPEC ⏸️审核 → TEST(自动RED) → IMPL(自动GREEN) → 冻结摘要 ⏸️确认
  ├─ test → C.4 IMPL → GREEN ⏸️确认
  └─ impl → C.5 FREEZE ⏸️确认
               ├─ 还有单元 → C.2
               └─ 阶段完成 → C.6 阶段切换 → C.1（新对话）

每单元人工卡点：SPEC审核 + FREEZE确认 = 2次
```

---

## 方法论局限性

1. 冻结是行为约定，非技术锁（RESUME-PROTOCOL 中"显式复述"是补偿手段）
2. SPEC 审核质量决定方法论效果
3. 覆盖率 ≥80% 针对核心路径，非 100%
4. 每单元约 +30% 文档成本，换回后期漂移修复成本大幅减少


