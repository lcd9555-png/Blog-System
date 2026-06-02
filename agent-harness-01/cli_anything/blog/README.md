# CLI Anything - Blog System

A stateful CLI harness for the Blog System Flask application.

## Installation

```bash
pip install cli-anything-blog
```

Or install from source:

```bash
cd agent-harness
pip install -e .
```

## Usage

### One-shot Commands

```bash
# User management
cli-anything-blog user register johndoe password123 password123
cli-anything-blog user login johndoe password123 --remember
cli-anything-blog user info
cli-anything-blog logout

# Article management
cli-anything-blog article list --category 1 --page 1 --size 10
cli-anything-blog article detail 42
cli-anything-blog article publish "My Title" "My content..." --category 1
cli-anything-blog article edit 42 "New Title" "New content..." --category 1
cli-anything-blog article delete 42

# Category management
cli-anything-blog category list
cli-anything-blog category create "Technology"
cli-anything-blog category edit 1 "Tech"
cli-anything-blog category delete 1

# Comments
cli-anything-blog comment list 42 --page 1 --size 10
cli-anything-blog comment publish 42 "Great article!"
cli-anything-blog comment delete 5

# Likes & Favorites
cli-anything-blog like toggle article 42
cli-anything-blog like status article 42
cli-anything-blog favorite toggle 42
cli-anything-blog favorite my

# Admin commands
cli-anything-blog admin dashboard
cli-anything-blog admin user list --keyword john
cli-anything-blog admin user disable 5
cli-anything-blog admin articles
cli-anything-blog admin review pending
cli-anything-blog admin review approve 5
cli-anything-blog admin word list
cli-anything-blog admin word add spamword

# Session management
cli-anything-blog session status
cli-anything-blog session clear
```

### JSON Output

All commands support `--json` for structured output:

```bash
cli-anything-blog --json article list
cli-anything-blog --json article detail 42
```

### REPL Mode

Interactive REPL mode:

```bash
cli-anything-blog repl
```

```
blog> user login admin 123456
✓ Logged in as admin (role: admin)
blog> article list --size 5
[Lists 5 articles]
blog> category create "生活"
✓ Category created: 生活 (id: 5)
blog> exit
Goodbye!
```

## Configuration

Project configuration is stored in `.cli-anything-blog.json`:

```json
{
  "database_path": "instance/blog.db",
  "admin_username": "admin",
  "admin_password": "123456",
  "base_url": "http://localhost:5000"
}
```

Session state is stored in `~/.cli-anything-blog/session.json`.

## Requirements

- Python 3.13+
- requests
- click
- prompt_toolkit

## License

MIT