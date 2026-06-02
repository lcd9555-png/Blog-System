---
unit: P0-U1
phase: P0
status: spec
spec_author: Codex
created_at: 2026-04-03T00:00:00Z
---

# P0-U1 简易博客系统全链路 MVP SPEC

## ① 元数据

- unit: `P0-U1`
- 目标：在空仓库内建立满足 PRD/TRD 的博客系统主链路，覆盖认证、文章、评论、分类、后台统计与审计日志

## ② 接口签名

```python
class AuthService:
    def register_user(username: str, password: str, confirm_password: str) -> User: ...
    def login_user(username: str, password: str, remember_me: bool) -> tuple[User, str, str | None]: ...
    def rotate_refresh_token(raw_token: str) -> tuple[User, str, str]: ...
    def change_password(user: User, old_password: str, new_password: str, confirm_new_password: str) -> None: ...

class BlogService:
    def publish_article(user: User, title: str, content: str, category_id: int) -> Article: ...
    def edit_article(user: User, article_id: int, title: str, content: str, category_id: int) -> Article: ...
    def delete_article(user: User, article_id: int) -> None: ...
    def publish_comment(user: User, article_id: int, content: str) -> Comment: ...
    def delete_comment(user: User, comment_id: int) -> None: ...
```

## ③ 禁止清单

- 禁止绕过 `/api/v1/*` 真实 HTTP 入口，直接用服务函数冒充链路完成
- 禁止返回非统一 JSON 结构
- 禁止未鉴权情况下访问写接口
- 禁止把登录失败锁定逻辑写在前端

## ④ 反例代码

```python
def publish_article_without_auth(service, payload):
    # 错误示例：直接绕过 HTTP 入口和鉴权
    return service.publish_article(None, payload["title"], payload["content"], payload["category_id"])
```

## ⑤ 盘点表登记

- FC-P0-01 用户注册/登录/退出/改密
- FC-P0-02 文章发布/编辑/删除/列表/详情
- FC-P0-03 分类公开列表与后台 CRUD
- FC-P0-04 评论发布/删除/列表
- FC-P0-05 后台统计/用户管理/审计日志

## ⑥ change_intents

change_intents:
  - add_service
  - add_persistent_field
  - add_event_flow
  - add_ui_status_flow

## Observability Contract
```yaml
observability:
  trigger: "用户注册、登录、文章发布、评论发布、用户禁用等关键写操作发生时"
  audit_events:
    - id: AUD01
      event_name: user_register
      trigger: "用户注册成功"
      required_fields: [actor_id, target_type, target_id]
      test_fn: test_p0_u1_http_flow_register_login_publish_comment_and_admin_dashboard
    - id: AUD02
      event_name: article_publish
      trigger: "文章发布成功"
      required_fields: [actor_id, target_type, target_id]
      test_fn: test_p0_u1_http_flow_register_login_publish_comment_and_admin_dashboard
  metrics: []
  log_rules:
    - id: LOG01
      scenario: "关键写操作成功"
      level: INFO
      required_fields: [event_type, actor_id, target_id, trace_id]
      test_fn: test_p0_u1_http_flow_register_login_publish_comment_and_admin_dashboard
```

## Cross-file Impact 草表

| 文件 / 模式 | 原始意图 | 来源层 | 是否必须修改 | 备注 |
|------------|---------|--------|------------|------|
| `app/__init__.py` | add_service | 层二锚点 | 是 | 应用入口、蓝图注册、默认种子 |
| `run.py` | add_service | 层二锚点 | 是 | 开发启动入口 |
| `app/models/entities.py` | add_persistent_field | 层二锚点 | 是 | 用户、文章、评论、分类、刷新令牌、审计日志模型 |
| `db/mysql_schema.sql` | add_persistent_field | 层二锚点 | 是 | MySQL 建表与索引基线 |
| `app/services/auth_service.py` | add_service | 层二锚点 | 是 | 认证与登录锁定 |
| `app/services/blog_service.py` | add_service | 层二锚点 | 是 | 文章/评论/分类业务 |
| `app/services/admin_service.py` | add_service | 层二锚点 | 是 | 后台统计与用户管理 |
| `app/services/audit_service.py` | add_event_flow | 层二锚点 | 是 | 审计日志写入与文件日志 |
| `app/api/public.py` | add_service | 层二锚点 | 是 | 公开接口与写接口入口 |
| `app/api/user.py` | add_service | 层二锚点 | 是 | 用户认证入口 |
| `app/api/admin.py` | add_service | 层二锚点 | 是 | 后台接口入口 |
| `app/pages.py` | add_ui_status_flow | 层二锚点 | 是 | 页面真实路由 |
| `templates/base.html` | add_ui_status_flow | 层二锚点 | 是 | 公共导航与提示容器 |
| `static/js/app.js` | add_ui_status_flow | 层二锚点 | 是 | 页面状态流转与 API 接线 |
| `scripts/backup.sh` | add_service | 层外追加 | 否 | 备份实施资产 |
| `scripts/restore.sh` | add_service | 层外追加 | 否 | 恢复实施资产 |
| `tests/guardrails/test_p0_u1_guardrails.py` | add_persistent_field | 层二锚点 | 是 | 协议与业务护栏 |
| `tests/activate/test_p0_u1_activation.py` | add_service | 层外追加 | 是 | HTTP 激活证明 |
