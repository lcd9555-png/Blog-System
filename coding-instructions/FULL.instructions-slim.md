---
applyTo: "**"
name: 单文件驱动总指令
description: 单文件执行版开发方法论；不引用外部说明文档，只允许调用 coding-instructions/scripts 下脚本
---

# 单文件驱动开发方法论

> 本文件是从当前指令组提炼出的单文件执行版本。
> 执行本文件时：
> 1. 不要求加载、跳转、引用任何其它说明文档。
> 2. 允许调用的命令仅限 `coding-instructions/scripts/` 下脚本。
> 3. 运行时产物文件可作为输出或状态载体存在，但不作为外部说明依赖。

---

## 核心目标

使上下文丢失、架构漂移、接线遗漏、占位残留在结构上尽量不可能发生。

原则：凡依赖 LLM 主动记忆、主动补副作用、主动想起该更新什么的机制，都改成：

协议节点触发 + 脚本检查 + 门控阻断。

---

## 单文件执行约束

### 允许

- 运行 `coding-instructions/scripts/` 下脚本
- 依据脚本输出推进当前步骤
- 在本文件内查格式、模板、门控规则

### 禁止

- 要求额外加载其它 `.md` 说明文档
- 依赖“详见某文档”“跳到某文档继续”的流程
- 依赖外部说明文件补齐格式定义
- 启用多 Workstream 并行模式

> 当前版本仅支持单流水线串行推进。

### 执行硬约束（Fail-Closed）

以下任一条违反，当前会话必须立即 `BLOCKED`，停止后续步骤：

1. 仅允许执行 `coding-instructions/scripts/` 下脚本；禁止引入自定义流程脚本。
2. 禁止手工编辑 `_dev/DEV-STATE.yaml`、`_dev/SESSION-CHECKPOINT.yaml`、`_dev/BUILD-MANIFEST.md`；状态推进只能通过 `state-update.py`。
3. 禁止生成不在协议产出清单内的文件；如需新增，必须先更新协议白名单。
4. 进入任意开发动作前必须先通过：

```bash
python coding-instructions/scripts/session-start.py --strict
```

5. 提示词选择必须由状态机驱动，不允许手工猜测阶段；统一使用：

```bash
python coding-instructions/scripts/prompt-gen.py --current
```

6. 任一脚本返回非零退出码，不允许继续推进下一阶段。

---

## 五柱模型

| 支柱 | 核心载体 | 防止的失败模式 |
|------|---------|---------------|
| 静态约束层 | 模块约束文件 | 架构约束漂移 |
| 动态状态层 | `DEV-STATE.yaml` + `BUILD-MANIFEST.md` | 会话间上下文丢失 |
| 验证门控层 | SPEC → PATH → TEST → IMPL → FREEZE | 阶段边界穿透 |
| 运行可达层 | `PATH-CARD-{Px-Uy}.md` + Activation Tests | 代码存在但不可达 |
| 债务清零层 | `PLACEHOLDER-LEDGER.yaml` | TODO / placeholder 残留 |

> 铁律：存在某段代码，不等于系统具备该能力。只有已接线、可达、可验证、已清债，才算完成。

---

## 原子单元状态机

```text
[无UI] not-started → spec → path → test → impl → wired → complete(frozen)
[有UI] not-started → ui-spec → spec → path → test → impl → wired → complete(frozen)
```

- `ui-spec`：ASCII 线框 + 状态机 + 交互约束已经人工确认
- `impl`：代码完成，但尚未证明可达
- `wired`：已接入真实执行链，Activation Tests 通过
- `complete(frozen)`：债务清零、接口冻结、状态文件更新完成

> 铁律：`impl ≠ wired`，`wired ≠ complete`，`有UI时 spec ≠ ui-spec 前置`。

---

## 全局禁止行为

| 禁止行为 | 后果 |
|---------|------|
| 跳过 SPEC / PATH 直接写 IMPL | IMPL 作废，补协议后重做 |
| 修改未解冻的 frozen 文件 | 视为架构违规 |
| 修改测试迁就实现 | 测试和实现同时作废 |
| 新增能力但未修改必要既有接线文件 | 不得 FREEZE |
| 新增持久化字段但未同步 migration | 不得 FREEZE |
| 写入裸词 `TODO` / `FIXME` / `placeholder` | 债务违规 |
| 用 impl 冒充 complete | 状态造假 |
| BUILD-MANIFEST 记录未冻结接口 | 必须撤销 |

---

## 共识编号

### 共识编号格式

```text
#N  [内容摘要]  [约束类型]  [关联测试函数名]
```

约束类型固定枚举：

- 绝对约束
- 阶段边界
- 数据不变式
- 人机协作边界
- 技术选型锁定
- 接线约束
- 可达性约束
- 债务闭环约束

### 共识编号表格式

```markdown
# 共识编号表

| 共识编号 | 内容摘要 | 约束类型 | 关联测试函数 | 失败判据（一句话） |
|---------|---------|---------|-------------|------------------|
| #01 | 新服务必须完成注册接线 | 接线约束 | test_service_wired_from_entry | 未经真实入口仍可通过测试 |
```

