---
unit: P3-U1
phase: P3
status: spec
spec_author: Codex
created_at: 2026-04-03T00:00:00Z
---

# P3-U1 后台管理工作流闭环 SPEC

## ① 元数据
- unit: `P3-U1`
- 目标：补齐后台文章、用户、分类、评论、审计页面的真实工作流闭环，覆盖搜索、过滤、分页、编辑、删除、禁用与局部刷新

## ② 接口签名

```python
def admin_article_list() -> Response: ...
def admin_user_list() -> Response: ...
def admin_category_list() -> Response: ...
def admin_comment_list() -> Response: ...
def admin_audit_list() -> Response: ...
def initAdmin() -> Promise[void]: ...
def renderAdminWorkflowPage(config: object) -> Promise[void]: ...
def renderAdminCategoryPage() -> Promise[void]: ...
```

## ③ 禁止清单

- 禁止删除或改写 P0/P1 已冻结的认证、文章、评论、审计接口语义
- 禁止后台页通过整页刷新代替局部状态刷新
- 禁止把分类编辑做成浏览器 `prompt()` 临时交互
- 禁止后台列表接口缺失 `page`、`page_size` 等分页状态，导致前端无法稳定复用分页器
- 禁止新增后台工作流却不落到真实 Flask 页面入口与现有模板

## ④ 反例代码

```python
def bad_admin_delete_flow(article_id: int) -> None:
    # 错误示例：绕过现有状态容器，直接全页刷新，且没有真正的确认/回刷流程
    client.post("/api/v1/article/delete", json={"article_id": article_id})
    window.location.reload()
```

## ⑤ 盘点表登记
- FC-P3-01 后台文章页关键词搜索、分页、编辑/删除闭环
- FC-P3-02 后台用户页关键词搜索、禁用操作与分页闭环
- FC-P3-03 后台分类页创建、编辑、删除闭环
- FC-P3-04 后台评论页筛选、删除与分页闭环
- FC-P3-05 后台审计页多条件筛选与分页闭环

## ⑥ change_intents

change_intents:
  - add_admin_workflow

## ⑦ Cross-file Impact 草表

| 文件 / 模式 | 原子意图 | 来源层 | 是否必须修改 | 备注 |
|------------|---------|--------|------------|------|
| `templates/admin_article.html` | add_admin_workflow | 层二锚点 | 是 | 文章搜索、状态容器、分页壳层 |
| `templates/admin_user.html` | add_admin_workflow | 层二锚点 | 是 | 用户搜索、状态容器、分页壳层 |
| `templates/admin_category.html` | add_admin_workflow | 层二锚点 | 是 | 创建/编辑表单、状态容器、操作列 |
| `templates/admin_comment.html` | add_admin_workflow | 层二锚点 | 是 | 评论筛选、状态容器、分页壳层 |
| `templates/admin_audit.html` | add_admin_workflow | 层二锚点 | 是 | 多条件筛选、状态容器、分页壳层 |
| `static/js/app.js` | add_admin_workflow | 层二锚点 | 是 | 后台工作流状态流转、筛选、提交、局部刷新 |
| `app/api/admin.py` | add_admin_workflow | 层二锚点 | 是 | 后台列表接口补齐分页状态 |
| `app/services/admin_service.py` | add_admin_workflow | 层二锚点 | 是 | 用户/评论/审计列表补齐分页状态与筛选适配 |
| `tests/guardrails/test_p3_u1_admin_guardrails.py` | add_admin_workflow | 层二锚点 | 是 | 后台页面壳层与 Forbidden 护栏 |
| `tests/activate/test_p3_u1_admin_activation.py` | add_admin_workflow | 层二锚点 | 是 | 管理员真实入口与接口激活测试 |
| `_dev/INTENT-TOPOLOGY.yaml` | add_admin_workflow | 层二锚点 | 是 | 新增 P3-U1 专用锚点 |
| `_dev/功能覆盖盘点表.md` | add_admin_workflow | 层二锚点 | 是 | 登记 P3-U1 功能点 |
