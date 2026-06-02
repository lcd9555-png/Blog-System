# PATH-CARD: P4-U2 收藏功能

## 实现路径

### Phase 1: 数据模型 (30 min)

| 序号 | 文件 | 变更内容 | 依赖 |
|------|------|---------|------|
| 1 | `app/models/entities.py` | 新增 `FavoriteRecord` 模型，Article 添加 `favorite_count` 字段 | - |

### Phase 2: 后端服务 (45 min)

| 序号 | 文件 | 变更内容 | 依赖 |
|------|------|---------|------|
| 2 | `app/services/blog_service.py` | 新增 `toggle_favorite`, `get_favorite_count`, `is_favorited_by`, `get_batch_favorite_info`, `get_user_favorites`, `format_favorite_count` | P1 |
| 3 | `app/api/public.py` | 新增 `/api/v1/favorite`, `/api/v1/favorite/status`, `/api/v1/favorite/batch`, `/api/v1/favorite/my` 接口 | P2 |

### Phase 3: 前端组件 (45 min)

| 序号 | 文件 | 变更内容 | 依赖 |
|------|------|---------|------|
| 4 | `static/css/site.css` | 新增收藏按钮样式 `--favorite-color`, `.favorite-btn` | - |
| 5 | `static/js/app.js` | 新增 `createFavoriteButton`, `formatFavoriteCount`, `loadFavoriteStatus`, `initMyFavorites` | P2 |
| 6 | `templates/article_detail.html` | 添加收藏按钮容器 | P3 |

### Phase 4: 测试资产 (30 min)

| 序号 | 文件 | 变更内容 | 依赖 |
|------|------|---------|------|
| 7 | `tests/guardrails/test_p4_u2_favorite_guardrails.py` | 7 个护栏测试 | P2 |
| 8 | `tests/activate/test_p4_u2_favorite_activation.py` | 5 个激活测试 | P2 |

## 关键接口签名

```python
# blog_service.py
def toggle_favorite(user: User, target_type: str, target_id: int) -> dict
def get_favorite_count(target_type: str, target_id: int) -> int
def is_favorited_by(user_id: int, target_type: str, target_id: int) -> bool
def get_batch_favorite_info(user_id: int | None, target_type: str, target_ids: list[int]) -> dict
def get_user_favorites(user_id: int, page: int, page_size: int) -> dict
def format_favorite_count(count: int) -> str
```

```javascript
// app.js
function createFavoriteButton(targetType, targetId, options)
function formatFavoriteCount(count)
function loadFavoriteStatus(targetType, targetIds)
function initMyFavorites()
```

## 预估工时

| Phase | 工时 | 风险点 |
|-------|------|--------|
| P1 | 30 min | 数据库迁移需谨慎 |
| P2 | 45 min | 审计日志格式一致性 |
| P3 | 45 min | 前端状态同步 |
| P4 | 30 min | 测试覆盖完整性 |
| **Total** | **150 min** | - |

## 冻结检查清单

- [ ] 12 个测试全部通过
- [ ] 无新增 placeholder
- [ ] BUILD-MANIFEST.md 已更新
- [ ] DEV-STATE.yaml 已更新
- [ ] 功能覆盖盘点表已更新