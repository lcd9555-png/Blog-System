# PATH-CARD-P1-U1

## Entry
- `GET /`
- `GET /article/<id>`
- `GET /admin`

## Execution Path
- browser -> Flask page route -> Jinja template -> `static/js/app.js` -> UI state shell -> user action

## Wiring Points
- `app/pages.py`: 页面路由挂载
- `templates/base.html`: 导航、toast、全局脚本
- `static/js/app.js`: 首页、详情、后台状态流转与渲染

## 必须修改的既有文件
- `templates/base.html`
- `templates/index.html`
- `templates/article_detail.html`
- `templates/admin_index.html`
- `static/css/site.css`
- `static/js/app.js`

## Activation Proof
- `test_p1_u1_home_page_renders_hero_and_results_shell`
- `test_p1_u1_admin_page_requires_admin_and_renders_dashboard_shell`

## change_intents
change_intents:
  - add_ui_status_flow
  - add_service

## Activation Contract
```yaml
activation_entry_type: page_route
minimum_activation_level: L1
forbidden_test_shortcuts:
  - reducer_direct_call_without_render
  - hardcoded_ui_state_without_store
  - mock_state_transition_without_trigger
```

## Actual Touched Files
- _dev/phases/P1/PATH-CARD-P1-U1.md
- _dev/phases/P1/specs/P1-U1-frontend-polish.spec.md
- _dev/phases/P1/specs/P1-U1-frontend-polish.ui-spec.md
- app/__init__.py
- app/api/admin.py
- app/api/public.py
- app/api/user.py
- app/pages.py
- coding-instructions/scripts/prompt-gen.py
- coding-instructions/scripts/state-update.py
- run.py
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
