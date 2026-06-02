# BUILD-MANIFEST
# 最后更新: 2026-04-03
# 用途: 已冻结接口签名的唯一正本；Session Step 3 必读；只追加，禁止修改历史条目

---
<!-- 以下条目由 python coding-instructions/scripts/build-manifest-append.py --unit Px-Uy 自动追加 -->

## P0-U1 — P0-U1

| 字段 | 值 |
|------|-----|
| unit | `P0-U1` |
| phase | `P0` |
| status | `frozen` |
| freeze_date | `2026-04-03` |
| spec_file | `_dev/phases/P0/specs/P0-U1-blog-mvp.spec.md` |

### 冻结文件

- `run.py`
- `app/__init__.py`
- `app/config.py`
- `app/extensions.py`
- `app/models/entities.py`
- `app/services/auth_service.py`
- `app/services/blog_service.py`
- `app/services/admin_service.py`
- `app/services/audit_service.py`
- `app/api/public.py`
- `app/api/user.py`
- `app/api/admin.py`
- `app/pages.py`
- `templates/base.html`
- `static/js/app.js`
- `db/mysql_schema.sql`
- `scripts/backup.sh`
- `scripts/restore.sh`
- `tests/guardrails/test_p0_u1_guardrails.py`
- `tests/activate/test_p0_u1_activation.py`

### 接口签名

🔹 `def register_user(username: str, password: str, confirm_password: str) -> User`
🔹 `def login_user(username: str, password: str, remember_me: bool) -> tuple[User, str, str | None]`
🔹 `def rotate_refresh_token(raw_token: str) -> tuple[User, str, str]`
🔹 `def change_password(user: User, old_password: str, new_password: str, confirm_new_password: str) -> None`
🔹 `def publish_article(user: User, title: str, content: str, category_id: int) -> Article`
🔹 `def edit_article(user: User, article_id: int, title: str, content: str, category_id: int) -> Article`
🔹 `def delete_article(user: User, article_id: int) -> None`
🔹 `def publish_comment(user: User, article_id: int, content: str) -> Comment`
🔹 `def delete_comment(user: User, comment_id: int) -> None`
🔷 `class AuthService`
🔷 `class BlogService`

---

## P1-U1 — P1-U1

| 字段 | 值 |
|------|-----|
| unit | `P1-U1` |
| phase | `P1` |
| status | `frozen` |
| freeze_date | `2026-04-03` |
| spec_file | `_dev/phases/P1/specs/P1-U1-frontend-polish.spec.md` |

### 冻结文件

- `run.py`
- `app/__init__.py`
- `app/config.py`
- `app/extensions.py`
- `app/models/entities.py`
- `app/services/auth_service.py`
- `app/services/blog_service.py`
- `app/services/admin_service.py`
- `app/services/audit_service.py`
- `app/api/public.py`
- `app/api/user.py`
- `app/api/admin.py`
- `app/pages.py`
- `templates/base.html`
- `static/js/app.js`
- `db/mysql_schema.sql`
- `scripts/backup.sh`
- `scripts/restore.sh`
- `tests/guardrails/test_p0_u1_guardrails.py`
- `tests/activate/test_p0_u1_activation.py`
- `_dev/BUILD-MANIFEST.md`
- `templates/index.html`
- `templates/article_detail.html`
- `templates/admin_index.html`
- `templates/admin_article.html`
- `templates/admin_user.html`
- `templates/admin_category.html`
- `templates/admin_comment.html`
- `templates/admin_audit.html`
- `static/css/site.css`
- `tests/guardrails/test_p1_u1_ui_guardrails.py`
- `tests/activate/test_p1_u1_ui_activation.py`
- `_dev/phases/P1/specs/P1-U1-frontend-polish.ui-spec.md`
- `_dev/phases/P1/specs/P1-U1-frontend-polish.spec.md`
- `_dev/phases/P1/PATH-CARD-P1-U1.md`
- `coding-instructions/scripts/state-update.py`
- `coding-instructions/scripts/prompt-gen.py`

### 接口签名

🔹 `def index_page() -> str`
🔹 `def article_page(article_id: int) -> str`
🔹 `def admin_index_page() -> str`
🔹 `def loadCurrentUser() -> Promise[object | null]`
🔹 `def initIndex() -> Promise[void]`
🔹 `def initArticleDetail(currentUser: object | null) -> Promise[void]`
🔹 `def initAdmin() -> Promise[void]`