最小要求：

1. 每条共识至少对应 1 个测试函数。
2. 每条共识都要有一句失败判据。
3. 共识编号表是后续测试命名和审计的唯一索引。

---

## 脚本入口总表

| 脚本 | 作用 |
|------|------|
| `session-start.py` | Session 启动机械核查 |
| `protocol-guard.py` | 协议守卫（白名单 + 状态结构 + 来源校验） |
| `session-end.py` | Session 结束生成 CHECKPOINT |
| `spec-check.py` | 检查 SPEC 完整性 |
| `state-update.py` | 推进单元状态 |
| `intent-query.py` | 展开 change_intents 联动候选 |
| `sync-intent-topology.py` | 基于文件系统推断 anchor_mapping 候选；**推断结果为目录时必须人工校正为具体接线文件** |
| `sync-path-card.py` | 自动回填 PATH-CARD 的 Actual Touched Files；**若工作区无 Git 仓库/无可用 diff 源，则输出仅作辅助，FREEZE 前必须人工逐项核对** |
| `sync-placeholders.py` | 自动同步 TODO[PH-xxxx] 到 PLACEHOLDER-LEDGER |
| `scan-placeholders.py` | 占位符三护栏扫描 |
| `pre-freeze-sync.py` | FREEZE 前一键伞形脚本：4 步阻断（sync-topology → sync-path-card → sync-placeholders → freeze-check）+ 1 步警告（coverage-check --sync，失败不阻断） |
| `freeze-check.py` | FREEZE 前机械核查 |
| `build-manifest-append.py` | 追加冻结接口签名 |
| `coverage-check.py` | 功能覆盖盘点表检查；`--sync` 自动从 DEV-STATE 回写状态列；`--dry-run` 只预览变更，不写回 |
| `consensus-coverage.py` | 共识编号与测试覆盖检查 |
| `gate-gen.py` | 生成阶段 gate 测试骨架 |
| `gate.py` | 阶段门控干运行 / 执行 |
| `scaffold.py` | 生成初始化骨架文件 |
| `prompt-gen.py` | 生成 C1-C7 提示词 |
| `ui-spec-check.py` | 解析 ui-spec §6，Diff 声明断言 vs 测试文件，确认全覆盖 |
| `obs-check.py` | 解析 SPEC ##Observability Contract，Diff 声明事件/指标 vs 代码调用 + 测试骨架 |

---

## 项目初始化

### 基础结构

```text
{项目根}/
├── .github/instructions/
├── _dev/
│   ├── DEV-STATE.yaml
│   ├── DEV-STATE-SCHEMA.yaml
│   ├── SESSION-CHECKPOINT.yaml
│   ├── BUILD-MANIFEST.md
│   ├── RESUME-PROTOCOL.md
│   ├── 共识编号表.md
│   ├── 功能覆盖盘点表.md
│   ├── UI-DESIGN-TOKENS.md      ← 可选，项目含 UI 单元时创建
│   ├── FROZEN-ARCHIVE/
│   └── phases/Px/specs/
│       └── Px-Uy-{name}.ui-spec.md  ← 可选，该单元有UI时创建
├── coding-instructions/scripts/
├── tests/guardrails/          ← 护栏测试（脚本强制：state-update.py + freeze-check.py 硬门禁）
└── tests/activate/           ← 激活测试（脚本强制：同上）
```

### 快速启动五步

#### Step A：提取共识

输出到“共识编号表”，格式必须使用本文件上面的“共识编号表格式”。

#### Step B：划分阶段 + 功能覆盖盘点表

阶段建议：

| 阶段 | 目标 | 典型 forbidden |
|------|------|---------------|
| P0 | 数据结构 + 框架 | LLM / 向量库 / 外部 API |
| P1 | 第一个核心外部依赖 | 其他外部依赖 |
| P2 | 完整业务流 | 超出阶段的优化 |
| P3 | 完整用户工作流 | 提前优化 |
| P4 | 稳定性 / 覆盖率 ≥ 80% | 新功能 |

功能覆盖盘点表格式：

```markdown
# 功能覆盖盘点表

| 功能点 | 来源章节 | 归属 Phase | 对应原子单元 | 有UI | 有可观测 | 状态 |
|-------|---------|-----------|------------|------|---------|------|
| [描述] | Section X.Y | P1 | P1-U2 | ✓ |  | ⬜ |

状态：⬜ 未开始 / 🔄 进行中 / ✅ 已冻结
有UI：✓ = 项目**自建**的 Web/移动端界面组件（React/Vue 页面、路由等），需先完成 Step 0 UI-SPEC；留空 = 纯后端/服务单元（**IM 平台原生卡片/消息推送**、CLI、API-only 功能均属「留空」，不触发 Step 0）
有可观测：✓ = 单元涉及业务事件/数据写操作/状态变更，SPEC 内必含 ##Observability Contract
```

