---
unit: U0v24-DP
title: 开发协议
version: v2.4
stage: dev
depends: [U0v24, U0v24-WP, U0v24-CF, U0v24-PL]
provides: [五步协议, SPEC模板, PATH步骤, TEST规则, IMPL规则, FREEZE六项核查, 持久化绑定]
context_budget: ~700 tokens
---

# 01 开发协议（SPEC / TEST / IMPL / FREEZE 时加载）

> 前置：`00-核心原则` | 状态机：`not-started → spec → path → test → impl → wired → complete(frozen)`

---

## 五步协议总览

```
Step 1: SPEC  →  Step 2: PATH  →  Step 3: TEST(RED)  →  Step 4: IMPL(GREEN)  →  Step 5: FREEZE
  ⏸️人工审核      ⏸️人工确认        自动链式                 自动链式               ⏸️人工确认
```

每个原子单元 **3 个人工卡点**：SPEC 审核 + PATH 确认 + FREEZE 确认。

---

## Step 1: SPEC

产出：`_dev/phases/Px/specs/Px-Uy-{name}.spec.md`

**必须包含，缺一不可**：

| # | 内容 | 说明 |
|---|------|------|
| ① | 引用章节号 + 共识编号 | 架构可追溯 |
| ② | 完整接口签名 | 类名 + 公开方法 + 字段类型 |
| ③ | 禁止清单 (What NOT to do) | 逐条说明原因 |
| ④ | 反例代码 | 能让护栏测试失败的具体代码 |
| ⑤ | **`change_intents` 字段** | 声明本次变更意图（多选），查 INTENT-TOPOLOGY.yaml 生成联动候选 → `03-跨文件联动` |
| ⑥ | **Cross-file Impact 草表** | 从意图拓扑候选展开，不低于拓扑建议范围 |
| ⑦ | 盘点表行登记 | 新建 class/函数逐一核查盘点表 |

> ⚠️ `change_intents` 为空须注明原因，否则跳过意图拓扑等同于跳过 Cross-file 检查。

> **[可选] Agent 并行加速**：SPEC 撰写前，①②③④⑤⑥⑦ 所需的信息收集可拆分为 3 个只读 Worker 并行执行（共识扫描 / 意图拓扑查询 / 盘点表冲突检查）。详细分工 → [场景一](13-Agent分工模式-分析和验证时.md#场景一spec-准备阶段并行分析)。

> **脚本入口**（Step 1 完成后）：
> ```
> python coding-instructions/scripts/spec-check.py --latest        # 7 项 SPEC 完整性检查
> python coding-instructions/scripts/state-update.py --unit Px-Uy --status spec  # 推进状态
> ```

---

## Step 2: PATH

产出：`_dev/phases/{Px}/PATH-CARD-{Px-Uy}.md`（详细规范 → `02-接线合约-PATH和TEST时`）

**必须写清（6 项）**：

1. **真实入口**：HTTP / Worker / CLI / UI / Event
2. **执行路径**：入口 → 服务 → 状态 / 存储 / 输出
3. **接线点**：注入点、注册点、挂载点、订阅点、状态映射点
4. **必须修改的既有文件**：不得只列新建文件
5. **Activation Proof**：哪些 Activation Tests 能证明不是孤儿代码
6. **Activation Contract**：`activation_entry_type` / `minimum_activation_level` / `forbidden_test_shortcuts`

> 只写"新建哪些文件"而未列"必须修改哪些旧文件"，PATH 不成立。

---

## Step 3: TEST

产出：
- Guardrail Tests（护栏测试）
- Activation Tests（激活测试，规范 → `02-接线合约-PATH和TEST时`）
- RED 运行记录（必须先失败）

规则：
1. 测试名即文档：函数名描述"禁止"或"必须"的行为
2. 必须先 RED：写完立即运行，直接通过说明测试无效
3. 反例验证：SPEC 反例代码必须让护栏测试失败

---

## Step 4: IMPL

产出：
- 实现代码 + 接线修改（按 PATH-CARD 清单）
- migration / schema / contract 同步修改
- IMPL 结束时在 PATH-CARD 追加 `Actual Touched Files`（实际修改文件路径）
- 运行占位扫描三护栏（规范 → `04-占位符台账-IMPL结束时`）

> 占位符格式：只允许 `TODO[PH-xxxx]` 受管格式，禁止裸词。

> **脚本入口**（Step 4 完成后）：
> ```
> python coding-instructions/scripts/scan-placeholders.py           # 三护栏占位符扫描
> python coding-instructions/scripts/state-update.py --unit Px-Uy --status impl  # 推进状态
> ```

---

## Step 5: FREEZE

> **脚本入口**（推荐）：`python coding-instructions/scripts/freeze-check.py`  
> 自动核查 Step 2（PATH-CARD 完整性 + Activation Contract）和 Step 4（占位符三护栏）。  
> 输出 ✅/❌ 及剩余需人工确认的清单。

> **[可选] Agent 并行加速**：第 ⑦ 项（覆盖率检查）和第 ⑧ 项（安全检查）可同时交给 2 个 Worker 并行验证，主 agent 继续处理 ①~⑥。详细分工 → [场景二](13-Agent分工模式-分析和验证时.md#场景二freeze-前并行验证)。

**FREEZE 前八项核查（逐项必须明确回答 YES，否则不得 FREEZE）**:

1. **真实入口是什么？**
2. **所有必要的既有文件是否已修改？**
   Cross-file 三向 diff 无第③组硬阻塞项？（拓扑建议 vs 实际改动，锁点未触达 = 阻塞）→ `03-跨文件联动`
3. **注入 / 注册 / 挂载 / 订阅是否完成？**
4. **是否存在未登记占位符？**
   所有 PH-ID 使用受管格式，三条扫描护栏通过，无裸词残留？→ `04-占位符台账`
5. **schema / enum / contract / event payload 是否一致？**
6. **至少 1 条 Activation Test 是否从入口跑到可见效果？**
   达到 minimum_activation_level，无全局禁止捷径命中？→ `02-接线合约-PATH和TEST时`
7. **核心路径测试覆盖率是否达到 80%？**
   只计入从真实入口可达的核心业务路径，辅助工具函数不计入要求范围。
8. **是否存在明显安全风险？**
   逐项自检：用户输入是否校验 / 权限检查是否到位 / 敏感数据（密钥、PII）是否有暴露风险 / SQL 拼接或路径拼接是否存在注入可能。

产出：
- `DEV-STATE.yaml` 更新
- `BUILD-MANIFEST.md` 追加
- `PLACEHOLDER-LEDGER.yaml` 关闭相关债务
- 覆盖盘点表更新

> **脚本入口**（FREEZE 产出自动化）：
> ```
> python coding-instructions/scripts/state-update.py --unit Px-Uy --status frozen --frozen-files <文件路径>
> python coding-instructions/scripts/build-manifest-append.py --unit Px-Uy  # 从 SPEC 提取签名追加 BUILD-MANIFEST
> ```

---

## 持久化绑定规则

凡新增或修改：表 / 字段 / 索引 / 唯一约束 / 外键 / 枚举持久化值，必须满足：

1. SPEC 中声明 migration 名称或 migration 责任
2. TEST 中至少 1 条验证 schema 已生效的测试
3. IMPL 中 migration 与代码同 Unit 落地
4. FREEZE 前确认 migration 已纳入执行路径

> **铁律**：持久化变更不能作为"后续补充项"留空。