---

## P2-U1 — P2-U1

| 字段 | 值 |
|------|-----|
| unit | `P2-U1` |
| phase | `P2` |
| status | `frozen` |
| freeze_date | `2026-04-03` |
| spec_file | `_dev/phases/P2/specs/P2-U1-backup-recovery.spec.md` |

### 冻结文件

- `run.py`
- `app/__init__.py`
- `app/config.py`
- `app/extensions.py`
- `app/models/entities.py`
- `app/services/auth_service.py`
- `app/services/blog_service.py`
- `app/services/admin_service.py`
- `app/services/audit_service.py`
- `app/api/public.py`
- `app/api/user.py`
- `app/api/admin.py`
- `app/pages.py`
- `templates/base.html`
- `static/js/app.js`
- `db/mysql_schema.sql`
- `scripts/backup.sh`
- `scripts/restore.sh`
- `tests/guardrails/test_p0_u1_guardrails.py`
- `tests/activate/test_p0_u1_activation.py`
- `_dev/BUILD-MANIFEST.md`
- `templates/index.html`
- `templates/article_detail.html`
- `templates/admin_index.html`
- `templates/admin_article.html`
- `templates/admin_user.html`
- `templates/admin_category.html`
- `templates/admin_comment.html`
- `templates/admin_audit.html`
- `static/css/site.css`
- `tests/guardrails/test_p1_u1_ui_guardrails.py`
- `tests/activate/test_p1_u1_ui_activation.py`
- `_dev/phases/P1/specs/P1-U1-frontend-polish.ui-spec.md`
- `_dev/phases/P1/specs/P1-U1-frontend-polish.spec.md`
- `_dev/phases/P1/PATH-CARD-P1-U1.md`
- `coding-instructions/scripts/state-update.py`
- `coding-instructions/scripts/prompt-gen.py`
- `scripts/backup_runtime.py`
- `scripts/restore_runtime.py`
- `docs/recovery_drill_log.md`
- `tests/guardrails/test_p2_u1_backup_guardrails.py`
- `tests/activate/test_p2_u1_backup_activation.py`
- `_dev/phases/P2/specs/P2-U1-backup-recovery.spec.md`
- `_dev/phases/P2/PATH-CARD-P2-U1.md`
- `_dev/功能覆盖盘点表.md`
- `_dev/INTENT-TOPOLOGY.yaml`

### 接口签名

🔹 `def build_backup_plan(backup_root: Path, db_name: str, timestamp: datetime, weekly_day: int) -> dict`
🔹 `def execute_backup(plan: dict, source_file: Path | None, dry_run: bool) -> dict`
🔹 `def build_restore_plan(backup_file: Path, output_dump: Path | None, dry_run: bool) -> dict`
🔹 `def execute_restore(plan: dict, dry_run: bool) -> dict`

---

## P2-U2 — P2-U2

| 字段 | 值 |
|------|-----|
| unit | `P2-U2` |
| phase | `P2` |
| status | `frozen` |
| freeze_date | `2026-04-03` |
| spec_file | `_dev/phases/P2/specs/P2-U2-performance-assets.spec.md` |

### 冻结文件