> **状态列由机器维护**：`coverage-check.py --sync` 或 `pre-freeze-sync.py`（步骤 5）会自动从 `DEV-STATE.yaml` 回写状态列，无需手工填写。
> `has_observability` 字段同时维护在 `DEV-STATE.yaml` 各 unit 条目中（与盘点表并行，供脚本读取）。

#### Step C：生成护栏测试表

为每条共识定义测试函数名，并写明失败条件。

#### Step C+：工程架构规划（anchor_mapping 前置条件，必须在 Step D 之前完成）

`anchor_mapping` 的准确性依赖系统设计知识，不能由文件系统发现代替。本步骤产出「接线架构约定」，作为 `anchor_mapping` 的唯一填写依据。

必须明确回答以下四项：

| 意图 | 需要回答的问题 | 产出示例 |
|------|-------------|--------|
| `add_service` | 新服务在哪里注册/注入？唯一 worker 入口是哪个文件？ | `src/services/task_service.py` |
| `add_persistent_field` | 持久化层是什么？字段变更必须同步哪些文件？ | `src/models/base.py`, `src/events/store.py` |
| `add_event_flow` | EventBus/事件定义/订阅分别在哪些具体文件？ | `src/events/base.py`, `src/events/store.py` |
| `add_ui_status_flow` | UI 状态管理入口在哪里？（无 UI 层时明确标注 N/A + 将来更新时机） | `tests/activate/`（P3 前暂无 UI 层） |

> **铁律**：上表任一项无法填写具体文件路径（只能填目录或"待定"），说明系统设计未完成，**禁止进入 Step D**。
> 若架构有分阶段引入的计划（如 P3 才引入 HTTP 层），必须在对应注释中注明「P3 前保持 X，P3 后改为 Y」，由负责人在该阶段 Phase Gate 时手工更新。

#### Step D：脚本生成基础设施

```bash
python coding-instructions/scripts/scaffold.py --what dev-state --phase P0 --unit P0-U1 --name 待命名
python coding-instructions/scripts/scaffold.py --what dev-state-schema
python coding-instructions/scripts/scaffold.py --what session-checkpoint
python coding-instructions/scripts/scaffold.py --what build-manifest
python coding-instructions/scripts/scaffold.py --what intent-topology
# ⚠️ scaffold 只生成空模板——必须立即根据 Step C+ 的「接线架构约定」手工填写 anchor_mapping。
# 禁止留空等待 sync-intent-topology.py 推断：sync 只做文件系统发现，无法替代架构设计知识。
# 填写完成标准：每个锚点的 files 列表均为具体文件路径（不以 / 结尾的目录），且对应真实接线职责。
python coding-instructions/scripts/scaffold.py --what guardrail-compat

# 若项目含 UI 单元，额外执行（可选）：
python coding-instructions/scripts/scaffold.py --what ui-tokens
```

同时在 `pyproject.toml` 的 `[tool.pytest.ini_options]` 节注册 pytest 自定义 marker（否则运行时产生 PytestUnknownMarkWarning）：

```toml
[tool.pytest.ini_options]
markers = [
    "activate: activation/wiring proof tests (wired state)",
    "guardrail: protocol compliance guardrail tests (impl state)",
    "guardrails: guardrail tests (plural alias)",
]
```

#### Step E：从 P0-U1 开始

先进入 Step 1 SPEC。

### `.instructions.md` 模板

```markdown
---
applyTo: "{模块路径 glob}"
---
# {模块名} 模块约束

## 本模块边界
本模块 ← 接收来自: [上游]
本模块 → 输出给: [下游]
本模块 ✗ 禁止直接依赖: [禁止耦合模块]

## 接线点声明
| 本模块组件 | 需要接线的文件 | 接线方式 | 接线时机 |
|-----------|-------------|---------|---------|
| `XxxService` | `src/api/app.py` | `app.state.xxx = Xxx(...)` | lifespan |

## Literal 值清单
| 字段 | 合法值 | ⚠️ 禁用值 |
|------|--------|----------|

## 绝对禁止
- [字段/方法] 不得 [行为]（共识 #N）

## 必须遵守
- [规范]（共识 #N）

## 当前阶段额外限制
- 本阶段不得引入 [依赖]
```

---

## 五步协议

```text
[有UI时] Step 0 UI-SPEC → Step 1 SPEC → Step 2 PATH → Step 3 TEST(RED) → Step 4 IMPL(GREEN) → Step 5 FREEZE
[无UI时]                   Step 1 SPEC → Step 2 PATH → Step 3 TEST(RED) → Step 4 IMPL(GREEN) → Step 5 FREEZE
```

每个原子单元 3 个人工卡点：SPEC 审核、PATH 确认、FREEZE 确认。

**Step 0 触发规则**：功能覆盖盘点表中该行 `有UI = ✓` 时，Step 0 UI-SPEC 为必做项，未完成不得进入 Step 1。

### Step 0：UI-SPEC（有UI单元时必做）

**触发条件**：功能覆盖盘点表该行 `有UI = ✓`。

