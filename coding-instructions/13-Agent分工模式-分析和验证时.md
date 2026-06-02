---
unit: "13"
title: Agent 分工模式
version: v2.4
stage: optional
depends: ["00-核心原则", "01-开发协议", "30-阶段门控"]
provides: [并行分析, 并行验证, Orchestrator职责, Worker约束, 汇报格式]
context_budget: ~600 tokens
---

# 13 Agent 分工模式（SPEC 准备 / FREEZE 验证 / Phase Gate 时可选启用）

> 本文件是**可选加速层**，不改变五步协议的串行结构和人工卡点。  
> 仅在 **只读分析** 和 **并行验证** 两种场景拆分 agent，不允许并行写代码或并行推进原子单元。

---

## 基本约束（执行前必读）

```
✅ 允许并行：只读扫描 / 静态分析 / 验证检查 / 脚本运行
❌ 禁止并行：写代码 / 修改 DEV-STATE.yaml / 推进原子单元状态 / 等待同一人工卡点的两个 agent
```

**禁止并行写同一 Phase 内不同原子单元的原因**：
- DEV-STATE.yaml 并发写冲突
- 护栏测试互相依赖（A 单元测试依赖 B 单元未冻结的接口）
- 两个 agent 同时等待人工审批，无法串联处理

**正确的跨单元并行粒度**：跨 Phase 或跨完全独立模块（无共享接口、无共享状态）。

---

## Orchestrator / Worker 职责边界

| 角色 | 职责 | 限制 |
|------|------|------|
| **Orchestrator**（主 agent） | 持有完整上下文、做决策、写文件、推进状态、等待人工卡点 | 同时只能有一个 Orchestrator |
| **Worker**（子 agent） | 执行单一只读任务、产出结构化报告、返回 Orchestrator | 不得修改任何文件、不得推进状态 |

**Worker 汇报格式**（防止上下文污染，返回内容必须结构化）：

```
## [Worker 名称] 报告
状态: ✅ PASS / ❌ FAIL / ⚠️ WARNING
摘要: {1-2 句核心发现}
详情:
  - {条目1}
  - {条目2}
阻塞项: {若有，列出需要 Orchestrator 处理的项目，否则写"无"}
```

> ⚠️ Worker 不得在报告中包含代码实现建议或架构决策 —— 这些属于 Orchestrator 职责。

---

## 场景一：SPEC 准备阶段并行分析

**触发时机**：主 agent 准备撰写某原子单元的 SPEC 之前，信息收集阶段。

**串行流程中的当前瓶颈**：主 agent 需要依次读架构文档 → 查意图拓扑 → 扫共识约束 → 查盘点表，这些操作全部只读，互不依赖。

### 并行分叉（3 个 Worker 同时启动）

```
Orchestrator
    ├── Worker A：架构约束扫描
    │     任务：读架构文档 + .instructions.md，提取与本单元相关的共识编号和约束
    │     产出：相关 CONS 编号列表 + 对本单元的约束摘要
    │
    ├── Worker B：意图拓扑查询
    │     任务：运行 intent-query，展开联动候选文件
    │     命令：python coding-instructions/scripts/intent-query.py --intents <意图列表>
    │     产出：Cross-file Impact 候选清单（可直接粘贴入 SPEC）
    │
    └── Worker C：盘点表冲突检查
          任务：扫描功能覆盖盘点表，检查本单元涉及的功能点是否已归属、有无重复登记
          命令：python coding-instructions/scripts/coverage-check.py
          产出：相关功能行的状态 + 是否存在归属冲突
```

**Orchestrator 汇总后动作**：合并三份报告 → 撰写 SPEC → 进入正常 Step 1 ⏸️ 人工审核。

**节省的时间**：3 个只读操作从串行变并行，SPEC 准备时间约减少 50%。

---

## 场景二：FREEZE 前并行验证

**触发时机**：IMPL 完成、准备执行 FREEZE 八项核查之前。

**分叉逻辑**：八项检查中，①~⑥ 由脚本和 Orchestrator 处理，⑦（覆盖率）和 ⑧（安全）可并行交给专项 Worker。

