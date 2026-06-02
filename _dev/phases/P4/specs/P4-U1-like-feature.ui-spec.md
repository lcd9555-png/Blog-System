# P4-U1 点赞功能 UI-SPEC

---
unit: P4-U1
phase: P4
status: ui-spec
spec_author: AI
created_at: 2026-04-03
---

## 1. 视觉规范

### 设计令牌

| 令牌名 | 值 | 用途 |
|-------|-----|------|
| `--like-color-active` | #ff6b8a | 点赞激活态颜色（粉色） |
| `--like-color-inactive` | #999999 | 点赞未激活态颜色 |
| `--like-count-color` | #666666 | 点赞数文字颜色 |
| `--like-min-tap-area` | 48px | 最小触控区域 |
| `--like-icon-size` | 20px | 图标尺寸 |
| `--like-font-size` | 14px | 数字字体大小 |

### 禁止硬编码
- 禁止在代码中直接写颜色值 `#ff6b8a`
- 所有颜色必须使用 CSS 变量或设计令牌

---

## 2. 布局规范

### 2.1 文章列表卡片

```
┌─────────────────────────────────────────────────────────────┐
│  文章标题                                                    │
│  分类：技术 | 作者：admin | 2026-04-03                       │
│                                                              │
│  [❤️/🤍] 128    [💬] 23                                     │
└─────────────────────────────────────────────────────────────┘
```

- 点赞按钮位于卡片底部左下角
- 图标与数字间距：4px
- 点赞与评论间距：16px

### 2.2 文章详情页操作栏

```
┌─────────────────────────────────────────────────────────────┐
│     [❤️/🤍] 128 点赞    [💬] 23 评论    [⭐] 收藏           │
└─────────────────────────────────────────────────────────────┘
```

- 操作栏位于文章内容下方
- 三个操作水平居中排列
- 每个操作间距：32px

### 2.3 评论点赞

```
┌─────────────────────────────────────────────────────────────┐
│  user1: 这篇文章写得很好！                                   │
│  2026-04-03 10:30    [❤️/🤍] 5                               │
└─────────────────────────────────────────────────────────────┘
```

- 点赞按钮位于评论右下角
- 图标尺寸：16px（比文章略小）
- 数字字体：12px

---

## 3. 状态机

### 3.1 点赞按钮状态

| 状态 | 触发条件 | UI 表现 | 可用操作 |
|------|---------|---------|---------|
| 未点赞（未登录） | 用户未登录 | 灰色空心图标 🤍 | 点击弹出登录提示 |
| 未点赞（已登录） | 用户已登录但未点赞 | 灰色空心图标 🤍 | 点击执行点赞 |
| 已点赞 | 用户已点赞 | 粉色实心图标 ❤️ | 点击取消点赞 |
| 点赞中 | 请求发送中 | 按钮禁用，加载动画 | 无 |
| 点赞失败 | 请求返回错误 | 恢复原状态 + Toast 提示 | 可重试 |

### 3.2 点赞数显示状态

| 状态 | 显示格式 |
|------|---------|
| 0-999 | 原始数字（如 128） |
| 1000-9999 | 1k、1.2k 格式 |
| ≥10000 | 10k、12.5k 格式 |

---

## 4. 操作→结果表

| 用户动作 | 前置条件 | 系统响应 | 结果状态 |
|---------|---------|---------|---------|
| 点击点赞按钮 | 未登录 | 弹出提示框"请先登录"，点击确定跳转登录页 | 未点赞 |
| 点击点赞按钮 | 已登录 + 未点赞 | 发送点赞请求，按钮变为 ❤️，数字 +1，播放缩放动画 | 已点赞 |
| 点击点赞按钮 | 已登录 + 已点赞 | 发送取消点赞请求，按钮变为 🤍，数字 -1 | 未点赞 |
| 点赞请求成功 | - | 保持新状态，无额外提示 | 已点赞/未点赞 |
| 点赞请求失败 | - | 恢复原状态，Toast 提示"点赞失败，请重试" | 原状态 |

---

## 5. Forbidden 清单

| ID | 禁止行为 | 原因 |
|----|---------|------|
| F01 | 禁止在代码中硬编码颜色值 | 必须使用设计令牌 |
| F02 | 禁止点赞请求失败后不恢复按钮状态 | 用户体验 |
| F03 | 禁止使用 `alert()` 弹出提示 | 必须使用 Toast 组件 |
| F04 | 禁止触控区域小于 48px | 移动端可用性 |
| F05 | 禁止点赞数超过 999 时仍显示完整数字 | 用户体验 |
| F06 | 禁止对自己文章点赞有限制 | 产品需求允许 |
| F07 | 禁止评论点赞后不通知评论作者 | 产品需求要求通知 |

---

## 6. 验收断言

```yaml
assertions:
  # 状态断言
  - id: S01
    type: state
    desc: "未登录用户点击点赞按钮弹出登录提示"
    test_fn: test_like_shows_login_prompt_when_not_logged_in
  
  - id: S02
    type: state
    desc: "已登录用户点击点赞按钮后图标变为粉色实心"
    test_fn: test_like_button_changes_to_active_on_click
  
  - id: S03
    type: state
    desc: "已点赞用户再次点击后图标变为灰色空心"
    test_fn: test_like_button_changes_to_inactive_on_click_again
  
  - id: S04
    type: state
    desc: "点赞请求失败时按钮状态恢复并显示 Toast"
    test_fn: test_like_button_reverts_on_request_failure
  
  - id: S05
    type: state
    desc: "点赞数超过 999 显示为 k 格式"
    test_fn: test_like_count_displays_k_format_over_999

  # 操作断言
  - id: O01
    type: operation
    desc: "点赞成功后数字增加 1"
    test_fn: test_like_count_increases_on_like
  
  - id: O02
    type: operation
    desc: "取消点赞后数字减少 1"
    test_fn: test_like_count_decreases_on_unlike
  
  - id: O03
    type: operation
    desc: "点赞按钮触控区域不小于 48px"
    test_fn: test_like_button_tap_area_at_least_48px
  
  - id: O04
    type: operation
    desc: "文章列表和详情页都显示点赞按钮"
    test_fn: test_like_button_shown_in_list_and_detail
  
  - id: O05
    type: operation
    desc: "评论点赞后评论作者收到通知"
    test_fn: test_comment_like_sends_notification_to_author

  # Forbidden 断言
  - id: F01
    type: forbidden
    desc: "禁止使用 alert() 显示登录提示"
    test_fn: test_like_login_prompt_not_use_alert
  
  - id: F02
    type: forbidden
    desc: "禁止硬编码点赞颜色值"
    test_fn: test_like_color_uses_css_variable
```

---

## 7. 响应式适配

### 移动端（< 768px）

- 点赞按钮位置与桌面端一致
- 触控区域保持 48px
- 操作栏三个操作保持水平排列

### 平板/桌面端（≥ 768px）

- 点赞按钮位置不变
- hover 效果：图标放大 1.1 倍