产出：`_dev/phases/Px/specs/Px-Uy-{name}.ui-spec.md`

#### 三轮交互流程

**第一轮：功能边界问答（AI 问 → 人答，共 7 题）**

```text
Q1. 这个页面/组件的主要用户目标是什么？（一句话）
Q2. 一屏最多同时展示几个核心对象？（决定布局）
Q3. 用户的主要操作是「浏览」还是「编辑/提交」？
Q4. 数据从哪来？实时请求，还是分页列表？
Q5. 有角色权限差异吗？（影响按钮是否显示）
Q6. 加载 / 空 / 错误 三个状态，哪些需要独立设计？
Q7. 移动端需要适配吗？
```

**第二轮：ASCII 线框确认（AI 画图 → 人修改 → AI 改版，直到确认为止）**

绘制规范：
- 用 `┌─┐ │ └─┘` 表示组件边界
- 用 `░░░` 表示 skeleton 加载占位块
- 用 `[ 按钮文字 ]` 表示可点击元素
- 注释交互热点：`← hover 效果`、`← disabled`、`← 仅满足条件时显示`

必须为每个状态变体单独画一张 ASCII 图：

| 必画状态 | 说明 |
|---------|------|
| 默认态 | 数据正常加载完成 |
| 加载态 | 数据请求中，skeleton 占位 |
| 空态 | 无数据/搜索无结果 |
| 错误态 | 接口失败，含重试入口 |
| 关键交互态 | 选中/禁用/提交中/成功/失败（按实际情况） |

**第三轮：细节约束追问（AI 逐项问 → 人答 → 直接转为 Forbidden 规则）**

```text
Q. 长文本截断规则？（末尾省略 or 中间省略）
Q. 数字/金额/日期的显示格式和精度？
Q. 操作成功后界面如何重置？
Q. 移动端最小触控区域？（建议 44px）
Q. 确认类操作需要二次弹窗吗？
```

#### ui-spec.md 必须包含的六块

```markdown
## 1. 视觉规范
设计令牌表：颜色 / 间距 / 字号 / 圆角 / 阴影
禁止硬编码颜色值，所有值必须引用令牌名

## 2. 布局规范（含 ASCII 线框存档）
组件树 + 精确尺寸 + 响应式断点

## 3. 状态机
| 状态 | 触发条件 | UI 表现 | 可用操作 |

## 4. 操作→结果表
| 用户动作 | 前置条件 | 系统响应 | 结果状态 |

## 5. Forbidden 清单
明确禁止的实现模式（如：禁止用 alert() 替代 toast）

## 6. 验收断言（必须使用 YAML 格式，供 ui-spec-check.py 解析）
```yaml
assertions:
  - id: S01
    type: state        # state | operation | forbidden
    desc: "提交按鈕在 loading 状态下必须禁用"
    test_fn: test_submit_button_disabled_during_loading
  - id: O01
    type: operation
    desc: "用户点击提交且表单有效时触发 API 请求"
    test_fn: test_submit_click_calls_api_when_form_valid
  - id: F01
    type: forbidden
    desc: "错误提示不得使用 alert()"
    test_fn: test_error_uses_toast_not_alert
```
```

完成后执行：

```bash
python coding-instructions/scripts/state-update.py --unit Px-Uy --status ui-spec
```

> 铁律：有UI单元，`ui-spec.md` 未经人工确认，Step 1 SPEC 不成立。

---

### Step 1：SPEC

产出：`_dev/phases/Px/specs/Px-Uy-{name}.spec.md`

命名与脚本调用约束：

1. SPEC 文件名统一使用 `Px-Uy-{name}.spec.md`（禁止写死 `Px-Uy-SPEC.md`）。
2. `spec-check.py` 一律使用 `--latest`。
3. 需要将 SPEC 路径传给其他脚本时，先从 `spec-check.py --latest` 输出复制真实路径，禁止手写猜测路径。

必须包含：

1. 引用章节号 + 共识编号
2. 完整接口签名
3. 禁止清单
4. 反例代码
5. `change_intents`
6. Cross-file Impact 草表（**包括**：向既有文件追加类/字段/事件定义的行，操作列写「修改（追加）」；`intent-query.py` 输出的候选文件凡需修改均必须反映在草表中，禁止只列新建文件）
7. 盘点表行登记
8. （盘点表 `有可观测 = ✓` 时）`## Observability Contract` 块

`change_intents` 为空必须注明原因。

#### Observability Contract 格式（有可观测单元的 SPEC 必填）

