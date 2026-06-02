# FROZEN-ARCHIVE/HISTORY 日志格式示例

> 所有日志存储在 `_dev/FROZEN-ARCHIVE/HISTORY/` 目录  
> 按类型分别存储，支持实时追加与 GZIP 压缩

---

## 1. test-execution-log.jsonl

**格式**：每行一条完整 JSON 记录（JSONL）  
**用途**：每次护栏测试运行的原子记录，用于性能分析与趋势追踪  
**压缩**：支持 GZIP，压缩率 ~80%  
**查询**：`jq '.unit == "P0-U1"' test-execution-log.jsonl`

### 示例

```jsonl
{"timestamp": "2026-03-20T10:30:00Z", "unit": "P0-U1", "test_file": "tests/guardrails/test_p0_u1.py", "passed": 8, "failed": 0, "duration_sec": 0.32, "coverage_pct": 95}
{"timestamp": "2026-03-21T14:15:00Z", "unit": "P0-U2", "test_file": "tests/guardrails/test_p0_u2.py", "passed": 14, "failed": 0, "duration_sec": 0.45, "coverage_pct": 92}
{"timestamp": "2026-03-22T11:45:00Z", "unit": "P0-U3", "test_file": "tests/guardrails/test_p0_u3.py", "passed": 6, "failed": 0, "duration_sec": 0.18, "coverage_pct": 98}
{"timestamp": "2026-03-24T09:20:00Z", "unit": "P0-U4", "test_file": "tests/guardrails/test_p0_u4.py", "passed": 7, "failed": 0, "duration_sec": 0.22, "coverage_pct": 91}
{"timestamp": "2026-03-26T16:00:00Z", "unit": "P0-U5", "test_file": "tests/guardrails/shared/test_dev_state_health.py", "passed": 22, "failed": 0, "duration_sec": 0.58, "coverage_pct": 100}
```

### 字段说明

| 字段 | 类型 | 说明 |
|------|------|------|
| `timestamp` | ISO8601 | UTC 时间戳 |
| `unit` | str | 单元名 (P0-U1) 或全局 (shared) |
| `test_file` | str | 相对于项目根的测试文件路径 |
| `passed` | int | 通过的测试数 |
| `failed` | int | 失败的测试数 |
| `duration_sec` | float | 运行时长（秒） |
| `coverage_pct` | int | 代码覆盖率百分比（可选） |

---

## 2. session-execution-log.jsonl

**格式**：每行一条完整 JSON 记录（JSONL）  
**用途**：每个 LLM Session 的摘要，用于工作流审计  
**频率**：Session 结束时追加 1 条  
**查询**：`jq '.status == "frozen"' session-execution-log.jsonl | wc -l`

### 示例

```jsonl
{"session_id": "sess-p0-u1-20260320", "started_at": "2026-03-20T10:00:00Z", "ended_at": "2026-03-20T10:30:00Z", "phase": "P0", "unit": "P0-U1", "status": "frozen", "test_passed": 8, "test_failed": 0, "files_modified": 1, "events": ["spec_approved", "test_red", "impl_green", "freeze_confirmed"]}
{"session_id": "sess-p0-u2-20260321", "started_at": "2026-03-21T13:00:00Z", "ended_at": "2026-03-21T14:15:00Z", "phase": "P0", "unit": "P0-U2", "status": "frozen", "test_passed": 14, "test_failed": 0, "files_modified": 2, "events": ["spec_approved", "test_red", "impl_green", "freeze_confirmed"]}
{"session_id": "sess-p0-u3-20260322", "started_at": "2026-03-22T10:30:00Z", "ended_at": "2026-03-22T11:45:00Z", "phase": "P0", "unit": "P0-U3", "status": "frozen", "test_passed": 6, "test_failed": 0, "files_modified": 1, "events": ["spec_approved", "test_red", "impl_green", "freeze_confirmed"]}
{"session_id": "sess-p0-u4-20260324", "started_at": "2026-03-24T08:00:00Z", "ended_at": "2026-03-24T09:20:00Z", "phase": "P0", "unit": "P0-U4", "status": "frozen", "test_passed": 7, "test_failed": 0, "files_modified": 1, "events": ["spec_approved", "test_red", "impl_green", "freeze_confirmed"]}
{"session_id": "sess-p0-u5-20260326", "started_at": "2026-03-26T15:00:00Z", "ended_at": "2026-03-26T16:00:00Z", "phase": "P0", "unit": "P0-U5", "status": "frozen", "test_passed": 22, "test_failed": 0, "files_modified": 1, "events": ["spec_approved", "test_red", "impl_green", "freeze_confirmed", "cold_data_migrated"]}
```

### 字段说明

| 字段 | 类型 | 说明 |
|------|------|------|
| `session_id` | str | 唯一 Session ID，格式 `sess-{phase}-{unit}-{date}` |
| `started_at` | ISO8601 | Session 启动时间 |
| `ended_at` | ISO8601 | Session 结束时间 |
| `phase` | str | Phase 名称 (P0 ~ P4) |
| `unit` | str | 单元名 (P0-U1) |
| `status` | enum | 最终状态：not-started / spec / test / impl / frozen |
| `test_passed` | int | 护栏测试通过数 |
| `test_failed` | int | 护栏测试失败数 |
| `files_modified` | int | 本 Session 修改文件数 |
| `events` | list[str] | 里程碑事件 (spec_approved / test_red / impl_green / freeze_confirmed / cold_data_migrated) |

