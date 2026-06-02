# PATH-CARD: P5-U3 评论审核机制

## 实现路径

### Phase 1: 数据模型 (20 min)

| 序号 | 文件 | 变更内容 | 依赖 |
|------|------|---------|------|
| 1 | `app/models/entities.py` | Comment 新增 status, reviewed_at, reviewed_by 字段；新增 SensitiveWord 模型 | - |
| 2 | `app/models/__init__.py` | 导出 SensitiveWord | P1 |

### Phase 2: 后端服务 (45 min)

| 序号 | 文件 | 变更内容 | 依赖 |
|------|------|---------|------|
| 3 | `app/services/review_service.py` | 新增敏感词检测、评论审核函数 | P1 |
| 4 | `app/services/blog_service.py` | 修改 publish_comment 支持审核流程 | P2 |
| 5 | `app/api/admin.py` | 新增审核相关 API | P2 |
| 6 | `app/api/public.py` | 修改评论列表只显示已通过的评论 | P2 |

### Phase 3: 前端更新 (30 min)

| 序号 | 文件 | 变更内容 | 依赖 |
|------|------|---------|------|
| 7 | `static/js/app.js` | 新增审核功能相关 JS | P2 |
| 8 | `templates/admin_comment.html` | 添加审核操作按钮 | P2 |

### Phase 4: 测试资产 (30 min)

| 序号 | 文件 | 变更内容 | 依赖 |
|------|------|---------|------|
| 9 | `tests/guardrails/test_p5_u3_review_guardrails.py` | 5 个护栏测试 | P2 |
| 10 | `tests/activate/test_p5_u3_review_activation.py` | 5 个激活测试 | P2 |

## 关键接口签名

```python
# review_service.py
def check_sensitive_words(content: str) -> tuple[bool, list[str]]
def add_sensitive_word(word: str, category: str, admin_id: int) -> SensitiveWord
def delete_sensitive_word(word_id: int) -> None
def review_comment(comment_id: int, approved: bool, admin_id: int) -> Comment
def list_pending_comments(page: int, page_size: int) -> dict
```

```python
# API
POST /api/v1/admin/comment/review -> {"comment_id": int, "approved": bool}
GET /api/v1/admin/comments/pending -> {"total": int, "list": list}
POST /api/v1/admin/sensitive-word -> {"word": str, "category": str}
GET /api/v1/admin/sensitive-words -> {"list": list}
DELETE /api/v1/admin/sensitive-word/<id> -> {}
```

## 审核状态定义

| 状态值 | 含义 | 前台可见 |
|--------|------|---------|
| 0 | 待审核 | 否 |
| 1 | 已通过 | 是 |
| 2 | 已拒绝 | 否 |

## 预估工时

| Phase | 工时 | 风险点 |
|-------|------|--------|
| P1 | 20 min | 数据库迁移 |
| P2 | 45 min | 敏感词匹配性能 |
| P3 | 30 min | 前端交互 |
| P4 | 30 min | 测试覆盖 |
| **Total** | **125 min** | - |

## 冻结检查清单

- [ ] 10 个测试全部通过
- [ ] 无新增 placeholder
- [ ] BUILD-MANIFEST.md 已更新
- [ ] DEV-STATE.yaml 已更新
- [ ] 功能覆盖盘点表已更新