```yaml
## Observability Contract
observability:
  # 触发条件说明（哪些操作必须产生可观测信号）
  trigger: "POST /identity/merge 成功或失败时"

  audit_events:
    - id: AUD01
      event_name: identity.merged          # 代码中必须出现此字面量
      trigger: "合并操作成功完成"
      required_fields: [operator_id, record_ids, unified_id, timestamp]
      test_fn: test_merge_emits_audit_event_with_required_fields

  metrics:
    - id: MET01
      name: identity_merge_total           # 代码中必须出现此字面量
      type: counter                         # counter | gauge | histogram
      labels: [status, source_system]
      test_fn: test_merge_increments_counter_on_success

  log_rules:
    - id: LOG01
      scenario: "操作成功"
      level: INFO
      required_fields: [duration_ms]
      test_fn: test_merge_success_logs_info_level
    - id: LOG02
      scenario: "业务错误（可预期）"
      level: WARNING
      required_fields: [error_code]
      test_fn: test_merge_business_error_logs_warning
    - id: LOG03
      scenario: "系统错误（不可预期）"
      level: ERROR
      required_fields: [error_code, trace_id]
      test_fn: test_merge_system_error_logs_error_with_trace
```

> `event_name` 和 `metrics.name` 是字面量约束：`obs-check.py` 会在实现代码中 grep 这些字符串，找不到即 FAIL。

完成后执行：

```bash
python coding-instructions/scripts/spec-check.py --latest
python coding-instructions/scripts/sync-intent-topology.py
# ⚠️ 必须人工校验：检查 anchor_mapping 各条目是否为具体文件路径（而非目录）
# 若存在目录级映射（如 src/services/ 而非 src/services/task_service.py），必须手工替换为真实接线文件后再继续
python coding-instructions/scripts/intent-query.py --spec <spec真实路径>
# ⚠️ 人工核对（有可观测单元）：确认 SPEC 已包含 `## Observability Contract` yaml 块
# spec-check.py 不验证此块；遗漏将在 Step 3 obs-check.py --mode pre-impl 时才被阻断（补写代价更高）
python coding-instructions/scripts/state-update.py --unit Px-Uy --status spec
```

> Fail-Closed：`intent-query.py` 出现 unmapped anchors 必须先修复 `INTENT-TOPOLOGY.yaml`，禁止继续推进。

### Step 2：PATH

产出：`_dev/phases/{Px}/PATH-CARD-{Px-Uy}.md`

必须写清：

1. 真实入口
2. 执行路径
3. 接线点
4. 必须修改的既有文件（文件路径逐行列出，freeze-check 会扫描此节）
5. Activation Proof
6. Activation Contract（**必须是 ` ```yaml ``` ` 代码块，不得用表格或裸文本**）

PATH-CARD 模板核心块：

```markdown
## Entry
- POST /api/v1/tasks

## Execution Path
- router -> service -> repository -> output

## Wiring Points
- backend/app.py: app.state.svc = Svc(...)

## 必须修改的既有文件
- backend/app.py
- backend/routes/task.py

## Activation Proof
- test_post_tasks_calls_service

## Change Intents
- add_service

## Activation Contract
```yaml
activation_entry_type: http_route
minimum_activation_level: L2
forbidden_test_shortcuts:
  - direct_import_as_first_call
  - repository_direct_call_without_route
```

## Actual Touched Files
- backend/app.py
- backend/routes/task.py
- backend/services/task_service.py
```

> `freeze-check.py` 对 `## Actual Touched Files` 与 `## 必须修改的既有文件` 采用“逐行路径列表”解析；不要在这两节使用 YAML 映射或表格。

> **工具输出不可盲信**：`sync-path-card.py` 回填后，必须人工检查三类错误：
> 1. 目录路径被误写成文件（如 `tests/activate/`）
> 2. 带说明文字/反引号的脏行混入路径列表
> 3. `必须修改的既有文件` 中声明的文件未出现在 `Actual Touched Files`
> 任一情况存在，必须先手工修正 PATH-CARD，再继续 FREEZE。

> 只列新建文件、不列必须修改的既有文件，PATH 不成立。
> **PATH-CARD 创建规范（防格式漂移）**：
> 1. 创建前必须 `read_file` 同阶段上一个已 frozen 的 PATH-CARD 作为格式基准，不得凭记忆构造格式。
> 2. 常见漂移点：Activation Contract 写成 Markdown 表格而非 ` ```yaml ``` ` 块；`## 必须修改既有文件`少了"的"；字段名 `forbidden_shortcuts` 应为 `forbidden_test_shortcuts`。
> 3. PATH-CARD 创建后**立即运行** `freeze-check.py --unit {unit}` 验证格式，不得推迟到 FREEZE 阶段。
> Fail-Closed：`## Actual Touched Files` 与 `## 必须修改的既有文件` 任一为空，`freeze-check.py` 必须阻断 FREEZE。

Step 2 完成后，必须执行（禁止静默回退通配模式）：

```bash
python coding-instructions/scripts/intent-query.py --spec <spec真实路径>
```

若提示锚点未映射（unmapped anchors），必须先补齐 `_dev/INTENT-TOPOLOGY.yaml` 的 `anchor_mapping.<anchor>.files`，再重跑；
仅预览可临时使用 `--allow-unmapped-anchors`，但该结果不得用于 FREEZE。

### Step 3：TEST

产出：护栏测试、激活测试、RED 记录。

**测试目录（脚本硬门禁）**：

