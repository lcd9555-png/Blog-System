"""Output formatting for human-readable and JSON modes."""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any, Optional
from dataclasses import dataclass


@dataclass
class CLIResult:
    """Represents a CLI command result."""
    success: bool
    message: str
    data: Optional[dict] = None
    error_code: Optional[str] = None
    error_details: Optional[dict] = None

    def to_json_dict(self) -> dict:
        """Convert to JSON-serializable dictionary."""
        if self.success:
            return {
                "success": True,
                "message": self.message,
                "data": self.data,
            }
        else:
            return {
                "success": False,
                "error": {
                    "code": self.error_code or "UNKNOWN",
                    "message": self.message,
                    "details": self.error_details,
                },
            }

    def to_json(self) -> str:
        """Convert to JSON string."""
        return json.dumps(self.to_json_dict(), indent=2, ensure_ascii=False)


def format_article_human(article: dict, truncate: int = 100) -> str:
    """Format article for human-readable output."""
    content = article.get("content", "")
    if len(content) > truncate:
        content = content[:truncate] + "..."

    lines = [
        f"Article #{article.get('id')}: \"{article.get('title')}\"",
        f"  Category: {article.get('category_name', 'N/A')}",
        f"  Author: {article.get('username', 'N/A')}",
        f"  Created: {format_datetime(article.get('create_time'))}",
    ]
    if article.get("update_time"):
        lines.append(f"  Updated: {format_datetime(article.get('update_time'))}")

    likes = article.get("like_count", 0)
    favorites = article.get("favorite_count", 0)
    if likes or favorites:
        lines.append(f"  Likes: {likes} | Favorites: {favorites}")

    lines.append(f"  Content: {content}")
    return "\n".join(lines)


def format_category_human(category: dict) -> str:
    """Format category for human-readable output."""
    count = category.get("article_count", 0)
    return f"Category #{category.get('id')}: \"{category.get('name')}\" ({count} articles)"


def format_comment_human(comment: dict) -> str:
    """Format comment for human-readable output."""
    return (
        f"Comment #{comment.get('id')}: \"{comment.get('content')[:50]}...\"\n"
        f"  Author: {comment.get('username', 'Anonymous')}\n"
        f"  Created: {format_datetime(comment.get('create_time'))}"
    )


def format_user_human(user: dict) -> str:
    """Format user for human-readable output."""
    role_str = "admin" if user.get("role") == 1 else "user"
    status_str = "disabled" if user.get("status") == 1 else "active"
    avatar = user.get("avatar_url") or "none"
    return (
        f"User #{user.get('id')}: \"{user.get('username')}\"\n"
        f"  Role: {role_str} | Status: {status_str}\n"
        f"  Avatar: {avatar}\n"
        f"  Created: {format_datetime(user.get('create_time'))}"
    )


def format_datetime(dt_str: Optional[str]) -> str:
    """Format datetime string for display."""
    if not dt_str:
        return "N/A"
    try:
        # Parse ISO format
        dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    except (ValueError, TypeError):
        return dt_str


def format_list_human(items: list, formatter: callable, title: str = "Items") -> str:
    """Format a list of items for human-readable output."""
    if not items:
        return f"{title}: (none)"

    lines = [f"{title}:"]
    for item in items:
        lines.append(formatter(item))
        lines.append("")  # Blank line between items
    return "\n".join(lines).rstrip()


def format_pagination_human(data: dict, formatter: callable, title: str = "Items") -> str:
    """Format paginated data for human-readable output."""
    total = data.get("total", 0)
    page = data.get("page", 1)
    pages = data.get("pages", 1)
    page_size = data.get("page_size", 10)

    header = f"{title} (page {page}/{pages}, showing {len(data.get('list', []))} of {total} total)"
    return format_list_human(data.get("list", []), formatter, header)


def format_success(message: str, data: Optional[dict] = None, json_mode: bool = False) -> str:
    """Format success message."""
    if json_mode:
        result = CLIResult(success=True, message=message, data=data)
        return result.to_json()
    prefix = "[OK]"  # ASCII-compatible checkmark
    if data:
        return f"{prefix} {message}\n{json.dumps(data, indent=2, ensure_ascii=False)}"
    return f"{prefix} {message}"


def format_error(
    message: str,
    code: str = "ERROR",
    details: Optional[dict] = None,
    json_mode: bool = False
) -> str:
    """Format error message."""
    if json_mode:
        result = CLIResult(success=False, message=message, error_code=code, error_details=details)
        return result.to_json()
    prefix = "[ERROR]"  # ASCII-compatible X mark
    return f"{prefix} {message}"


def format_like_status(data: dict) -> str:
    """Format like/favorite status."""
    liked = data.get("liked", False)
    count = data.get("count", 0)
    state = "liked" if liked else "not liked"
    return f"Status: {state} | Count: {count}"