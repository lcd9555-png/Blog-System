# PATH-CARD: P5-U4 后台管理改版

## 实现路径

### Phase 1: CSS 样式 (45 min)

| 序号 | 文件 | 变更内容 | 依赖 |
|------|------|---------|------|
| 1 | `static/css/site.css` | 新增后台管理B站风格样式 | - |

### Phase 2: 模板更新 (60 min)

| 序号 | 文件 | 变更内容 | 依赖 |
|------|------|---------|------|
| 2 | `templates/admin_index.html` | 更新概览页面布局 | P1 |
| 3 | `templates/admin_article.html` | 更新文章管理页面 | P1 |
| 4 | `templates/admin_user.html` | 更新用户管理页面 | P1 |
| 5 | `templates/admin_category.html` | 更新分类管理页面 | P1 |
| 6 | `templates/admin_comment.html` | 更新评论管理页面 | P1 |
| 7 | `templates/admin_audit.html` | 更新审计日志页面 | P1 |

### Phase 3: JavaScript 更新 (30 min)

| 序号 | 文件 | 变更内容 | 依赖 |
|------|------|---------|------|
| 8 | `static/js/app.js` | 更新 `initAdmin()` 函数适配新样式 | P1 |

### Phase 4: 测试资产 (30 min)

| 序号 | 文件 | 变更内容 | 依赖 |
|------|------|---------|------|
| 9 | `tests/guardrails/test_p5_u4_admin_guardrails.py` | 5 个护栏测试 | P1 |
| 10 | `tests/activate/test_p5_u4_admin_activation.py` | 5 个激活测试 | P2 |

## 关键接口签名

```javascript
// app.js
function initAdminRedesign()
function loadAdminStats()
function initAdminSidebar()
```

## CSS 变量清单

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

## 预估工时

| Phase | 工时 | 风险点 |
|-------|------|--------|
| P1 | 45 min | 样式兼容性 |
| P2 | 60 min | 模板重构工作量大 |
| P3 | 30 min | JS 逻辑调整 |
| P4 | 30 min | 测试覆盖完整性 |
| **Total** | **165 min** | - |

## 冻结检查清单

- [ ] 10 个测试全部通过
- [ ] 无新增 placeholder
- [ ] BUILD-MANIFEST.md 已更新
- [ ] DEV-STATE.yaml 已更新
- [ ] 功能覆盖盘点表已更新