| 测试类型 | 必须放在 | 门禁脚本 |
|---------|---------|--------|
| Guardrail Tests（护栏测试） | `tests/guardrails/` | `state-update.py` impl 门 + `freeze-check.py` |
| Activation Tests（激活测试） | `tests/activate/` | `state-update.py` wired 门 + `freeze-check.py` |

> 放在 `tests/` 根目录或其他子目录，门禁报 ❌，无法推进到 impl / wired / frozen。

规则：

1. 测试名即文档。
2. 必须先 RED。
3. 反例代码必须能打红。
4. 严禁写假代码/假断言把测试“糊绿”；只允许通过真实实现从 RED 变 GREEN。

#### Activation Test 三条件

1. 入口类型与 PATH-CARD 声明一致。
2. 必须穿越至少一个既有接线文件边界。
3. 必须有可见效果。

#### 激活等级

| 级别 | 定义 |
|------|------|
| L1 | 穿越至少一条注册/注入边界且有可见副作用 |
| L2 | L1 基础上经过完整业务流 |
| L3 | L2 基础上跨 Unit 或跨进程 |

#### 最低等级要求

| 接线对象 | 最低级别 |
|---------|---------|
| 新路由 / API Endpoint | L2 |
| Worker / 后台任务 | L2 |
| `app.state` / 全局状态 | L1 |
| EventBus 注册/订阅 | L1 |
| UI 状态 Store | L1 |
| DB Migration | L2 |

#### 全局禁止捷径

- `direct_import_as_first_call`
- `repository_direct_call_without_route`
- `reducer_direct_call_without_render`
- `hardcoded_ui_state_without_store`        ← UI 专项
- `mock_state_transition_without_trigger`  ← UI 专项

#### UI 接线测试四要素（有UI单元时强制）

> UI 接线测试的职责等价于后端的 Activation Test，必须覆盖完整数据流转链。

| 要素 | 测试内容 | 最低验证形式 |
|------|---------|-------------|
| **操作 → 状态** | 用户触发操作后，store/state 被正确更新 | 断言 state 值变化 |
| **状态 → 渲染** | state 变更后，组件 UI 表现与 ui-spec §3 声明一致 | 断言 DOM/元素 可见性 |
| **异步流转** | loading → success/error 状态流转完整，不跳过中间态 | mock API + 断言三态 |
| **Forbidden 反例** | ui-spec §5 每条 Forbidden 有对应打红测试 | 反例代码必须能 RED |

**UI 接线测试命名规范**：

```python
# 格式：test_{状态或操作}_{预期结果}
test_submit_click_triggers_loading_state      # 操作→状态
test_loading_state_disables_all_buttons       # 状态→渲染
test_api_error_shows_error_message_not_alert  # Forbidden 反例
test_success_response_resets_selection        # 异步流转
```

产出：实现代码、接线修改、migration/schema/contract 同步、PATH-CARD 中 `Actual Touched Files`。

占位符唯一合法格式：`TODO[PH-xxxx]`

#### 有UI单元时：IMPL 入场脚本检查（必做）

> 脚本解析 ui-spec §6 YAML，检查测试文件中是否已存在全部声明的 test_fn。
> 任何一个 test_fn 缺失，脚本输出 MISSING 并退出非零代码，阻止进入 IMPL。

```bash
python coding-instructions/scripts/ui-spec-check.py --unit Px-Uy --mode pre-impl
```

#### 有可观测单元时：IMPL 入场脚本检查（必做）

> 脚本解析 SPEC ##Observability Contract YAML，检查：
> 1. tests/ 中所有 test_fn 骨架已存在（RED 即可）
> 2. 实现代码中已出现所有 `event_name` / `metrics.name` 字面量
> 任何一项缺失 → 退出非零代码，阻止 IMPL 通过。

```bash
python coding-instructions/scripts/obs-check.py --unit Px-Uy --mode pre-impl
```

脚本输出示例：

```
[ui-spec-check] unit=P1-U1 mode=pre-impl
解析 ui-spec: 状态 5 个 / 操作8 个 / Forbidden 4 条
共 17 个 test_fn 需要存在于 tests/ 目录

MISSING (3):
  - test_submit_button_disabled_during_loading  [S01]
  - test_submit_click_calls_api_when_form_valid  [O01]
  - test_error_uses_toast_not_alert              [F01]

✗ PRE-IMPL 阈值未达到：请先在 tests/ 中创建以上测试骨架（RED 状态即可）
```

正确工作模式：
1. 运行 `ui-spec-check.py --mode pre-impl`
2. 根据 MISSING 列表，在 tests/ 中建立对应测试骨架（只需函数存在 + `assert False`，RED 即可）
3. 重新运行 `ui-spec-check.py --mode pre-impl` 通过
4. 才能开始写实现代码

离开 IMPL 前执行：

```bash
python coding-instructions/scripts/sync-path-card.py --unit Px-Uy
python coding-instructions/scripts/sync-placeholders.py
python coding-instructions/scripts/scan-placeholders.py
# 状态机相邻推进：path -> test -> impl（禁止跨级）
python coding-instructions/scripts/state-update.py --unit Px-Uy --status test
python coding-instructions/scripts/state-update.py --unit Px-Uy --status impl
```

