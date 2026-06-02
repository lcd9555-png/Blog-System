"""MCP (Model Context Protocol) server for Blog System CLI."""

from __future__ import annotations

import json
from typing import Any, Optional

from cli_anything.blog.core import (
    BlogClient,
    ProjectConfig,
    load_project_config,
    find_project_root,
)
from pathlib import Path


class BlogMCPServer:
    """MCP server wrapper for Blog System CLI operations."""

    def __init__(self, project_path: Optional[str] = None):
        if project_path:
            config = load_project_config(Path(project_path))
        else:
            p = find_project_root(Path.cwd()) or Path.cwd()
            config = load_project_config(p)
        self.client = BlogClient(config)

    # ============ Auth Tools ============

    def login(self, username: str, password: str, remember: bool = False) -> dict:
        """Login to Blog System.

        Args:
            username: User username
            password: User password
            remember: Whether to remember the session

        Returns:
            Login result with user info
        """
        success, body = self.client.login(username, password, remember)
        return self._format_result(success, body)

    def logout(self) -> dict:
        """Logout from Blog System."""
        success, body = self.client.logout()
        return self._format_result(success, body)

    def get_user_info(self) -> dict:
        """Get current user information."""
        success, body = self.client.get_user_info()
        return self._format_result(success, body)

    def register(self, username: str, password: str, confirm_password: str) -> dict:
        """Register a new user."""
        success, body = self.client.register(username, password, confirm_password)
        return self._format_result(success, body)

    # ============ Article Tools ============

    def list_articles(
        self,
        page: int = 1,
        page_size: int = 10,
        category_id: Optional[int] = None,
        keyword: Optional[str] = None,
    ) -> dict:
        """List articles with pagination.

        Args:
            page: Page number (default 1)
            page_size: Items per page (default 10)
            category_id: Filter by category ID
            keyword: Search keyword

        Returns:
            Paginated list of articles
        """
        success, body = self.client.list_articles(page, page_size, category_id, keyword)
        return self._format_result(success, body)

    def get_article(self, article_id: int) -> dict:
        """Get article details by ID.

        Args:
            article_id: Article ID

        Returns:
            Article details
        """
        success, body = self.client.get_article(article_id)
        return self._format_result(success, body)

    def publish_article(self, title: str, content: str, category_id: int) -> dict:
        """Publish a new article (requires authentication).

        Args:
            title: Article title
            content: Article content
            category_id: Category ID

        Returns:
            Published article info
        """
        success, body = self.client.publish_article(title, content, category_id)
        return self._format_result(success, body)

    def edit_article(self, article_id: int, title: str, content: str, category_id: int) -> dict:
        """Edit an existing article (requires authentication).

        Args:
            article_id: Article ID to edit
            title: New title
            content: New content
            category_id: New category ID

        Returns:
            Updated article info
        """
        success, body = self.client.edit_article(article_id, title, content, category_id)
        return self._format_result(success, body)

    def delete_article(self, article_id: int) -> dict:
        """Delete an article (requires authentication).

        Args:
            article_id: Article ID to delete

        Returns:
            Deletion result
        """
        success, body = self.client.delete_article(article_id)
        return self._format_result(success, body)

    # ============ Category Tools ============

    def list_categories(self) -> dict:
        """List all categories."""
        success, body = self.client.list_categories()
        return self._format_result(success, body)

    def create_category(self, name: str) -> dict:
        """Create a new category (admin only)."""
        success, body = self.client.create_category(name)
        return self._format_result(success, body)

    def edit_category(self, category_id: int, name: str) -> dict:
        """Edit a category (admin only)."""
        success, body = self.client.edit_category(category_id, name)
        return self._format_result(success, body)

    def delete_category(self, category_id: int) -> dict:
        """Delete a category (admin only)."""
        success, body = self.client.delete_category(category_id)
        return self._format_result(success, body)

    # ============ Comment Tools ============

    def list_comments(self, article_id: int, page: int = 1, page_size: int = 10) -> dict:
        """List comments for an article."""
        success, body = self.client.list_comments(article_id, page, page_size)
        return self._format_result(success, body)

    def publish_comment(
        self,
        article_id: int,
        content: str,
        anonymous_name: Optional[str] = None,
    ) -> dict:
        """Publish a comment."""
        success, body = self.client.publish_comment(article_id, content, anonymous_name)
        return self._format_result(success, body)

    def delete_comment(self, comment_id: int) -> dict:
        """Delete a comment (requires authentication)."""
        success, body = self.client.delete_comment(comment_id)
        return self._format_result(success, body)

    # ============ Like Tools ============

    def toggle_like(self, target_type: str, target_id: int) -> dict:
        """Toggle like on article or comment (requires authentication).

        Args:
            target_type: 'article' or 'comment'
            target_id: Target ID
        """
        success, body = self.client.toggle_like(target_type, target_id)
        return self._format_result(success, body)

    def get_like_status(self, target_type: str, target_id: int) -> dict:
        """Get like status for target."""
        success, body = self.client.get_like_status(target_type, target_id)
        return self._format_result(success, body)

    # ============ Favorite Tools ============

    def toggle_favorite(self, article_id: int) -> dict:
        """Toggle favorite on article (requires authentication)."""
        success, body = self.client.toggle_favorite(article_id)
        return self._format_result(success, body)

    def get_my_favorites(self, page: int = 1, page_size: int = 10) -> dict:
        """Get user's favorite articles (requires authentication)."""
        success, body = self.client.get_my_favorites(page, page_size)
        return self._format_result(success, body)

    # ============ Admin Tools ============

    def admin_dashboard(self) -> dict:
        """Get admin dashboard stats (admin only)."""
        success, body = self.client.admin_dashboard()
        return self._format_result(success, body)

    def admin_list_users(self, page: int = 1, page_size: int = 10, keyword: Optional[str] = None) -> dict:
        """List all users (admin only)."""
        success, body = self.client.admin_list_users(page, page_size, keyword)
        return self._format_result(success, body)

    def admin_disable_user(self, user_id: int) -> dict:
        """Disable a user (admin only)."""
        success, body = self.client.admin_disable_user(user_id)
        return self._format_result(success, body)

    def admin_list_pending_comments(self, page: int = 1, page_size: int = 10) -> dict:
        """List pending comments for review (admin only)."""
        success, body = self.client.admin_list_pending_comments(page, page_size)
        return self._format_result(success, body)

    def admin_review_comment(self, comment_id: int, approved: bool) -> dict:
        """Approve or reject a comment (admin only)."""
        success, body = self.client.admin_review_comment(comment_id, approved)
        return self._format_result(success, body)

    def admin_list_sensitive_words(self, page: int = 1, page_size: int = 50) -> dict:
        """List sensitive words (admin only)."""
        success, body = self.client.admin_list_sensitive_words(page, page_size)
        return self._format_result(success, body)

    def admin_add_sensitive_word(self, word: str, category: str = "spam") -> dict:
        """Add a sensitive word (admin only)."""
        success, body = self.client.admin_add_sensitive_word(word, category)
        return self._format_result(success, body)

    def admin_delete_sensitive_word(self, word_id: int) -> dict:
        """Delete a sensitive word (admin only)."""
        success, body = self.client.admin_delete_sensitive_word(word_id)
        return self._format_result(success, body)

    # ============ Session Tools ============

    def session_status(self) -> dict:
        """Get current session status."""
        state = self.client.get_session_state()
        return {
            "success": True,
            "authenticated": state.is_authenticated,
            "is_admin": state.is_admin,
            "username": state.username,
            "user_id": state.current_user_id,
        }

    # ============ Helpers ============

    def _format_result(self, success: bool, body: dict) -> dict:
        """Format API result for MCP response."""
        if success:
            return {
                "success": True,
                "message": body.get("message", "Success"),
                "data": body.get("data", {}),
            }
        else:
            return {
                "success": False,
                "error": body.get("message", "Unknown error"),
                "details": body,
            }

    def get_tools(self) -> list[dict]:
        """Get list of available MCP tools."""
        return [
            {
                "name": "blog_login",
                "description": "Login to Blog System",
                "parameters": {
                    "username": {"type": "string", "description": "Username"},
                    "password": {"type": "string", "description": "Password"},
                    "remember": {"type": "boolean", "description": "Remember session", "default": False},
                },
            },
            {
                "name": "blog_logout",
                "description": "Logout from Blog System",
                "parameters": {},
            },
            {
                "name": "blog_list_articles",
                "description": "List articles with pagination and filters",
                "parameters": {
                    "page": {"type": "integer", "default": 1},
                    "page_size": {"type": "integer", "default": 10},
                    "category_id": {"type": "integer", "description": "Filter by category"},
                    "keyword": {"type": "string", "description": "Search keyword"},
                },
            },
            {
                "name": "blog_get_article",
                "description": "Get article details by ID",
                "parameters": {
                    "article_id": {"type": "integer", "description": "Article ID"},
                },
            },
            {
                "name": "blog_publish_article",
                "description": "Publish a new article (requires authentication)",
                "parameters": {
                    "title": {"type": "string", "description": "Article title"},
                    "content": {"type": "string", "description": "Article content"},
                    "category_id": {"type": "integer", "description": "Category ID"},
                },
            },
            {
                "name": "blog_list_categories",
                "description": "List all categories",
                "parameters": {},
            },
            {
                "name": "blog_publish_comment",
                "description": "Publish a comment on an article",
                "parameters": {
                    "article_id": {"type": "integer", "description": "Article ID"},
                    "content": {"type": "string", "description": "Comment content"},
                    "anonymous_name": {"type": "string", "description": "Optional anonymous name"},
                },
            },
            {
                "name": "blog_toggle_like",
                "description": "Toggle like on article or comment",
                "parameters": {
                    "target_type": {"type": "string", "enum": ["article", "comment"]},
                    "target_id": {"type": "integer"},
                },
            },
            {
                "name": "blog_toggle_favorite",
                "description": "Toggle favorite on article",
                "parameters": {
                    "article_id": {"type": "integer"},
                },
            },
            {
                "name": "blog_admin_dashboard",
                "description": "Get admin dashboard stats (admin only)",
                "parameters": {},
            },
            {
                "name": "blog_session_status",
                "description": "Get current session status",
                "parameters": {},
            },
        ]