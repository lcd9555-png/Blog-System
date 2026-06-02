# PATH-CARD: P5-U2 个人中心改版

## 实现路径

### Phase 1: 后端 API (30 min)

| 序号 | 文件 | 变更内容 | 依赖 |
|------|------|---------|------|
| 1 | `app/services/blog_service.py` | 新增 `get_user_articles`, `get_user_comments` 函数 | - |
| 2 | `app/api/user.py` | 新增 `/api/v1/user/articles`, `/api/v1/user/comments` 接口 | P1 |

### Phase 2: CSS 样式 (30 min)

| 序号 | 文件 | 变更内容 | 依赖 |
|------|------|---------|------|
| 3 | `static/css/site.css` | 新增个人中心百度风格样式 | - |

### Phase 3: 前端组件 (45 min)

| 序号 | 文件 | 变更内容 | 依赖 |
|------|------|---------|------|
| 4 | `static/js/app.js` | 重构 `initProfile()`，新增标签切换、列表加载函数 | P1, P2 |
| 5 | `templates/personal_center.html` | 更新 HTML 结构适配新布局 | P2 |

### Phase 4: 测试资产 (30 min)

| 序号 | 文件 | 变更内容 | 依赖 |
|------|------|---------|------|
| 6 | `tests/guardrails/test_p5_u2_profile_guardrails.py` | 5 个护栏测试 | P2 |
| 7 | `tests/activate/test_p5_u2_profile_activation.py` | 5 个激活测试 | P2 |

## 关键接口签名

```python
# blog_service.py
def get_user_articles(user_id: int, page: int, page_size: int) -> dict
def get_user_comments(user_id: int, page: int, page_size: int) -> dict
```

```javascript
// app.js
function initProfileRedesign()
function loadUserArticles(page)
function loadUserComments(page)
function loadUserFavorites(page)
function switchProfileTab(tabName)
```

## CSS 变量清单

```css
--profile-card-bg: #fff
--profile-card-radius: 12px
--profile-card-shadow: 0 2px 12px rgba(0,0,0,0.08)
--profile-tab-active: #1a5f7a
--profile-tab-inactive: #666
--profile-stat-number: #1a5f7a
--profile-stat-label: #888
```

## 预估工时

| Phase | 工时 | 风险点 |
|-------|------|--------|
| P1 | 30 min | API 分页逻辑 |
| P2 | 30 min | 样式兼容性 |
| P3 | 45 min | 标签切换状态管理 |
| P4 | 30 min | 测试覆盖完整性 |
| **Total** | **135 min** | - |

## 冻结检查清单

- [ ] 10 个测试全部通过
- [ ] 无新增 placeholder
- [ ] BUILD-MANIFEST.md 已更新
- [ ] DEV-STATE.yaml 已更新
- [ ] 功能覆盖盘点表已更新