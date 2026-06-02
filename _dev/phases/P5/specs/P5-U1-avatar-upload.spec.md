# P5-U1 头像上传功能 SPEC

## 功能概述

实现用户头像上传功能，支持图片上传、裁剪预览、存储和展示。

## 需求来源

- 新需求变更：头像上传功能

## 功能规格

### 1. 数据模型

User 模型新增字段：
```
- avatar_url: 头像URL路径 (String 255, 可为空)
- avatar_updated_at: 头像更新时间 (DateTime, 可为空)
```

### 2. API 接口

| 接口 | 方法 | 说明 | 认证 |
|------|------|------|------|
| `/api/v1/user/avatar` | POST | 上传头像 | 必须登录 |
| `/api/v1/user/avatar` | DELETE | 删除头像 | 必须登录 |

### 3. 文件存储

- 存储位置：`instance/uploads/avatars/`
- 文件命名：`{user_id}_{timestamp}.{ext}`
- 支持格式：jpg, jpeg, png, gif, webp
- 最大文件大小：2MB
- 图片自动缩放：最大 200x200 像素

### 4. 前端组件

- 头像上传组件：点击头像触发文件选择
- 图片预览：上传前显示预览
- 裁剪功能：支持裁剪为正方形（可选，简化版跳过）
- 上传进度：显示上传状态

### 5. 头像展示

- 个人中心：显示当前头像，支持更换
- 文章卡片：显示作者头像
- 评论列表：显示评论者头像
- 导航栏：显示用户头像（可选）

### 6. 审计日志

- `avatar.uploaded`: 头像上传成功
- `avatar.deleted`: 头像删除

## 护栏要求

| ID | 护栏描述 | 测试类型 |
|----|---------|---------|
| G1 | 未登录用户不能上传头像 | guardrail |
| G2 | 文件大小超过 2MB 被拒绝 | guardrail |
| G3 | 不支持的文件格式被拒绝 | guardrail |
| G4 | 头像 URL 使用相对路径 | guardrail |
| G5 | 上传成功后更新用户信息 | guardrail |
| G6 | 审计事件记录 | guardrail |

## 激活测试

| ID | 激活测试描述 | 测试类型 |
|----|-------------|---------|
| A1 | 上传有效图片成功 | activate |
| A2 | 上传后头像 URL 可访问 | activate |
| A3 | 删除头像成功 | activate |
| A4 | 头像上传组件 JS 存在 | activate |
| A5 | 文件保存到正确目录 | activate |

## 状态流转

not-started → spec → path → test → impl → wired → frozen

## 冻结标准

- 11 个测试全部通过 (5 activate + 6 guardrail)
- 无新增 placeholder
- BUILD-MANIFEST.md 已更新