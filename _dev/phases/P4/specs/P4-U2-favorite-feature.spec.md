# P4-U2 收藏功能 SPEC

## 功能概述

实现文章收藏功能，允许用户收藏感兴趣的文章，支持未登录用户查看收藏数，登录用户进行收藏/取消收藏操作。

## 需求来源

- 新需求变更：收藏功能（未登录可查看数量，登录后可收藏）

## 功能规格

### 1. 数据模型

新增 `FavoriteRecord` 表：
```
- id: 主键
- user_id: 用户ID (外键)
- target_type: 目标类型 ('article' 仅支持文章)
- target_id: 目标ID
- created_at: 收藏时间
- unique constraint: (user_id, target_type, target_id)
```

Article 模型新增 `favorite_count` 字段。

### 2. API 接口

| 接口 | 方法 | 说明 | 认证 |
|------|------|------|------|
| `/api/v1/favorite` | POST | 收藏/取消收藏 | 必须登录 |
| `/api/v1/favorite/status` | GET | 获取单个收藏状态 | 可选 |
| `/api/v1/favorite/batch` | GET | 批量获取收藏状态 | 可选 |
| `/api/v1/favorite/my` | GET | 获取我的收藏列表 | 必须登录 |

### 3. 业务逻辑

- **toggle_favorite**: 切换收藏状态
  - 已收藏 → 取消收藏，count - 1
  - 未收藏 → 添加收藏，count + 1
- **get_favorite_count**: 获取收藏数量
- **is_favorited_by**: 检查用户是否已收藏
- **get_batch_favorite_info**: 批量获取收藏信息
- **get_user_favorites**: 获取用户收藏的文章列表

### 4. 前端组件

- 收藏按钮：显示收藏数 + 收藏图标
- 我的收藏页面：展示收藏的文章列表
- 批量加载收藏状态优化性能

### 5. 审计日志

- `favorite.created`: 收藏成功
- `favorite.deleted`: 取消收藏

## 护栏要求

| ID | 护栏描述 | 测试类型 |
|----|---------|---------|
| G1 | 未登录用户不能收藏 | guardrail |
| G2 | 无效的 target_type 被拒绝 | guardrail |
| G3 | 收藏不存在文章被拒绝 | guardrail |
| G4 | 未登录可查看收藏数量 | guardrail |
| G5 | 收藏数使用 k 格式 (≥1000) | guardrail |
| G6 | 收藏按钮使用 CSS 变量 | guardrail |
| G7 | 审计事件记录 | guardrail |

## 激活测试

| ID | 激活测试描述 | 测试类型 |
|----|-------------|---------|
| A1 | 文章收藏切换并更新计数 | activate |
| A2 | 批量获取收藏状态接口 | activate |
| A3 | 收藏数格式化测试 | activate |
| A4 | 收藏按钮 JS 函数存在 | activate |
| A5 | 我的收藏列表接口 | activate |

## 状态流转

not-started → spec → path → test → impl → wired → frozen

## 冻结标准

- 12 个测试全部通过 (5 activate + 7 guardrail)
- 无新增 placeholder
- BUILD-MANIFEST.md 已更新