### 并行分叉（2 个 Worker 同时启动）

```
Orchestrator（负责核查 ①~⑥，运行 freeze-check.py）
    │
    ├── Worker D：覆盖率检查（对应 FREEZE 第 7 项）
    │     任务：统计本单元核心路径的测试覆盖率
    │     方法：
    │       1. 列出本单元的核心业务函数（从 SPEC 接口签名提取）
    │       2. 扫描 tests/ 中是否存在从真实入口覆盖这些函数的测试
    │       3. 估算覆盖比例（有无 pytest-cov 均可）
    │     产出：覆盖率估算 + 未覆盖核心路径列表
    │     阻塞条件：核心路径覆盖率 < 80%
    │
    └── Worker E：安全检查（对应 FREEZE 第 8 项）
          任务：扫描本单元新增/修改代码的安全风险
          检查清单（逐项）：
            □ 用户输入是否有校验（类型/长度/格式）
            □ 权限检查是否在入口处执行（不可在服务层内部才检查）
            □ 敏感数据（密钥、token、PII）是否可能出现在日志/响应体中
            □ SQL 语句是否使用参数化查询（无字符串拼接）
            □ 文件路径是否有路径穿越防护（参考 D.2）
            □ 外部输入是否可能触发命令注入
          产出：风险等级（PASS / WARNING / BLOCK）+ 具体风险条目
          阻塞条件：任意一项为 BLOCK 级
```

**Orchestrator 汇总规则**：
- Worker D 或 Worker E 任一返回阻塞项 → **停止 FREEZE**，告知用户具体阻塞原因
- 全部 ✅ → 合并进 freeze-check.py 输出，统一展示给用户后进入 ⏸️ 人工确认

---

## 场景三：Phase Gate 并行前置检查

**触发时机**：执行 `gate.py --from Px --to Px+1` 之前的前置验证。

**当前串行操作**：
```bash
python coding-instructions/scripts/coverage-check.py --phase Px    # 顺序1
python coding-instructions/scripts/consensus-coverage.py            # 顺序2
pytest tests/guardrails/shared/test_dev_state_health.py             # 顺序3
```

**并行分叉（3 个 Worker 同时运行）**：

```
Orchestrator
    ├── Worker F：运行 coverage-check.py --phase Px
    │     产出：未完成功能行列表 + 技术债迁移建议
    │
    ├── Worker G：运行 consensus-coverage.py
    │     产出：未覆盖共识编号列表
    │
    └── Worker H：运行 pytest tests/guardrails/shared/test_dev_state_health.py
          产出：DEV-STATE 健康检查结果（文件大小 / 禁止字段 / 冷存储完整性）
```

**汇总规则**：三份报告全部 ✅ → 继续执行 `gate.py --execute`；任一 ❌ → 停止，告知对应 Worker 的阻塞详情。

---

## 禁止模式速查

| 模式 | 原因 |
|------|------|
| 两个 Worker 同时修改同一 YAML / MD 文件 | 写冲突，后写者覆盖先写者结果 |
| Worker 在报告中直接给出代码实现 | 绕过 Orchestrator 的决策权，可能引入未经 SPEC 约束的实现 |
| 并行推进同一 Phase 内多个原子单元 | 护栏测试相互污染，DEV-STATE 状态竞争 |
| Worker 持有跨任务的持久上下文 | Worker 应无状态，每次任务后上下文丢弃 |
| Orchestrator 等待 Worker 期间自行推进写操作 | 可能导致 Worker 报告基于过时状态 |

---

## 快速参考：何时启用

| 场景 | 使用场景编号 | 预期收益 |
|------|------------|---------|
| SPEC 前信息收集慢 | 场景一 | 准备时间减少 ~50% |
| FREEZE 验证项多、单元较大 | 场景二 | 覆盖率+安全检查同步完成 |
| Phase Gate 前置检查耗时 | 场景三 | 3 项检查从串行变并行 |
| 正常小单元开发 | 不启用 | 串行足够，无需分叉开销 |
