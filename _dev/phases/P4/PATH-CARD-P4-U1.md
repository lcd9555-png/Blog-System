# PATH-CARD-P4-U1

## Entry
- `POST /api/v1/like`
- `GET /api/v1/like/status`
- `GET /api/v1/like/batch`
- 文章列表页 DOM 渲染
- 文章详情页 DOM 渲染

## Execution Path
- browser -> Flask API route -> like toggle service -> LikeRecord model -> DB
- browser -> page render -> like button component -> fetch like status -> render UI state
- browser -> click like button -> API request -> toggle like -> update UI + count

## Wiring Points
- `app/models/entities.py`: LikeRecord 模型定义
- `app/services/blog_service.py`: toggle_like, get_like_count, get_batch_like_info 函数
- `app/api/public.py`: /api/v1/like 系列路由入口
- `templates/index.html`: 文章卡片点赞按钮渲染位置
- `templates/article_detail.html`: 文章操作栏 + 评论点赞按钮渲染位置
- `static/js/app.js`: toggleLike, renderLikeButton, formatLikeCount 函数
- `static/css/site.css`: 点赞按钮样式变量

## 必须修改的既有文件
- `app/models/entities.py`
- `app/services/blog_service.py`
- `app/api/public.py`
- `templates/index.html`
- `templates/article_detail.html`
- `static/js/app.js`
- `static/css/site.css`
- `db/mysql_schema.sql`

## Activation Proof
- `test_p4_u1_like_article_toggle_updates_count`
- `test_p4_u1_like_comment_toggle_updates_count`
- `test_p4_u1_like_requires_login`
- `test_p4_u1_like_button_renders_in_list_and_detail`
- `test_p4_u1_like_count_formats_over_999`

## change_intents
```yaml
change_intents:
  - add_persistent_field
  - add_service
  - add_event_flow
```

## Activation Contract
```yaml
activation_entry_type: http_route
minimum_activation_level: L2
forbidden_test_shortcuts:
  - direct_import_as_first_call
  - repository_direct_call_without_route
  - mock_state_transition_without_trigger
```

## Actual Touched Files
- 待 IMPL 完成后填写