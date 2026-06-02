# P5-U3 评论审核机制 SPEC

## 功能概述

实现评论审核机制，包括敏感词过滤和管理员审核功能，确保平台内容安全合规。

## 需求来源

- 新需求变更：评论审核机制（敏感词过滤+管理员审核）

## 功能规格

### 1. 数据模型

Comment 模型新增字段：
```
- status: 审核状态 (0=待审核, 1=已通过, 2=已拒绝)
- reviewed_at: 审核时间
- reviewed_by: 审核人ID
```

新增 `SensitiveWord` 表：
```
- id: 主键
- word: 敏感词
- category: 分类 (political, spam, abuse, etc.)
- created_at: 创建时间
- created_by: 创建人ID
```

### 2. 敏感词过滤

- 评论发布时自动检测敏感词
- 包含敏感词的评论自动标记为待审核状态
- 支持模糊匹配（可选）

### 3. 管理员审核

| 操作 | 说明 |
|------|------|
| 查看待审核列表 | 按时间倒序展示所有待审核评论 |
| 通过评论 | 将评论状态改为已通过，公开展示 |
| 拒绝评论 | 将评论状态改为已拒绝，不展示 |
| 批量操作 | 支持批量通过/拒绝 |

### 4. API 接口

| 接口 | 方法 | 说明 | 认证 |
|------|------|------|------|
| `/api/v1/admin/comments/pending` | GET | 获取待审核评论列表 | 管理员 |
| `/api/v1/admin/comment/review` | POST | 审核评论（通过/拒绝） | 管理员 |
| `/api/v1/admin/sensitive-words` | GET | 获取敏感词列表 | 管理员 |
| `/api/v1/admin/sensitive-word` | POST | 添加敏感词 | 管理员 |
| `/api/v1/admin/sensitive-word/<id>` | DELETE | 删除敏感词 | 管理员 |

### 5. 业务逻辑

```python
def check_sensitive_words(content: str) -> tuple[bool, list[str]]:
    """检查内容是否包含敏感词，返回 (是否包含, 匹配的敏感词列表)"""

def publish_comment_with_review(user: User, article_id: int, content: str) -> Comment:
    """发布评论，自动检测敏感词并设置审核状态"""
```

### 6. 审计日志

- `comment.pending`: 评论待审核
- `comment.approved`: 评论通过审核
- `comment.rejected`: 评论被拒绝

## 护栏要求

| ID | 护栏描述 | 测试类型 |
|----|---------|---------|
| G1 | 包含敏感词的评论自动标记待审核 | guardrail |
| G2 | 待审核评论不在前台展示 | guardrail |
| G3 | 管理员可以审核评论 | guardrail |
| G4 | 审核操作记录审计日志 | guardrail |
| G5 | 敏感词检测使用高效算法 | guardrail |

## 激活测试

| ID | 激活测试描述 | 测试类型 |
|----|-------------|---------|
| A1 | 发布包含敏感词的评论进入待审核 | activate |
| A2 | 管理员通过审核后评论可见 | activate |
| A3 | 管理员拒绝评论后评论不可见 | activate |
| A4 | 敏感词增删改功能正常 | activate |
| A5 | 待审核列表加载成功 | activate |

## 状态流转

not-started → spec → path → test → impl → wired → frozen

## 冻结标准

- 10 个测试全部通过 (5 activate + 5 guardrail)
- 无新增 placeholder
- BUILD-MANIFEST.md 已更新