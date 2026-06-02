# PATH-CARD: P5-U1 头像上传功能

## 实现路径

### Phase 1: 数据模型 (15 min)

| 序号 | 文件 | 变更内容 | 依赖 |
|------|------|---------|------|
| 1 | `app/models/entities.py` | User 模型新增 `avatar_url`, `avatar_updated_at` 字段 | - |

### Phase 2: 后端服务 (45 min)

| 序号 | 文件 | 变更内容 | 依赖 |
|------|------|---------|------|
| 2 | `app/services/user_service.py` | 新增 `upload_avatar`, `delete_avatar`, `get_avatar_path` 函数 | P1 |
| 3 | `app/api/user.py` | 新增 `/api/v1/user/avatar` POST/DELETE 接口 | P2 |
| 4 | `app/__init__.py` | 配置上传目录和静态文件服务 | P2 |

### Phase 3: 前端组件 (30 min)

| 序号 | 文件 | 变更内容 | 依赖 |
|------|------|---------|------|
| 5 | `static/css/site.css` | 新增头像上传样式 | - |
| 6 | `static/js/app.js` | 新增 `initAvatarUpload` 函数 | P2 |
| 7 | `templates/personal_center.html` | 添加头像上传组件 | P3 |

### Phase 4: 测试资产 (30 min)

| 序号 | 文件 | 变更内容 | 依赖 |
|------|------|---------|------|
| 8 | `tests/guardrails/test_p5_u1_avatar_guardrails.py` | 6 个护栏测试 | P2 |
| 9 | `tests/activate/test_p5_u1_avatar_activation.py` | 5 个激活测试 | P2 |

## 关键接口签名

```python
# user_service.py
def upload_avatar(user: User, file: FileStorage) -> dict
def delete_avatar(user: User) -> None
def get_avatar_path(filename: str) -> Path
def validate_avatar_file(file: FileStorage) -> tuple[bool, str]
```

```javascript
// app.js
function initAvatarUpload()
function previewAvatar(input)
function uploadAvatar(file)
```

## 配置项

```python
# config.py
UPLOAD_FOLDER = 'instance/uploads/avatars'
MAX_CONTENT_LENGTH = 2 * 1024 * 1024  # 2MB
ALLOWED_EXTENSIONS = {'jpg', 'jpeg', 'png', 'gif', 'webp'}
```

## 预估工时

| Phase | 工时 | 风险点 |
|-------|------|--------|
| P1 | 15 min | 数据库迁移 |
| P2 | 45 min | 文件存储路径处理 |
| P3 | 30 min | 前端交互体验 |
| P4 | 30 min | 测试覆盖完整性 |
| **Total** | **120 min** | - |

## 冻结检查清单

- [ ] 11 个测试全部通过
- [ ] 无新增 placeholder
- [ ] BUILD-MANIFEST.md 已更新
- [ ] DEV-STATE.yaml 已更新
- [ ] 功能覆盖盘点表已更新