- `run.py`
- `app/__init__.py`
- `app/config.py`
- `app/extensions.py`
- `app/models/entities.py`
- `app/services/auth_service.py`
- `app/services/blog_service.py`
- `app/services/admin_service.py`
- `app/services/audit_service.py`
- `app/api/public.py`
- `app/api/user.py`
- `app/api/admin.py`
- `app/pages.py`
- `templates/base.html`
- `static/js/app.js`
- `db/mysql_schema.sql`
- `scripts/backup.sh`
- `scripts/restore.sh`
- `tests/guardrails/test_p0_u1_guardrails.py`
- `tests/activate/test_p0_u1_activation.py`
- `_dev/BUILD-MANIFEST.md`
- `templates/index.html`
- `templates/article_detail.html`
- `templates/admin_index.html`
- `templates/admin_article.html`
- `templates/admin_user.html`
- `templates/admin_category.html`
- `templates/admin_comment.html`
- `templates/admin_audit.html`
- `static/css/site.css`
- `tests/guardrails/test_p1_u1_ui_guardrails.py`
- `tests/activate/test_p1_u1_ui_activation.py`
- `_dev/phases/P1/specs/P1-U1-frontend-polish.ui-spec.md`
- `_dev/phases/P1/specs/P1-U1-frontend-polish.spec.md`
- `_dev/phases/P1/PATH-CARD-P1-U1.md`
- `coding-instructions/scripts/state-update.py`
- `coding-instructions/scripts/prompt-gen.py`
- `scripts/backup_runtime.py`
- `scripts/restore_runtime.py`
- `docs/recovery_drill_log.md`
- `tests/guardrails/test_p2_u1_backup_guardrails.py`
- `tests/activate/test_p2_u1_backup_activation.py`
- `_dev/phases/P2/specs/P2-U1-backup-recovery.spec.md`
- `_dev/phases/P2/PATH-CARD-P2-U1.md`
- `_dev/功能覆盖盘点表.md`
- `_dev/INTENT-TOPOLOGY.yaml`
- `_dev/DEV-STATE-SCHEMA.yaml`
- `_dev/PLACEHOLDER-LEDGER.yaml`
- `_dev/phases/P2/PATH-CARD-P2-U2.md`
- `_dev/phases/P2/specs/P2-U2-performance-assets.spec.md`
- `_dev/鍔熻兘瑕嗙洊鐩樼偣琛?md`
- `app/middleware/request_context.py`
- `coding-instructions/scripts/_stdio.py`
- `coding-instructions/scripts/build-manifest-append.py`
- `coding-instructions/scripts/coverage-check.py`
- `coding-instructions/scripts/freeze-check.py`
- `coding-instructions/scripts/intent-query.py`
- `coding-instructions/scripts/obs-check.py`
- `coding-instructions/scripts/pre-freeze-sync.py`
- `coding-instructions/scripts/protocol-guard.py`
- `coding-instructions/scripts/scan-placeholders.py`
- `coding-instructions/scripts/session-end.py`
- `coding-instructions/scripts/session-start.py`
- `coding-instructions/scripts/spec-check.py`
- `coding-instructions/scripts/sync-intent-topology.py`
- `coding-instructions/scripts/sync-path-card.py`
- `coding-instructions/scripts/sync-placeholders.py`
- `docs/performance_test_report.md`
- `docs/windows_local_deployment.md`
- `scripts/browser_perf_snippet.js`
- `scripts/load_test_runtime.py`
- `scripts/perf_report_runtime.py`
- `scripts/windows_dev_setup.ps1`
- `scripts/windows_dev_start.ps1`
- `scripts/windows_dev_test.ps1`
- `tests/activate/test_p2_u2_performance_activation.py`
- `tests/guardrails/test_p2_u2_performance_guardrails.py`

### 接口签名

🔹 `def run_load_test(base_url: str,
    scenario_name: str,
    concurrency: int,
    duration_seconds: int,
    think_time_min: float,
    think_time_max: float,
    timeout_seconds: float,
    output_path: Path | None = None,) -> dict`
🔹 `def summarize_request_log(log_file: Path, output_path: Path | None = None) -> dict`
🔹 `def collect_browser_metrics() -> dict`

---

## P3-U1 — P3-U1

| 字段 | 值 |
|------|-----|
| unit | `P3-U1` |
| phase | `P3` |
| status | `frozen` |
| freeze_date | `2026-04-03` |
| spec_file | `_dev/phases/P3/specs/P3-U1-admin-workflow-closure.spec.md` |

### 冻结文件

