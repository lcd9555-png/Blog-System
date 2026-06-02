# P4-U1 点赞功能 SPEC

---
unit: P4-U1
phase: P4
status: spec
spec_author: AI
created_at: 2026-04-03
---

## ① 元数据

| 字段 | 值 |
|------|-----|
| unit | P4-U1 |
| phase | P4 |
| status | spec |
| name | 点赞功能 |
| ui_spec | _dev/phases/P4/specs/P4-U1-like-feature.ui-spec.md |

---

## ② 接口签名

### 数据库模型

```python
# app/models/entities.py

class LikeRecord(db.Model):
    """点赞记录表"""
    __tablename__ = 'like_record'
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('user.id'), nullable=False)
    target_type: Mapped[str] = mapped_column(String(20), nullable=False)  # 'article' | 'comment'
    target_id: Mapped[int] = mapped_column(nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        UniqueConstraint('user_id', 'target_type', 'target_id', name='uq_like_user_target'),
        Index('idx_like_target', 'target_type', 'target_id'),
        Index('idx_like_user', 'user_id'),
    )
```

### API 接口

```python
# app/api/public.py

def like_target(target_type: str, target_id: int) -> Response:
    """
    点赞/取消点赞
    
    Args:
        target_type: 'article' | 'comment'
        target_id: 文章ID 或 评论ID
    
    Returns:
        {"code": 200, "data": {"liked": True, "count": 128}}
    """
    pass

def get_like_status(target_type: str, target_id: int) -> Response:
    """
    获取点赞状态和数量（无需登录）
    
    Args:
        target_type: 'article' | 'comment'
        target_id: 文章ID 或 评论ID
    
    Returns:
        {"code": 200, "data": {"liked": False, "count": 128}}
    """
    pass

def get_batch_like_status(target_type: str, target_ids: list[int]) -> Response:
    """
    批量获取点赞状态（用于列表页）
    
    Args:
        target_type: 'article' | 'comment'
        target_ids: ID 列表
    
    Returns:
        {"code": 200, "data": {"1": {"liked": False, "count": 128}, ...}}
    """
    pass
```

### 服务层函数

```python
# app/services/blog_service.py

def toggle_like(user: User, target_type: str, target_id: int) -> dict:
    """
    切换点赞状态
    
    Args:
        user: 当前登录用户
        target_type: 'article' | 'comment'
        target_id: 目标ID
    
    Returns:
        {"liked": True, "count": 128}
    
    Raises:
        ValueError: 目标不存在
    """
    pass

def get_like_count(target_type: str, target_id: int) -> int:
    """获取点赞数量"""
    pass

def is_liked_by(user_id: int, target_type: str, target_id: int) -> bool:
    """检查用户是否已点赞"""
    pass

def get_batch_like_info(user_id: int | None, target_type: str, target_ids: list[int]) -> dict:
    """
    批量获取点赞信息
    
    Args:
        user_id: 用户ID（未登录时为 None）
        target_type: 'article' | 'comment'
        target_ids: 目标ID列表
    
    Returns:
        {target_id: {"liked": bool, "count": int}}
    """
    pass
```

### 前端函数

```javascript
// static/js/app.js

async function toggleLike(targetType, targetId) {
    /**
     * 切换点赞状态
     * @param {string} targetType - 'article' | 'comment'
     * @param {number} targetId - 目标ID
     * @returns {Promise<{liked: boolean, count: number}>}
     */
}

function renderLikeButton(container, targetType, targetId, liked, count) {
    /**
     * 渲染点赞按钮
     * @param {HTMLElement} container - 容器元素
     * @param {string} targetType - 'article' | 'comment'
     * @param {number} targetId - 目标ID
     * @param {boolean} liked - 是否已点赞
     * @param {number} count - 点赞数
     */
}

function formatLikeCount(count) {
    /**
     * 格式化点赞数
     * @param {number} count - 点赞数
     * @returns {string} - 格式化后的字符串，如 "128" 或 "1.2k"
     */
}
```

---

## ③ 禁止清单

| 文件 | 禁止操作 | 原因 |
|------|---------|------|
| `app/models/entities.py` | 禁止修改 User/Article/Comment 模型的现有字段 | 保持向后兼容 |
| `app/api/admin.py` | 禁止修改现有管理接口的签名 | 已冻结 |
| `db/mysql_schema.sql` | 禁止修改现有表结构 | 已冻结，只能新增表 |

---

## ④ 反例代码

### 反例 1：未检查目标是否存在