#### 占位符三护栏

1. 无裸词 TODO/FIXME/HACK/PLACEHOLDER
2. 所有 PH-ID 已注册到 LEDGER
3. 无幽灵条目

LEDGER 初始化：

```bash
python coding-instructions/scripts/scaffold.py --what placeholder-ledger
```

推荐日常同步：

```bash
python coding-instructions/scripts/sync-placeholders.py --dry-run
python coding-instructions/scripts/sync-placeholders.py
```

### Step 5：FREEZE

FREEZE 前先执行（推荐一键伞形）：

```bash
python coding-instructions/scripts/pre-freeze-sync.py --unit Px-Uy
```

> 注意：`pre-freeze-sync.py` 只覆盖机械前置同步与 `freeze-check.py`，**不等于完成 FREEZE**；
> 若该单元 `有UI = ✓` 或 `有可观测 = ✓`，仍必须显式执行对应的 `ui-spec-check.py --mode freeze` / `obs-check.py --mode freeze`，通过后才能进入冻结产出命令。

一键脚本执行顺序（前 4 步 Fail-Closed，第 5 步警告不阻断）：

| 步骤 | 脚本 | 失败行为 |
|------|------|---------|
| 1/5 | `sync-intent-topology.py` | 阻断 |
| 2/5 | `sync-path-card.py --unit Px-Uy` | 阻断 |
| 3/5 | `sync-placeholders.py` | 阻断 |
| 4/5 | `freeze-check.py --unit Px-Uy` | 阻断 |
| 5/5 | `coverage-check.py --sync` | 警告，不阻断 |

等同于依次运行（手动分步调试时使用）：

```bash
python coding-instructions/scripts/sync-intent-topology.py
python coding-instructions/scripts/sync-path-card.py --unit Px-Uy
python coding-instructions/scripts/sync-placeholders.py
python coding-instructions/scripts/freeze-check.py --unit Px-Uy
# 必须：同步盘点表状态列（FREEZE 后盘点表必须与 DEV-STATE 一致）
python coding-instructions/scripts/coverage-check.py --sync
# 若有UI：必须显式补跑（pre-freeze-sync.py 不代替）
python coding-instructions/scripts/ui-spec-check.py --unit Px-Uy --mode freeze
# 若有可观测：必须显式补跑（pre-freeze-sync.py 不代替）
python coding-instructions/scripts/obs-check.py --unit Px-Uy --mode freeze
```

必须明确回答 YES 的事项：

1. 真实入口已确认
2. 所有必要既有文件已修改
3. 注入 / 注册 / 挂载 / 订阅已完成
4. 无未登记占位符
5. schema / enum / contract / payload 一致
6. 至少 1 条 Activation Test 已达到最低级别
7. 核心路径覆盖率达到 80%
8. 无明显安全风险
9. （有UI单元）`ui-spec-check.py --mode freeze` 输出为 PASS
10. （有可观测单元）`obs-check.py --mode freeze` 输出为 PASS

FREEZE 产出命令：

```bash
# 先检查 DEV-STATE 当前状态；若已是 frozen，禁止重复执行 state-update frozen
# （重复冻结只会污染 frozen_files / OP-LOG，应改为人工核对 BUILD-MANIFEST 与盘点表）
python coding-instructions/scripts/state-update.py --unit Px-Uy --status frozen --frozen-files <路径>
python coding-instructions/scripts/build-manifest-append.py --unit Px-Uy
```

进入上述命令前，必须额外确认：

1. `DEV-STATE.yaml` 中该 unit 当前不是 `frozen`
2. `PATH-CARD` 的 `Actual Touched Files` 已人工核对，不含目录项/说明文字/脏行
3. `ui-spec-check.py --mode freeze`（有UI时）或 `obs-check.py --mode freeze`（有可观测时）已经显式 PASS

---

## Cross-file 联动

三段制：

```text
[SPEC] 查拓扑 → [IMPL] 记实触文件 → [FREEZE] 三向 Diff
```

初始化拓扑：

```bash
python coding-instructions/scripts/scaffold.py --what intent-topology
```

查询拓扑：

```bash
python coding-instructions/scripts/sync-intent-topology.py
python coding-instructions/scripts/intent-query.py --spec _dev/phases/{Px}/specs/Px-Uy-SPEC.md
python coding-instructions/scripts/intent-query.py --intents add_service add_persistent_field
```

拓扑维护铁律：

1. `anchor_mapping` 不允许长期为空。
2. `intent-query.py` 默认 Fail-Closed：锚点未映射到具体文件即阻断。
3. `_dev/INTENT-TOPOLOGY.yaml` 的 `anchor_mapping.<anchor>.files` 必须维护为项目真实文件路径。
4. `sync-intent-topology.py` 只能基于文件系统做启发式推断，**推断结果为目录（以 `/` 结尾）时视为未完成**，必须人工替换为真实接线文件后才能推进；`anchor_mapping` 的准确性由人工负责，不由脚本保证。
5. `anchor_mapping` 的**初始填写必须基于 Step C+ 的接线架构约定**，而非等待 `sync` 推断后补填；`sync` 的职责是发现架构演进后新增的文件，不是替代前置系统设计。架构发生演进时（如引入 HTTP 层、数据库层），负责人必须在对应 Phase Gate 时主动更新受影响的锚点。