- `run.py`
- `app/__init__.py`
- `app/config.py`
- `app/extensions.py`
- `app/models/entities.py`
- `app/services/auth_service.py`
- `app/services/blog_service.py`
- `app/services/admin_service.py`
- `app/services/audit_service.py`
- `app/api/public.py`
- `app/api/user.py`
- `app/api/admin.py`
- `app/pages.py`
- `templates/base.html`
- `static/js/app.js`
- `db/mysql_schema.sql`
- `scripts/backup.sh`
- `scripts/restore.sh`
- `tests/guardrails/test_p0_u1_guardrails.py`
- `tests/activate/test_p0_u1_activation.py`
- `_dev/BUILD-MANIFEST.md`
- `templates/index.html`
- `templates/article_detail.html`
- `templates/admin_index.html`
- `templates/admin_article.html`
- `templates/admin_user.html`
- `templates/admin_category.html`
- `templates/admin_comment.html`
- `templates/admin_audit.html`
- `static/css/site.css`
- `tests/guardrails/test_p1_u1_ui_guardrails.py`
- `tests/activate/test_p1_u1_ui_activation.py`
- `_dev/phases/P1/specs/P1-U1-frontend-polish.ui-spec.md`
- `_dev/phases/P1/specs/P1-U1-frontend-polish.spec.md`
- `_dev/phases/P1/PATH-CARD-P1-U1.md`
- `coding-instructions/scripts/state-update.py`
- `coding-instructions/scripts/prompt-gen.py`
- `scripts/backup_runtime.py`
- `scripts/restore_runtime.py`
- `docs/recovery_drill_log.md`
- `tests/guardrails/test_p2_u1_backup_guardrails.py`
- `tests/activate/test_p2_u1_backup_activation.py`
- `_dev/phases/P2/specs/P2-U1-backup-recovery.spec.md`
- `_dev/phases/P2/PATH-CARD-P2-U1.md`
- `_dev/功能覆盖盘点表.md`
- `_dev/INTENT-TOPOLOGY.yaml`
- `_dev/DEV-STATE-SCHEMA.yaml`
- `_dev/PLACEHOLDER-LEDGER.yaml`
- `_dev/phases/P2/PATH-CARD-P2-U2.md`
- `_dev/phases/P2/specs/P2-U2-performance-assets.spec.md`
- `_dev/鍔熻兘瑕嗙洊鐩樼偣琛?md`
- `app/middleware/request_context.py`
- `coding-instructions/scripts/_stdio.py`
- `coding-instructions/scripts/build-manifest-append.py`
- `coding-instructions/scripts/coverage-check.py`
- `coding-instructions/scripts/freeze-check.py`
- `coding-instructions/scripts/intent-query.py`
- `coding-instructions/scripts/obs-check.py`
- `coding-instructions/scripts/pre-freeze-sync.py`
- `coding-instructions/scripts/protocol-guard.py`
- `coding-instructions/scripts/scan-placeholders.py`
- `coding-instructions/scripts/session-end.py`
- `coding-instructions/scripts/session-start.py`
- `coding-instructions/scripts/spec-check.py`
- `coding-instructions/scripts/sync-intent-topology.py`
- `coding-instructions/scripts/sync-path-card.py`
- `coding-instructions/scripts/sync-placeholders.py`
- `docs/performance_test_report.md`
- `docs/windows_local_deployment.md`
- `scripts/browser_perf_snippet.js`
- `scripts/load_test_runtime.py`
- `scripts/perf_report_runtime.py`
- `scripts/windows_dev_setup.ps1`
- `scripts/windows_dev_start.ps1`
- `scripts/windows_dev_test.ps1`
- `tests/activate/test_p2_u2_performance_activation.py`
- `tests/guardrails/test_p2_u2_performance_guardrails.py`

### 接口签名

🔹 `def admin_article_list() -> Response`
🔹 `def admin_user_list() -> Response`
🔹 `def admin_category_list() -> Response`
🔹 `def admin_comment_list() -> Response`
🔹 `def admin_audit_list() -> Response`
🔹 `def initAdmin() -> Promise[void]`
🔹 `def renderAdminWorkflowPage(config: object) -> Promise[void]`
🔹 `def renderAdminCategoryPage() -> Promise[void]`

---

## P4-U1 — 点赞功能

| 字段 | 值 |
|------|-----|
| unit | `P4-U1` |
| phase | `P4` |
| status | `frozen` |
| freeze_date | `2026-04-03` |
| spec_file | `_dev/phases/P4/specs/P4-U1-like-feature.spec.md` |

### 冻结文件

- `app/models/entities.py`
- `app/services/blog_service.py`
- `app/api/public.py`
- `static/css/site.css`
- `static/js/app.js`
- `static/js/store.js`
- `_dev/phases/P4/PATH-CARD-P4-U1.md`
- `_dev/phases/P4/specs/P4-U1-like-feature.spec.md`
- `_dev/phases/P4/specs/P4-U1-like-feature.ui-spec.md`
- `tests/activate/test_p4_u1_like_activation.py`
- `tests/guardrails/test_p4_u1_like_guardrails.py`

### 接口签名