```python
# ❌ 错误写法
def toggle_like(user, target_type, target_id):
    like = LikeRecord.query.filter_by(
        user_id=user.id, 
        target_type=target_type, 
        target_id=target_id
    ).first()
    if like:
        db.session.delete(like)
    else:
        db.session.add(LikeRecord(user_id=user.id, target_type=target_type, target_id=target_id))
    db.session.commit()
    return {"liked": not like, "count": LikeRecord.query.filter_by(target_type=target_type, target_id=target_id).count()}

# ✅ 正确写法
def toggle_like(user, target_type, target_id):
    # 先验证目标存在
    if target_type == 'article':
        if not Article.query.get(target_id):
            raise ValueError("文章不存在")
    elif target_type == 'comment':
        if not Comment.query.get(target_id):
            raise ValueError("评论不存在")
    else:
        raise ValueError("无效的目标类型")
    # ... 继续处理
```

### 反例 2：点赞数未使用索引优化

```python
# ❌ 错误写法 - 每次都 count(*)
count = db.session.query(func.count(LikeRecord.id)).filter_by(target_type='article', target_id=1).scalar()

# ✅ 正确写法 - 在目标表中缓存计数
# Article 表增加 like_count 字段，点赞时 +1，取消时 -1
article.like_count = Article.like_count + (1 if liked else -1)
```

### 反例 3：前端硬编码颜色

```javascript
// ❌ 错误写法
button.style.color = '#ff6b8a';

// ✅ 正确写法
button.classList.add('liked'); // CSS 中定义 .liked { color: var(--like-color-active); }
```

### 反例 4：未登录用户点赞未做拦截

```python
# ❌ 错误写法
@public_api.route('/like', methods=['POST'])
def like_target():
    data = request.get_json()
    # 直接处理，未检查登录状态
    return toggle_like(current_user, data['target_type'], data['target_id'])

# ✅ 正确写法
@public_api.route('/like', methods=['POST'])
@login_required
def like_target():
    data = request.get_json()
    return toggle_like(current_user, data['target_type'], data['target_id'])
```

---

## ⑤ 盘点表登记

| 功能 ID | 功能描述 | 来源 |
|--------|---------|------|
| P4-U1 | 点赞功能（文章+评论） | 新需求 |

---

## ⑥ change_intents

```yaml
change_intents:
  - add_persistent_field  # 新增 like_record 表
  - add_service           # 新增点赞相关服务函数
  - add_event_flow        # 点赞事件（用于通知）
```

---

## ⑦ Cross-file Impact 草表

| 文件 | 变更类型 | 变更内容 |
|------|---------|---------|
| `app/models/entities.py` | 修改（追加） | 新增 `LikeRecord` 模型；`Article`/`Comment` 新增 `like_count` 字段 |
| `app/services/blog_service.py` | 修改（追加） | 新增 `toggle_like`、`get_like_count`、`is_liked_by`、`get_batch_like_info` 函数 |
| `app/api/public.py` | 修改（追加） | 新增 `/api/v1/like` POST 接口、`/api/v1/like/status` GET 接口 |
| `app/services/audit_service.py` | 修改（追加） | 记录点赞审计事件 |
| `templates/index.html` | 修改 | 文章卡片增加点赞按钮 |
| `templates/article_detail.html` | 修改 | 文章操作栏增加点赞按钮；评论增加点赞按钮 |
| `static/js/app.js` | 修改（追加） | 新增 `toggleLike`、`renderLikeButton`、`formatLikeCount` 函数 |
| `static/css/site.css` | 修改（追加） | 新增点赞按钮样式 |
| `db/mysql_schema.sql` | 修改（追加） | 新增 `like_record` 表；`article`/`comment` 表新增 `like_count` 字段 |
| `tests/guardrails/test_p4_u1_like_guardrails.py` | 新建 | 点赞护栏测试 |
| `tests/activate/test_p4_u1_like_activation.py` | 新建 | 点赞激活测试 |

---

## Observability Contract

```yaml
## Observability Contract
observability:
  trigger: "用户点赞/取消点赞时"

  audit_events:
    - id: AUD01
      event_name: like.created
      trigger: "点赞成功"
      required_fields: [actor_id, target_type, target_id, timestamp]
      test_fn: test_like_created_emits_audit_event

  metrics:
    - id: MET01
      name: like_total
      type: counter
      labels: [target_type, status]
      test_fn: test_like_increments_counter

  log_rules:
    - id: LOG01
      scenario: "点赞成功"
      level: INFO
      required_fields: [target_type, target_id]
      test_fn: test_like_success_logs_info
```