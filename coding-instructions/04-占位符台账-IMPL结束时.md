---
unit: U0v24-PL
title: 占位符台账
version: v2.4
stage: dev
depends: [U0v24]
provides: [受管格式, LEDGER三护栏, LEDGER模板, Gate四项核查]
context_budget: ~500 tokens
---

# 04 占位符台账（IMPL 结束 / FREEZE 时加载）

> 前置：`00-核心原则` | 核心目标：**占位符不是可选项，是必须系统性追踪的显式债务**

---

## 受管格式规范

**唯一合法格式**：`TODO[PH-xxxx]`（四位字母数字 ID）

```python
# ✅ 合法
# TODO[PH-0012] 待实现：用户权限校验逻辑
result = None  # TODO[PH-0013] 临时返回空值，待连接真实存储

# ❌ 禁止（裸词，触发护栏失败）
# TODO: 待实现
# FIXME 临时跳过
# placeholder
# TODO 待补充
```

> PH-ID 由工具自动分配（IMPL 结束时批量），**禁止 LLM 自行编造 ID**。

---

## IMPL 结束三护栏扫描（离开 IMPL 前必须全部通过）

> **脚本入口**（推荐）：`python coding-instructions/scripts/scan-placeholders.py`  
> 自动执行以下三个护栏扫描，输出 PASS/FAIL 及违规位置。无需 LLM 逐行目视检查。

| 护栏 | 检查逻辑 |
|------|----------|
| **护栏 1** 无裸词 | 正则匹配 `TODO/FIXME/HACK/PLACEHOLDER` 且不带 `[PH-` 前缀则失败 |
| **护栏 2** ID 已注册 | 代码中每个 `PH-xxxx` 必须在 LEDGER `entries` 中有对应条目 |
| **护栏 3** 无幽灵条目 | LEDGER 中 status=open 但代码中已无该 ID 则失败 |

> 详细判断逻辑见 `coding-instructions/scripts/scan-placeholders.py` 源码。

---

## PLACEHOLDER-LEDGER.yaml 初始化

```
python coding-instructions/scripts/scaffold.py --what placeholder-ledger   # 生成初始 LEDGER 文件
```

字段说明：`id`（四位）/ `status`（open|closed）/ `phase` / `file` / `line` / `description` / `resolution`（关闭时必填）

---

## Phase Gate 台账四项核查

在阶段门控（Gate）时，LEDGER 不允许 LLM 目视核查，必须作为工具硬输入：

| # | 检查项 | 触发阻塞条件 |
|---|--------|-------------|
| G1 | **过期 Open 条目** | 当前阶段产生的 open 条目超过承诺交付期限 |
| G2 | **脏关闭条目** | `closed_at` 已填但 `resolution` 为空 |
| G3 | **幽灵条目** | status=open 但代码中已无该 PH-ID（护栏 3 应提前拦截） |
| G4 | **当前阶段残留** | 当前 phase 仍有 open 条目，且未在 SPEC 中声明为跨阶段债务 |

> G4 的"跨阶段债务"必须在 SPEC 中显式列出并标注预期关闭阶段；不得无声留存。

