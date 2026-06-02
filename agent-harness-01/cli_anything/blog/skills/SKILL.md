---
name: cli-anything-blog
version: 0.1.0
description: Stateful CLI harness for Blog System Flask application
package: cli-anything-blog
executable: cli-anything-blog
commands:
  user: User management (register, login, logout, info, change-password, articles, comments)
  article: Article operations (list, detail, publish, edit, delete)
  category: Category operations (list, create, edit, delete)
  comment: Comment operations (list, publish, delete)
  like: Like operations (toggle, status, batch)
  favorite: Favorite operations (toggle, status, batch, my)
  admin: Admin operations (dashboard, user management, review, sensitive words)
  session: Session management (status, clear)
  repl: Interactive REPL mode
---

# CLI Anything - Blog System

A stateful CLI harness for the Blog System Flask application. Provides scriptable access to all blog operations with JSON output for AI agent consumption.

## Installation

```bash
pip install cli-anything-blog
```

## Global Options

- `--json` - Output in JSON format (recommended for AI agents)
- `--project PATH` - Specify project directory

## Command Groups

### User Management

```bash
# Register new user
cli-anything-blog user register <username> <password> <confirm_password>

# Login
cli-anything-blog user login <username> <password> [--remember]

# Logout
cli-anything-blog user logout

# Get current user info
cli-anything-blog user info

# Change password
cli-anything-blog user change-password <old> <new> <confirm_new>

# List user's articles
cli-anything-blog user articles [--page N] [--size N]

# List user's comments
cli-anything-blog user comments [--page N] [--size N]
```

### Article Operations

```bash
# List articles
cli-anything-blog article list [--category ID] [--keyword STR] [--page N] [--size N]

# Get article detail
cli-anything-blog article detail <article_id>

# Publish article (requires login)
cli-anything-blog article publish <title> <content> --category <id>

# Edit article
cli-anything-blog article edit <article_id> <title> <content> --category <id>

# Delete article
cli-anything-blog article delete <article_id>
```

### Category Operations

```bash
# List categories
cli-anything-blog category list

# Create category (admin only)
cli-anything-blog category create <name>

# Edit category (admin only)
cli-anything-blog category edit <category_id> <name>

# Delete category (admin only)
cli-anything-blog category delete <category_id>
```

### Comment Operations

```bash
# List comments for article
cli-anything-blog comment list <article_id> [--page N] [--size N]

# Publish comment
cli-anything-blog comment publish <article_id> <content> [--anonymous-name STR]

# Delete comment
cli-anything-blog comment delete <comment_id>
```

### Like Operations

```bash
# Toggle like on article or comment
cli-anything-blog like toggle <type> <target_id>

# Get like status
cli-anything-blog like status <type> <target_id>

# Batch get like status
cli-anything-blog like batch <type> <comma_separated_ids>
```

### Favorite Operations

```bash
# Toggle favorite on article
cli-anything-blog favorite toggle <article_id>

# Get favorite status
cli-anything-blog favorite status <article_id>

# Batch get favorite status
cli-anything-blog favorite batch <comma_separated_ids>

# List user's favorites
cli-anything-blog favorite my [--page N] [--size N]
```

### Admin Operations

```bash
# Dashboard stats
cli-anything-blog admin dashboard

# User management
cli-anything-blog admin user list [--keyword STR] [--page N] [--size N]
cli-anything-blog admin user disable <user_id>

# Article/Comment management
cli-anything-blog admin articles [--keyword STR] [--page N] [--size N]
cli-anything-blog admin comments [--keyword STR] [--page N] [--size N]

# Audit logs
cli-anything-blog admin audit [--actor ID] [--event TYPE] [--start TIME] [--end TIME]

# Comment review
cli-anything-blog admin review pending [--page N] [--size N]
cli-anything-blog admin review approve <comment_id>
cli-anything-blog admin review reject <comment_id>

# Sensitive word management
cli-anything-blog admin word list [--page N] [--size N]
cli-anything-blog admin word add <word> [--category STR]
cli-anything-blog admin word delete <word_id>
```

### Session Management

```bash
# Show session status
cli-anything-blog session status

# Clear session
cli-anything-blog session clear
```

### REPL Mode

```bash
# Start interactive REPL
cli-anything-blog repl
```

## JSON Output Format

### Success Response

```json
{
  "success": true,
  "message": "Article retrieved",
  "data": {
    "id": 42,
    "title": "Article Title",
    "content": "...",
    "category_id": 1,
    "category_name": "Technology",
    "user_id": 123,
    "username": "author",
    "create_time": "2024-01-15T10:30:00Z",
    "update_time": null
  }
}
```

### Error Response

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

## Agent Integration Guide

### For AI Agents

1. **Always use `--json` flag** for structured, parseable output
2. **Session persistence**: Tokens stored in `~/.cli-anything-blog/session.json`
3. **Authentication flow**: Register/Login → Store tokens → Use authenticated commands
4. **Error handling**: Check `success` field, handle errors via `error.code`

### Recommended Workflow

1. Check session status first:
   ```bash
   cli-anything-blog --json session status
   ```

2. If not authenticated, login:
   ```bash
   cli-anything-blog --json user login <username> <password>
   ```

3. Perform operations with JSON output:
   ```bash
   cli-anything-blog --json article list
   cli-anything-blog --json article publish "Title" "Content" --category 1
   ```

4. Logout when done:
   ```bash
   cli-anything-blog --json user logout
   ```

### Common Error Codes

| Code | Meaning |
|------|---------|
| `NOT_AUTHENTICATED` | User not logged in |
| `NOT_FOUND` | Resource not found |
| `PERMISSION_DENIED` | Insufficient permissions |
| `VALIDATION_ERROR` | Invalid input data |
| `NETWORK_ERROR` | Connection failed |

## Requirements

- Python 3.13+
- requests
- click
- prompt_toolkit

## License

MIT