# PATH-CARD-P3-U1

## Entry
- `GET /admin/articles`
- `GET /admin/users`
- `GET /admin/categories`
- `GET /admin/comments`
- `GET /admin/audits`

## Execution Path
- browser -> Flask page route -> Jinja admin template -> `static/js/app.js` -> admin API request -> service pagination/filter result -> UI partial refresh

## Wiring Points
- `app/pages.py`: 后台页面真实路由入口
- `templates/admin_article.html`: 文章工作流壳层与状态容器
- `templates/admin_user.html`: 用户工作流壳层与状态容器
- `templates/admin_category.html`: 分类创建/编辑/删除表单与列表壳层
- `templates/admin_comment.html`: 评论筛选与删除工作流壳层
- `templates/admin_audit.html`: 审计多条件筛选壳层
- `static/js/app.js`: 后台工作流状态流转、表格渲染、分页和提交逻辑
- `app/api/admin.py`: 列表接口参数接收与分页状态输出
- `app/services/admin_service.py`: 用户/评论/审计列表分页过滤结果

## 必须修改的既有文件
- `templates/admin_article.html`
- `templates/admin_user.html`
- `templates/admin_category.html`
- `templates/admin_comment.html`
- `templates/admin_audit.html`
- `static/js/app.js`
- `app/api/admin.py`
- `app/services/admin_service.py`

## Activation Proof
- `test_p3_u1_admin_article_list_supports_keyword_filter_and_page_state`
- `test_p3_u1_admin_category_crud_flow`
- `test_p3_u1_admin_comment_filter_and_delete_flow`
- `test_p3_u1_admin_audit_filters_flow`

## change_intents
change_intents:
  - add_admin_workflow

## Activation Contract
```yaml
activation_entry_type: page_route
minimum_activation_level: L2
forbidden_test_shortcuts:
  - reducer_direct_call_without_render
  - repository_direct_call_without_route
  - hardcoded_ui_state_without_store
  - mock_state_transition_without_trigger
```

## Actual Touched Files
- _dev/INTENT-TOPOLOGY.yaml
- _dev/phases/P3/PATH-CARD-P3-U1.md
- _dev/phases/P3/specs/P3-U1-admin-workflow-closure.spec.md
- _dev/phases/P3/specs/P3-U1-admin-workflow-closure.ui-spec.md
- _dev/功能覆盖盘点表.md
- app/api/admin.py
- app/services/admin_service.py
- static/js/app.js
- templates/admin_article.html
- templates/admin_audit.html
- templates/admin_category.html
- templates/admin_comment.html
- templates/admin_user.html
- tests/activate/test_p3_u1_admin_activation.py
- tests/guardrails/test_p3_u1_admin_guardrails.py