🔹 `def toggle_like(user: User, target_type: str, target_id: int) -> dict`
🔹 `def get_like_count(target_type: str, target_id: int) -> int`
🔹 `def is_liked_by(user_id: int, target_type: str, target_id: int) -> bool`
🔹 `def get_batch_like_info(user_id: int | None, target_type: str, target_ids: list[int]) -> dict`
🔹 `def format_like_count(count: int) -> str`
🔹 `POST /api/v1/like -> {"liked": bool, "count": int}`
🔹 `GET /api/v1/like/status?target_type=&target_id= -> {"liked": bool, "count": int}`
🔹 `GET /api/v1/like/batch?target_type=&target_ids= -> {target_id: {"liked": bool, "count": int}}`
🔹 `def createLikeButton(targetType: string, targetId: number, options: object) -> HTMLElement`
🔹 `def formatLikeCount(count: number) -> string`
🔹 `def loadLikeStatus(targetType: string, targetIds: number[]) -> Promise[object]`

---

## P4-U2 — 收藏功能

| 字段 | 值 |
|------|-----|
| unit | `P4-U2` |
| phase | `P4` |
| status | `frozen` |
| freeze_date | `2026-04-03` |
| spec_file | `_dev/phases/P4/specs/P4-U2-favorite-feature.spec.md` |

### 冻结文件

- `app/models/entities.py`
- `app/models/__init__.py`
- `app/services/blog_service.py`
- `app/api/public.py`
- `static/css/site.css`
- `static/js/app.js`
- `_dev/phases/P4/PATH-CARD-P4-U2.md`
- `_dev/phases/P4/specs/P4-U2-favorite-feature.spec.md`
- `tests/activate/test_p4_u2_favorite_activation.py`
- `tests/guardrails/test_p4_u2_favorite_guardrails.py`

### 接口签名

🔹 `def toggle_favorite(user: User, target_type: str, target_id: int) -> dict`
🔹 `def get_favorite_count(target_type: str, target_id: int) -> int`
🔹 `def is_favorited_by(user_id: int, target_type: str, target_id: int) -> bool`
🔹 `def get_batch_favorite_info(user_id: int | None, target_type: str, target_ids: list[int]) -> dict`
🔹 `def get_user_favorites(user_id: int, page: int, page_size: int) -> dict`
🔹 `def format_favorite_count(count: int) -> str`
🔹 `POST /api/v1/favorite -> {"favorited": bool, "count": int}`
🔹 `GET /api/v1/favorite/status?target_type=&target_id= -> {"favorited": bool, "count": int}`
🔹 `GET /api/v1/favorite/batch?target_type=&target_ids= -> {target_id: {"favorited": bool, "count": int}}`
🔹 `GET /api/v1/favorite/my -> {"total": int, "list": list[dict]}`
🔹 `def createFavoriteButton(targetType: string, targetId: number, options: object) -> HTMLElement`
🔹 `def formatFavoriteCount(count: number) -> string`
🔹 `def loadFavoriteStatus(targetType: string, targetIds: number[]) -> Promise[object]`

---

## P4-U3 — 首页改版

| 字段 | 值 |
|------|-----|
| unit | `P4-U3` |
| phase | `P4` |
| status | `frozen` |
| freeze_date | `2026-04-03` |
| spec_file | `_dev/phases/P4/specs/P4-U3-homepage-redesign.spec.md` |

### 冻结文件

- `static/css/site.css`
- `static/js/app.js`
- `templates/index.html`
- `_dev/phases/P4/PATH-CARD-P4-U3.md`
- `_dev/phases/P4/specs/P4-U3-homepage-redesign.spec.md`
- `tests/activate/test_p4_u3_homepage_activation.py`
- `tests/guardrails/test_p4_u3_homepage_guardrails.py`

### 接口签名

🔹 `def renderArticleCard(article: object, likeInfo: object, favoriteInfo: object) -> HTMLElement`
🔹 `def renderCategoryNav(categories: list, activeCategoryId: number) -> HTMLElement`
🔹 `function initIndex() -> Promise<void>`

### CSS 变量

```css
--category-nav-width: 200px
--article-title-color: #1a5f7a
--article-title-hover: #2980b9
--summary-color: #666
--meta-color: #888
--card-border-radius: 12px
--card-shadow: 0 2px 8px rgba(0, 0, 0, 0.08)
--summary-max-lines: 2
```

---

## P5-U1 — 头像上传功能