标准意图：

- `add_service`
- `add_persistent_field`
- `add_event_flow`
- `add_ui_status_flow`

三向 Diff：

1. 拓扑候选 vs SPEC 草表
2. SPEC 草表 vs 实际触达文件
3. 拓扑候选 vs 实际触达文件

第 3 组是硬阻塞。

---

## Session 启动与结束

### 启动

```bash
python coding-instructions/scripts/session-start.py --strict
```

脚本负责：CHECKPOINT 验证、状态读取、BUILD-MANIFEST 基线检查、护栏测试。

额外硬校验：
- `protocol-guard.py` 检查协议白名单与状态结构
- `current_state` 字段完整性校验
- `_dev/` 非白名单产物阻断

你只需要：

1. 阅读输出
2. 声明本次目标
3. 声明冻结承诺

### 结束

```bash
python coding-instructions/scripts/session-end.py --next-action "继续 Px-Uy IMPL"
```

或：

```bash
python coding-instructions/scripts/session-end.py --next-action "开始 Px-Uy+1 SPEC" --events "Px-Uy FREEZE 完成"
```

---

## Phase Gate

前置检查：

```bash
python coding-instructions/scripts/coverage-check.py --sync --phase Px
python coding-instructions/scripts/consensus-coverage.py
```

> `--sync` 先从 DEV-STATE 回写状态列，再输出盘点报告；若只查看不写回可用 `--sync --dry-run`。

冻结总结：

```bash
python coding-instructions/scripts/scaffold.py --what frozen-summary --phase Px
```

生成 gate 测试（正确时机）：

```bash
# ① 当前阶段（Px）最后一个单元 FREEZE 后，立即生成封口 gate（gate.py 的唯一前置条件）
python coding-instructions/scripts/gate-gen.py --phase Px --complete

# ② 生成下一阶段入口 gate（后置验证，gate --execute 之后才能 GREEN）
python coding-instructions/scripts/gate-gen.py --phase Px+1

# ③ 下一阶段（Px+1）最后一个单元 FREEZE 后，再生成封口 gate — 禁止提前生成
# python coding-instructions/scripts/gate-gen.py --phase Px+1 --complete
```

门控执行：

```bash
python coding-instructions/scripts/gate.py --from Px --to Px+1           # 干运行
python coding-instructions/scripts/gate.py --from Px --to Px+1 --execute  # 执行切换
```

如需手动推进下一单元：

```bash
python coding-instructions/scripts/state-update.py --unit Px+1-U1 --status not-started
```

Gate 双语义与执行顺序：

| Gate 文件 | 语义 | 生成时机 | 在 gate.py 中的角色 |
|-----------|------|---------|-------------------|
| `test_px_complete_gate.py` | 封口 gate：Px 全部完成 | Px 最后单元 FREEZE 后 | **前置强制**，缺失则硬阻断 |
| `test_px1_gate.py` | 入口 gate：已进入 Px+1 | 准备切换前生成 | **后置验证**，`--execute` 后才能 GREEN |
| `test_px1_complete_gate.py` | Px+1 封口 gate | Px+1 最后单元 FREEZE 后 | **禁止提前生成** |

> **铁律**：`test_px_complete_gate.py` 缺失 → `gate.py` 硬阻断，禁止切换。
> `test_px1_gate.py` 在 `gate --execute` 之前必然 RED，这是正确初态，不代表异常。

---

## 提示词生成

```bash
python coding-instructions/scripts/prompt-gen.py --list
python coding-instructions/scripts/prompt-gen.py --template C1
python coding-instructions/scripts/prompt-gen.py --template C2
python coding-instructions/scripts/prompt-gen.py --template C3
python coding-instructions/scripts/prompt-gen.py --template C4
python coding-instructions/scripts/prompt-gen.py --template C5
python coding-instructions/scripts/prompt-gen.py --template C6
python coding-instructions/scripts/prompt-gen.py --template C7
```

---

## 完成判定

只有同时满足以下条件，Unit 才能视为 `complete(frozen)`：

1. 共识已定义
2. SPEC 完整
3. PATH-CARD 完整
4. 护栏测试有效
5. 激活测试有效且达标
6. 接线完成
7. Cross-file 第 3 组无阻塞
8. migration / schema / contract 已同步
9. 占位债务已清零或合法登记
10. DEV-STATE 与 BUILD-MANIFEST 已更新

---

## 方法论局限性

1. 冻结是流程约束，不是硬技术锁。
2. SPEC 审核质量决定方法论上限。
3. 覆盖率 80% 面向核心路径，不是全仓 100%。
4. 当前版本不支持多 Workstream 并行模式。