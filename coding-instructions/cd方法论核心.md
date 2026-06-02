指令文件通过**四层机制的层叠防御**来保障接线完整性，而不是依赖 LLM 记忆：

---

## 第一层：结构性分离 — `impl ≠ wired`

状态机强制区分两个状态：

```
impl → wired → complete(frozen)
```

- `impl`：代码写完，但**未证明可达**
- `wired`：已接入真实执行链，Activation Tests 通过

这意味着"代码存在"不等于"系统具备该能力"是一个**硬门控**，不是建议。

---

## 第二层：PATH-CARD 的强制声明

每个单元在进入 IMPL 前必须产出 PATH-CARD，强制回答：

| PATH-CARD 节 | 防止的失败 |
|---|---|
| `## 必须修改的既有文件` | 只写新文件、不接线既有入口 |
| `## Wiring Points` | 注入点不明确，靠 import 替代注册 |
| `## Activation Contract` | 绕过入口直接调用服务（捷径） |
| `## Actual Touched Files` | FREEZE 时做三向 Diff 的基准 |

`freeze-check.py` 会机械扫描这两节，**任一为空即阻断**。

---

## 第三层：INTENT-TOPOLOGY 三向 Diff

这是跨文件接线的核心防御：

```
[SPEC] 查拓扑 → [IMPL] 记实触文件 → [FREEZE] 三向 Diff
```

三向 Diff 的**第 3 组是硬阻塞**：

| Diff 组 | 比较对象 | 阻断级别 |
|---|---|---|
| 1 | 拓扑候选 vs SPEC 草表 | 警告 |
| 2 | SPEC 草表 vs 实际触达文件 | 警告 |
| **3** | **拓扑候选 vs 实际触达文件** | **硬阻断** |

意图（`add_service` / `add_event_flow` 等）会展开为**必须触达的候选文件清单**（如 `app/main.*`、`events/**`），只要 Actual Touched Files 中缺少，FREEZE 不通过。

---

## 第四层：Activation Test 强制穿越边界

Activation Test 有三条硬性条件：
1. 入口类型必须与 PATH-CARD 声明一致
2. **必须穿越至少一个既有接线文件边界**（不是只测服务内部）
3. 必须有可见效果

且明确禁止捷径：
- `direct_import_as_first_call` — 直接 import 绕过注册
- `repository_direct_call_without_route` — 绕过路由直接调数据层

`state-update.py --status wired` 的门禁会检查 activate 下是否有对应测试，否则阻断。

---

## 汇总：一个单元从"存在"到"可用"的强制路径

```
PATH-CARD 声明接线点
    ↓
INTENT-TOPOLOGY 查出必须触达的候选文件
    ↓
IMPL 时记录 Actual Touched Files
    ↓
FREEZE 时三向 Diff（第3组硬阻断）
    ↓
Activation Test 穿越真实入口边界（tests/activate/）
    ↓
state-update wired 门控（有 activate 测试才能通过）
    ↓
complete(frozen)
```

**缺口在哪**：INTENT-TOPOLOGY 的 `anchor_mapping` 需要人工维护真实文件路径。若 `anchor_mapping` 长期为空，第3组 Diff 就失去意义——这就是为什么 `intent-query.py` 默认 Fail-Closed，锚点未映射即阻断。