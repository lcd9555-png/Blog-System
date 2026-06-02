# PATH-CARD-P0-U1

## Entry
- `GET /`
- `POST /api/v1/user/register`
- `POST /api/v1/user/login`
- `POST /api/v1/article/publish`
- `POST /api/v1/comment/publish`
- `GET /api/v1/admin/dashboard`

## Execution Path
- browser -> Flask page route -> static JS -> `/api/v1/*` route -> auth middleware -> service -> SQLAlchemy model -> JSON response

## Wiring Points
- `app/__init__.py`: 注册 `public_api` / `user_api` / `admin_api` / `pages`
- `app/middleware/request_context.py`: Access Token 解码并装配 `g.current_user`
- `static/js/app.js`: 页面初始化、请求发送、分页和表单提交流转

## 必须修改的既有文件
- `coding-instructions/scripts/session-start.py`
- `coding-instructions/scripts/state-update.py`
- `_dev/DEV-STATE-SCHEMA.yaml`
- `_dev/INTENT-TOPOLOGY.yaml`

## Activation Proof
- `test_p0_u1_http_flow_register_login_publish_comment_and_admin_dashboard`

## change_intents
change_intents:
  - add_service
  - add_persistent_field
  - add_event_flow
  - add_ui_status_flow

## Activation Contract
```yaml
activation_entry_type: http_route
minimum_activation_level: L2
forbidden_test_shortcuts:
  - direct_import_as_first_call
  - repository_direct_call_without_route
  - hardcoded_ui_state_without_store
```

## Actual Touched Files
- _dev/DEV-STATE-SCHEMA.yaml
- _dev/INTENT-TOPOLOGY.yaml
- _dev/RESUME-PROTOCOL.md
- _dev/phases/P0/PATH-CARD-P0-U1.md
- _dev/phases/P0/specs/P0-U1-blog-mvp.spec.md
- _dev/共识编号表.md
- _dev/功能覆盖盘点表.md
- app/__init__.py
- app/api/admin.py
- app/api/public.py
- app/api/user.py
- app/config.py
- app/extensions.py
- app/middleware/request_context.py
- app/models/__init__.py
- app/models/entities.py
- app/pages.py
- app/schemas/api.py
- app/services/admin_service.py
- app/services/audit_service.py
- app/services/auth_service.py
- app/services/blog_service.py
- app/utils/pagination.py
- app/utils/responses.py
- app/utils/security.py
- app/utils/validators.py
- coding-instructions/scripts/session-start.py
- coding-instructions/scripts/state-update.py
- db/mysql_schema.sql
- docs/performance_test_report.md
- docs/recovery_drill_log.md
- pyproject.toml
- run.py
- scripts/backup.sh
- scripts/restore.sh
- static/css/site.css
- static/js/app.js
- static/js/store.js
- templates/admin_article.html
- templates/admin_audit.html
- templates/admin_category.html
- templates/admin_comment.html
- templates/admin_index.html
- templates/admin_user.html
- templates/article_detail.html
- templates/base.html
- templates/change_password.html
- templates/index.html
- templates/login.html
- templates/personal_center.html
- templates/publish_article.html
- templates/register.html
- tests/activate/test_p0_u1_activation.py
- tests/conftest.py
- tests/guardrails/test_p0_u1_guardrails.py
