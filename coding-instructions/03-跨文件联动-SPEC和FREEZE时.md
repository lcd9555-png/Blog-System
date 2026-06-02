---
unit: U0v24-CF
title: 跨文件联动
version: v2.4
stage: dev
depends: [U0v24]
provides: [意图拓扑, INTENT-TOPOLOGY结构, 三段制联动, 三向diff硬门控, 四种标准意图]
context_budget: ~600 tokens
---

# 03 跨文件联动（SPEC / FREEZE 时加载）

> 前置：`00-核心原则` | 核心目标：**消除“知道改了 A，不知道需要改 B/C”的跨文件盲区**

---

## 三段制机制总览

```
[SPEC 阶段]                [IMPL 阶段]               [FREEZE 阶段]
查询 INTENT-TOPOLOGY  →  记录实际触达文件  →  三向 Diff 硬门控
生成联动候选 + 草表         (Actual Touched Files)    ③组硬阻塞
```

---

## INTENT-TOPOLOGY.yaml 三层结构

> **脚本入口（项目初始化时生成初始拓扑文件）**：
> ```
> python coding-instructions/scripts/scaffold.py --what intent-topology
> ```

三层含义：

| 层 | 键 | 性质 | 维护时机 |
|----|-----|------|---------|
| 层一 `intent_rules` | 四种标准意图及各自的 `auto_impact_patterns` | 项目无关，初始化即有 | Phase Gate 时可按项目扩展 |
| 层二 `anchor_mapping` | patterns → 具体文件路径的映射 | 项目专属，初始化时填写 | Phase Gate 时回灌新发现 |
| 层三 `high_risk_pairs` | 易遗漏的联动文件对 | 稀疏配置，按需追加 | 每次发现联动遗漏后追加 |

---

## SPEC 阶段：意图驱动的联动候选生成

1. SPEC 中填写 `change_intents` 字段（可多选）：

   ```yaml
   change_intents:
     - add_service
     - add_persistent_field
   ```

> **脚本入口**（推荐，替代人工查阅 INTENT-TOPOLOGY）：
> ```
> python coding-instructions/scripts/intent-query.py --spec _dev/phases/{Px}/specs/Px-Uy-SPEC.md
> # 或直接指定意图：
> python coding-instructions/scripts/intent-query.py --intents add_service add_persistent_field
> ```
> 输出：三层展开候选 + 可直接粘贴的 Cross-file Impact 草表。

2. 从 `INTENT-TOPOLOGY.yaml` 层一规则取 `auto_impact_patterns`
3. 从层二锚点映射展开为具体文件路径
4. 补查层三高危文件对
5. 生成 **Cross-file Impact 草表**（不得少于拓扑建议范围）

---

## IMPL 阶段：实际触达文件记录

在 PATH-CARD 中追加 `Actual Touched Files` 块：

```yaml
## Actual Touched Files
- path: app/routers/users.py
  change_type: modified
- path: models/user.py
  change_type: modified
- path: db/migrations/003_add_user_email.sql
  change_type: created
```

---

## FREEZE 阶段：三向 Diff 硬门控

**三组 Diff**：

| 组 | 比较对象 | 说明 |
|----|---------|------|
| ① | 意图拓扑候选 vs SPEC 草表 | SPEC 是否覆盖了拓扑建议范围 |
| ② | SPEC 草表 vs 实际触达文件 | 计划文件是否全部落地 |
| ③ | **意图拓扑候选 vs 实际触达文件** | **硬阻塞**：拓扑建议的锚点文件未触达 = 强制阻塞，不得 FREEZE |

> 第③组触发时，必须说明该文件「已确认无需修改」并写明理由，经人工审核后方可移除阻塞。

---

## 常见跨文件联动遗漏模式（参考）

| 意图 | 常见遗漏文件 |
|------|-------------|
| 新增服务 | `app/main.py`（依赖注入/路由注册）|
| 新增持久化字段 | `db/migrations/` + `schemas/` 同步 |
| 新增 EventBus 事件 | EventBus 注册文件 + 订阅文件 |
| 修改 API 响应结构 | 前端 API 调用文件 + 类型定义文件 |

