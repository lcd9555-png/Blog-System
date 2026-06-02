---
unit: P1-U1
phase: P1
status: spec
spec_author: Codex
created_at: 2026-04-03T00:00:00Z
---

# P1-U1 前后台页面增强 SPEC

## ① 元数据

- unit: `P1-U1`
- 目标：在现有 Flask + JS 壳层上补齐更明确的页面结构、空/错/加载态与后台快捷入口

## ② 接口签名

```python
def index_page() -> str: ...
def article_page(article_id: int) -> str: ...
def admin_index_page() -> str: ...
def loadCurrentUser() -> Promise[object | null]: ...
def initIndex() -> Promise[void]: ...
def initArticleDetail(currentUser: object | null) -> Promise[void]: ...
def initAdmin() -> Promise[void]: ...
```

## ③ 禁止清单

- 禁止删除 P0 已冻结的认证、文章、评论 API 语义
- 禁止将 UI 状态判断散落到内联脚本
- 禁止新增页面但不挂到真实 Flask 路由
- 禁止将错误提示替换成浏览器 `alert()`

## ④ 反例代码

```python
def render_error():
    # 错误示例：浏览器阻塞式提示不符合 ui-spec Forbidden
    return "<script>alert('加载失败')</script>"
```

## ⑤ 盘点表登记

- FC-P1-01 前台首页 Hero、搜索、分类导航与空态
- FC-P1-02 文章详情评论壳层与交互占位
- FC-P1-03 后台首页指标卡片与快捷入口
- FC-P1-04 前端统一错误、空态与加载文案

## ⑥ change_intents

change_intents:
  - add_ui_status_flow
  - add_service

## Cross-file Impact 草表

| 文件 / 模式 | 原始意图 | 来源层 | 是否必须修改 | 备注 |
|------------|---------|--------|------------|------|
| `templates/base.html` | add_ui_status_flow | 层二锚点 | 是 | 导航与全局提示框 |
| `templates/index.html` | add_ui_status_flow | 层二锚点 | 是 | 首页 Hero 与列表壳层 |
| `templates/article_detail.html` | add_ui_status_flow | 层二锚点 | 是 | 评论区域布局 |
| `templates/admin_index.html` | add_ui_status_flow | 层二锚点 | 是 | 快捷入口与指标区 |
| `templates/admin_article.html` | add_ui_status_flow | 层二锚点 | 是 | 列表页容器增强 |
| `templates/admin_user.html` | add_ui_status_flow | 层二锚点 | 是 | 列表页容器增强 |
| `templates/admin_category.html` | add_ui_status_flow | 层二锚点 | 是 | 分类表单与列表区 |
| `templates/admin_comment.html` | add_ui_status_flow | 层二锚点 | 是 | 评论管理壳层 |
| `templates/admin_audit.html` | add_ui_status_flow | 层二锚点 | 是 | 审计日志壳层 |
| `static/css/site.css` | add_ui_status_flow | 层外追加 | 是 | 设计令牌与样式 |
| `static/js/app.js` | add_service | 层外追加 | 是 | loading/empty/error/submitting 状态流转 |
| `tests/guardrails/test_p1_u1_ui_guardrails.py` | add_ui_status_flow | 层外追加 | 是 | UI Forbidden/结构测试 |
| `tests/activate/test_p1_u1_ui_activation.py` | add_service | 层二锚点 | 是 | 页面真实入口激活测试 |
