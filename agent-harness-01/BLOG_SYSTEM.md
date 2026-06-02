# Blog System CLI Harness - Standard Operating Procedures

## Overview

This document defines the CLI harness architecture for the Blog System Flask application. The CLI provides stateful, scriptable access to all blog operations through a Click-based interface with REPL support.

## Architecture Summary

### Backend Engine
- **Framework**: Flask 3.0 with SQLAlchemy ORM
- **Database**: SQLite (blog.db)
- **Authentication**: JWT-based with access/refresh tokens
- **Authorization**: Role-based (user=0, admin=1)

### Domain Models
| Model | Purpose | Key Fields |
|-------|---------|------------|
| User | Authentication | username, password, role, status, avatar_url |
| Article | Blog posts | title, content, category_id, user_id, like_count, favorite_count |
| Category | Taxonomy | name |
| Comment | Discussion | content, article_id, user_id, anonymous_name, status |
| LikeRecord | User interactions | user_id, target_type, target_id |
| FavoriteRecord | Bookmarks | user_id, target_type, target_id |
| SensitiveWord | Content moderation | word, category |
| AuditLog | Audit trail | event_type, actor_id, target_type, target_id, result |

### Service Layer
| Service | Operations |
|---------|------------|
| auth_service | register, login, logout, token_refresh, change_password |
| blog_service | articles CRUD, categories CRUD, comments CRUD, likes/favorites |
| user_service | avatar upload/delete |
| admin_service | user management, dashboard, audit logs |
| review_service | comment moderation, sensitive words |
| audit_service | audit logging |

## CLI Command Groups

### 1. `user` - User Management
```
cli-anything-blog user register <username> <password>
cli-anything-blog user login <username> <password> [--remember]
cli-anything-blog user logout
cli-anything-blog user info
cli-anything-blog user change-password <old> <new>
cli-anything-blog user avatar upload <file>
cli-anything-blog user avatar delete
cli-anything-blog user articles [--page N] [--size N]
cli-anything-blog user comments [--page N] [--size N]
```

### 2. `article` - Article Operations
```
cli-anything-blog article list [--category ID] [--keyword STR] [--page N] [--size N]
cli-anything-blog article detail <id>
cli-anything-blog article publish <title> <content> --category <id>
cli-anything-blog article edit <id> <title> <content> --category <id>
cli-anything-blog article delete <id>
```

### 3. `category` - Category Operations
```
cli-anything-blog category list
cli-anything-blog category create <name>
cli-anything-blog category edit <id> <name>
cli-anything-blog category delete <id>
```

### 4. `comment` - Comment Operations
```
cli-anything-blog comment list <article-id> [--page N] [--size N]
cli-anything-blog comment publish <article-id> <content> [--anonymous-name STR]
cli-anything-blog comment delete <id>
```

### 5. `admin` - Admin Operations (requires admin role)
```
cli-anything-blog admin dashboard
cli-anything-blog admin user list [--keyword STR] [--page N] [--size N]
cli-anything-blog admin user disable <user-id>
cli-anything-blog admin article list [--keyword STR] [--page N] [--size N]
cli-anything-blog admin comment list [--keyword STR] [--page N] [--size N]
cli-anything-blog admin audit list [--actor ID] [--event TYPE] [--start TIME] [--end TIME]
cli-anything-blog admin category list [--page N] [--size N]
cli-anything-blog admin review pending [--page N] [--size N]
cli-anything-blog admin review approve <comment-id>
cli-anything-blog admin review reject <comment-id>
cli-anything-blog admin word list [--page N] [--size N]
cli-anything-blog admin word add <word> [--category STR]
cli-anything-blog admin word delete <id>
```

### 6. `like` - Like Operations
```
cli-anything-blog like toggle <type> <target-id>
cli-anything-blog like status <type> <target-id>
cli-anything-blog like batch <type> <ids>
```

### 7. `favorite` - Favorite Operations
```
cli-anything-blog favorite toggle <article-id>
cli-anything-blog favorite status <article-id>
cli-anything-blog favorite batch <ids>
cli-anything-blog favorite my [--page N] [--size N]
```

### 8. `session` - Session Management
```
cli-anything-blog session status
cli-anything-blog session clear
```

## State Model

### Session State (stored in ~/.cli-anything-blog/session.json)
```json
{
  "current_user_id": 123,
  "username": "johndoe",
  "role": 0,
  "access_token": "eyJ...",
  "refresh_token": "eyJ...",
  "token_expires_at": "2024-01-15T10:30:00Z",
  "project_path": "/path/to/blog-system"
}
```

### Project Configuration (stored in project/.cli-anything-blog.json)
```json
{
  "database_path": "instance/blog.db",
  "admin_username": "admin",
  "admin_password": "123456"
}
```

## Output Formats

### Default (Human-readable)
```
Article #42: "My First Blog Post"
  Category: 技术
  Author: johndoe
  Created: 2024-01-15 10:30:00
  Likes: 128 | Favorites: 45
  Content: (truncated to 100 chars)...
```

### JSON Mode (`--json`)
```json
{
  "success": true,
  "message": "Article retrieved",
  "data": {
    "id": 42,
    "title": "My First Blog Post",
    "content": "...",
    "category_id": 1,
    "category_name": "技术",
    "user_id": 123,
    "username": "johndoe",
    "create_time": "2024-01-15T10:30:00Z",
    "update_time": null,
    "like_count": 128,
    "favorite_count": 45
  }
}
```

### Error Output
```json
{
  "success": false,
  "error": {
    "code": "NOT_FOUND",
    "message": "Article not found",
    "details": {"article_id": 999}
  }
}
```

## REPL Mode

The CLI supports interactive REPL mode:
```
$ cli-anything-blog repl
blog> user login admin 123456
✓ Logged in as admin (role: admin)
blog> article list --size 5
[Lists 5 articles]
blog> category create "生活"
✓ Category created: 生活 (id: 5)
blog> exit
```

## Error Handling

| Error Type | HTTP Code | CLI Behavior |
|------------|-----------|--------------|
| ValidationError | 400 | Show validation message |
| LookupError | 404 | Show "not found" message |
| PermissionError | 403 | Show "permission denied" message |
| AuthenticationError | 401 | Prompt for re-login |

## Agent Integration

For AI agent consumption:
1. Always use `--json` flag for structured output
2. Session tokens stored in `~/.cli-anything-blog/session.json`
3. State persisted across commands
4. Clear error codes for programmatic handling