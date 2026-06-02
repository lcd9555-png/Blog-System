# PATH-CARD: P4-U3 首页改版

## 实现路径

### Phase 1: CSS 样式 (30 min)

| 序号 | 文件 | 变更内容 | 依赖 |
|------|------|---------|------|
| 1 | `static/css/site.css` | 新增首页改版样式：卡片布局、分类导航、响应式断点 | - |

### Phase 2: 前端组件 (60 min)

| 序号 | 文件 | 变更内容 | 依赖 |
|------|------|---------|------|
| 2 | `static/js/app.js` | 重构 `initIndex()` 为 `initIndexRedesign()`，新增 `renderArticleCard()`、`renderCategoryNav()` | P1 |
| 3 | `templates/index.html` | 更新 HTML 结构适配新布局 | P1 |

### Phase 3: 测试资产 (30 min)

| 序号 | 文件 | 变更内容 | 依赖 |
|------|------|---------|------|
| 4 | `tests/guardrails/test_p4_u3_homepage_guardrails.py` | 5 个护栏测试 | P1 |
| 5 | `tests/activate/test_p4_u3_homepage_activation.py` | 5 个激活测试 | P2 |

## 关键接口签名

```javascript
// app.js
function renderArticleCard(article, likeInfo, favoriteInfo, commentCount) -> HTMLElement
function renderCategoryNav(categories, activeCategoryId) -> HTMLElement
function initIndexRedesign() -> Promise<void>
```

## CSS 变量清单

```css
--card-border-radius: 12px
--card-shadow: 0 2px 8px rgba(0,0,0,0.08)
--category-nav-width: 200px
--article-title-color: #1a5f7a
--article-title-hover: #2980b9
--summary-color: #666
--meta-color: #888
--summary-max-lines: 2
```

## 预估工时

| Phase | 工时 | 风险点 |
|-------|------|--------|
| P1 | 30 min | 响应式断点适配 |
| P2 | 60 min | 现有功能兼容性 |
| P3 | 30 min | 测试覆盖完整性 |
| **Total** | **120 min** | - |

## 冻结检查清单

- [ ] 10 个测试全部通过
- [ ] 无新增 placeholder
- [ ] BUILD-MANIFEST.md 已更新
- [ ] DEV-STATE.yaml 已更新
- [ ] 功能覆盖盘点表已更新