---
unit: U0v24-WP
title: 接线合约
version: v2.4
stage: dev
depends: [U0v24]
provides: [激活测试有效性, L1L2L3分级, 最低等级表, 禁止捷径, Activation-Contract模板]
context_budget: ~700 tokens
---

# 02 接线合约（PATH / TEST / FREEZE 时加载）

> 前置：`00-核心原则` | 核心目标：**Activation Test 必须证明代码已真实接入系统，而非孤儿代码**

---

## 激活测试三条件（三条同时满足才算有效）

| # | 条件 | 不满足时的典型症状 |
|---|------|--------------------|
| ① | **入口类型匹配**：测试入口与 PATH-CARD 声明的真实入口类型相同 | 用 `import service` 直调代替 HTTP 路由入口 |
| ② | **穿越既有文件边界**：测试执行路径必须经过至少一个项目中已存在的 routing / App / main / event-bus 文件 | 全部调用在新建文件内闭环 |
| ③ | **可见效果**：有可观测输出（HTTP 响应状态 / 数据库写入 / 状态变量变化 / UI 组件渲染） | 孤立 unit test 无任何副作用断言 |

---

## 激活分级

| 级别 | 名称 | 定义 |
|------|------|------|
| L1 | Wiring | 调用从目标代码外部发起，穿越至少一条注册/注入边界，有可见副作用 |
| L2 | Flow | 在 L1 基础上，经过完整的业务流程路径（路由 → 服务 → 存储/输出） |
| L3 | System | 在 L2 基础上，跨多个 Unit 或跨进程边界（如 E2E 或集成测试） |

---

## 最低激活等级要求（按接线对象类型）

| 接线对象类型 | 最低级别 | 说明 |
|--------------|---------|------|
| 新路由 / API Endpoint | **L2** | 必须从注册路由的入口发起，穿越完整业务流程至响应或存储 |
| Worker / 后台任务 | **L2** | 必须从 Worker 注册或调度入口发起 |
| `app.state` / 全局状态 | **L1 + 路由触发** | 要求从路由或事件触发，不可直接赋值后断言 |
| EventBus 注册/订阅 | **L1** | 必须发布事件后断言订阅者响应，不可直接调用 handler |
| UI 状态 Store | **L1** | 必须从组件渲染路径触发 store 变更 |
| DB Migration | **L2** | 必须运行 migration 后，通过应用层 API 验证 schema 已生效 |

---

## 全局禁止捷径

以下模式直接触发 Activation Test 无效判定，**一律禁止**：

| 禁止捷径 ID | 模式描述 |
|-----------|----|
| `direct_import_as_first_call` | `from module import service; service.method(...)` — 绕过路由/注册入口直接调用服务 |
| `repository_direct_call_without_route` | 对 Repository 的直接调用未经过任何路由或应用层入口 |
| `reducer_direct_call_without_render` | 直接调用 reducer 函数而不经过组件渲染或 dispatch 路径 |

> ⚠️ 单元级附加禁止捷径可在 PATH-CARD `Activation Contract` 中额外声明。

---

## PATH-CARD Activation Contract 模板

PATH-CARD 文件中必须包含以下块：

```yaml
## Activation Contract
activation_entry_type: [http_route | worker | event | ui_component | cli]
minimum_activation_level: [L1 | L2 | L3]
forbidden_test_shortcuts:
  - direct_import_as_first_call        # 全局禁止，必填
  - repository_direct_call_without_route   # 全局禁止，必填
  - [单元专属禁止捷径（如有）]
```

**FREEZE 前核查（对应 FREEZE 第 6 项）**：
- [ ] 至少 1 条 Activation Test 从声明的入口类型发起
- [ ] 达到 `minimum_activation_level` 要求
- [ ] 无 `forbidden_test_shortcuts` 中任何模式命中
- [ ] 三条有效性条件（入口/穿越/效果）同时满足

---

## 激活测试写法示例

### ❌ 无效（触发 `direct_import_as_first_call`）

```python
from app.services.user import UserService
svc = UserService()
result = svc.create(...)
assert result.id is not None   # 孤儿，未穿越任何路由文件
```

### ✅ 有效（L2 级别，HTTP 路由入口）

```python
def test_create_user_via_route(client):
    """必须通过 HTTP 路由触发 UserService，不得直接调用"""
    response = client.post("/api/users", json={...})
    assert response.status_code == 201
    assert db.query(User).filter_by(email=...).count() == 1
```