| 字段 | 值 |
|------|-----|
| unit | `P5-U1` |
| phase | `P5` |
| status | `frozen` |
| freeze_date | `2026-04-03` |
| spec_file | `_dev/phases/P5/specs/P5-U1-avatar-upload.spec.md` |

### 冻结文件

- `app/models/entities.py`
- `app/services/user_service.py`
- `app/api/user.py`
- `app/__init__.py`
- `static/css/site.css`
- `static/js/app.js`
- `_dev/phases/P5/PATH-CARD-P5-U1.md`
- `_dev/phases/P5/specs/P5-U1-avatar-upload.spec.md`
- `tests/activate/test_p5_u1_avatar_activation.py`
- `tests/guardrails/test_p5_u1_avatar_guardrails.py`

### 接口签名

🔹 `def upload_avatar(user: User, file: FileStorage) -> dict`
🔹 `def delete_avatar(user: User) -> None`
🔹 `def validate_avatar_file(file: FileStorage) -> tuple[bool, str]`
🔹 `POST /api/v1/user/avatar -> {"avatar_url": str}`
🔹 `DELETE /api/v1/user/avatar -> {}`
🔹 `GET /uploads/avatars/<filename> -> FileResponse`

### 配置项

```python
UPLOAD_FOLDER = 'instance/uploads/avatars'
MAX_CONTENT_LENGTH = 2 * 1024 * 1024  # 2MB
ALLOWED_EXTENSIONS = {'jpg', 'jpeg', 'png', 'gif', 'webp'}
```

---

## P5-U2 — 个人中心改版

| 字段 | 值 |
|------|-----|
| unit | `P5-U2` |
| phase | `P5` |
| status | `frozen` |
| freeze_date | `2026-04-03` |
| spec_file | `_dev/phases/P5/specs/P5-U2-profile-redesign.spec.md` |

### 冻结文件

- `app/services/blog_service.py`
- `app/api/user.py`
- `static/css/site.css`
- `static/js/app.js`
- `templates/personal_center.html`
- `_dev/phases/P5/PATH-CARD-P5-U2.md`
- `_dev/phases/P5/specs/P5-U2-profile-redesign.spec.md`
- `tests/activate/test_p5_u2_profile_activation.py`
- `tests/guardrails/test_p5_u2_profile_guardrails.py`

### 接口签名

🔹 `def get_user_articles(user_id: int, page: int, page_size: int) -> dict`
🔹 `def get_user_comments(user_id: int, page: int, page_size: int) -> dict`
🔹 `GET /api/v1/user/articles -> {"total": int, "list": list[dict]}`
🔹 `GET /api/v1/user/comments -> {"total": int, "list": list[dict]}`
🔹 `function initProfileRedesign() -> Promise<void>`
🔹 `function switchProfileTab(tabName: string) -> Promise<void>`

### CSS 变量

```css
--profile-card-bg: #fff
--profile-card-radius: 12px
--profile-card-shadow: 0 2px 12px rgba(0, 0, 0, 0.08)
--profile-tab-active: #1a5f7a
--profile-tab-inactive: #666
--profile-stat-number: #1a5f7a
--profile-stat-label: #888
```

---

## P5-U4 — 后台管理改版

| 字段 | 值 |
|------|-----|
| unit | `P5-U4` |
| phase | `P5` |
| status | `frozen` |
| freeze_date | `2026-04-03` |
| spec_file | `_dev/phases/P5/specs/P5-U4-admin-redesign.spec.md` |

### 冻结文件

- `static/css/site.css`
- `templates/admin_index.html`
- `templates/admin_article.html`
- `templates/admin_user.html`
- `templates/admin_category.html`
- `templates/admin_comment.html`
- `templates/admin_audit.html`
- `_dev/phases/P5/PATH-CARD-P5-U4.md`
- `_dev/phases/P5/specs/P5-U4-admin-redesign.spec.md`
- `tests/activate/test_p5_u4_admin_activation.py`
- `tests/guardrails/test_p5_u4_admin_guardrails.py`

### CSS 变量

```css
--admin-sidebar-bg: #1e2430
--admin-sidebar-width: 220px
--admin-header-height: 56px
--admin-content-bg: #f4f0e8
--admin-card-bg: #fff
--admin-card-radius: 8px
--admin-primary: #1a5f7a
--admin-danger: #dc3545
--admin-success: #28a745
```

---