---

## 3. wiring-verification.md

**格式**：Markdown 表格  
**用途**：接线验收记录，SPEC → FREEZE 的接线验证追踪  
**频率**：FREEZE Step ② 时新增行  
**查询**：`grep "P0-U2" wiring-verification.md`

### 示例

```markdown
# Wiring Verification Log

## P0-U1: CoreSchema 定义

| 文件 | 接线位置 | 依赖方 | 验证方式 | 验证时间 | 状态 |
|-----|--------|--------|--------|--------|------|
| src/models/schema.py | - | - | 独立模块，无接线 | 2026-03-20 | ✅ |

## P0-U2: MySQL 连接

| 文件 | 接线位置 | 依赖方 | 验证方式 | 验证时间 | 状态 |
|-----|--------|--------|--------|--------|------|
| src/models/db.py | `src/api/app.py` line 15 | app.state.db | curl /health → 200 | 2026-03-21 | ✅ |

## P0-U3: EventStore

| 文件 | 接线位置 | 依赖方 | 验证方式 | 验证时间 | 状态 |
|-----|--------|--------|--------|--------|------|
| src/services/event_store.py | `src/api/routes.py` line 42 | router.post("/event") | pytest test_event_append | 2026-03-22 | ✅ |

## P0-U4: REST API

| 文件 | 接线位置 | 依赖方 | 验证方式 | 验证时间 | 状态 |
|-----|--------|--------|--------|--------|------|
| src/api/routes.py | `src/api/app.py` line 8 | app.include_router(router) | curl /event → 201 | 2026-03-24 | ✅ |

## P0-U5: 护栏测试框架

| 文件 | 接线位置 | 依赖方 | 验证方式 | 验证时间 | 状态 |
|-----|--------|--------|--------|--------|------|
| tests/guardrails/shared/test_dev_state_health.py | pytest CI | - | pytest -v 全绿 | 2026-03-26 | ✅ |
```

### 字段说明

| 列 | 说明 |
|----|------|
| 文件 | 本单元新增或修改的源文件 |
| 接线位置 | 需要接线的已有文件 + 行号 |
| 依赖方 | 调用本单元的组件名 |
| 验证方式 | 端到端验证方法（curl / pytest / 手工） |
| 验证时间 | FREEZE 确认时间 |
| 状态 | ✅ 通过 / ❌ 失败 / ⏳ 待验证 |

---

## 4. issues-backlog.md

**格式**：Markdown 表格  
**用途**：已关闭 Issue 汇总，用于模式识别  
**频率**：Unit FREEZE 时新增行（可选）  
**查询**：`grep "高" issues-backlog.md | wc -l`

### 示例

```markdown
# Issues Backlog

| 所属单元 | 问题描述 | 严重度 | 解决方式 | 解决时间 | 学到什么 |
|---------|---------|--------|--------|--------|---------|
| P0-U1 | dataclass frozen 但字段类型不哈希 | 高 | 改为 tuple | 2026-03-20 10:15 | Frozen dataclass 需可哈希字段 |
| P0-U2 | DB 连接泄漏在 error path | 中 | 添加 finally 块 | 2026-03-21 13:45 | Connection pool 需完善异常处理 |
| P0-U3 | EventStore append 性能差 | 低 | 批量写 API | 2026-03-22 14:20 | 大量小事务应聚合 |
| P0-U4 | 路由冲突导致 404 | 高 | 明确 URL 前缀 | 2026-03-24 08:30 | 多个 router 需查看前缀 |
| P0-U5 | 护栏测试路径计算错 | 高 | parent×4 而非 ×3 | 2026-03-26 09:00 | 嵌套目录计数要小心 |
```

---

## 5. 查询与维护指南

### 查询历史测试通过率

```bash
# 按单元统计
jq -s 'group_by(.unit) | map({unit: .[0].unit, avg_passed: (map(.passed) | add / length)})' \
  test-execution-log.jsonl

# 按日期统计
jq -s 'group_by(.timestamp[:10]) | map({date: .[0].timestamp[:10], total_passed: map(.passed) | add})' \
  test-execution-log.jsonl
```

### 导出 Session 审计报告

```bash
# 本周冻结的单元
jq '.[] | select(.ended_at > "2026-03-24") | {unit, status, duration: .ended_at - .started_at}' \
  session-execution-log.jsonl
```

### 压缩冷数据

```bash
# 按月归档
gzip -c test-execution-log.jsonl > test-execution-log.2026-03.jsonl.gz

# 查询压缩后的数据
zcat test-execution-log.2026-03.jsonl.gz | jq '.unit'
```

---

## 6. 保留策略

| 日志文件 | 保留时长 | 压缩时机 |
|---------|--------|--------|
| test-execution-log.jsonl | 6 个月 | 每月末 |
| session-execution-log.jsonl | 12 个月 | 每季度末 |
| wiring-verification.md | 永久 | 每 Phase 末 |
| issues-backlog.md | 永久 | 实时更新 |
