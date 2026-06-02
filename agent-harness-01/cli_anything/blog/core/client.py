"""HTTP client for communicating with the Blog System Flask application."""

from __future__ import annotations

import json
import os
from datetime import datetime, UTC, timedelta
from typing import Any, Optional
from pathlib import Path

import requests

from cli_anything.blog.core.session import (
    SessionState,
    load_session,
    save_session,
    clear_session,
)
from cli_anything.blog.core.project import ProjectConfig


class BlogClient:
    """HTTP client for Blog System API."""

    def __init__(self, config: ProjectConfig):
        self.config = config
        self.base_url = config.base_url.rstrip("/")
        self._session: Optional[SessionState] = None
        # Disable proxy for localhost
        self._proxies = {
            "http": None,
            "https": None,
        }
        # Also disable via environment
        os.environ.pop("http_proxy", None)
        os.environ.pop("https_proxy", None)
        os.environ.pop("HTTP_PROXY", None)
        os.environ.pop("HTTPS_PROXY", None)
        os.environ.pop("all_proxy", None)
        os.environ.pop("ALL_PROXY", None)

    def _load_session(self) -> SessionState:
        """Load session state."""
        if self._session is None:
            self._session = load_session()
        return self._session

    def _save_session(self, state: SessionState) -> None:
        """Save session state."""
        self._session = state
        save_session(state)

    def _get_headers(self) -> dict:
        """Get request headers with authentication."""
        headers = {"Content-Type": "application/json"}
        state = self._load_session()
        if state.access_token:
            headers["Authorization"] = f"Bearer {state.access_token}"
        return headers

    def _get_cookies(self) -> dict:
        """Get request cookies."""
        state = self._load_session()
        cookies = {}
        if state.refresh_token:
            cookies["blog_refresh_token"] = state.refresh_token
        return cookies

    def _request(
        self,
        method: str,
        endpoint: str,
        params: Optional[dict] = None,
        data: Optional[dict] = None,
        require_auth: bool = False,
    ) -> tuple[bool, dict]:
        """Make HTTP request to API."""
        state = self._load_session()

        if require_auth and not state.is_authenticated:
            return False, {"error": "NOT_AUTHENTICATED", "message": "Please login first"}

        url = f"{self.base_url}{endpoint}"
        headers = self._get_headers()
        cookies = self._get_cookies()

        try:
            response = requests.request(
                method,
                url,
                params=params,
                json=data,
                headers=headers,
                cookies=cookies,
                timeout=30,
                proxies=self._proxies,
            )

            # Handle token expiration
            if response.status_code == 401 and state.refresh_token:
                # Try to refresh token
                refreshed = self._refresh_token()
                if refreshed:
                    # Retry request with new token
                    headers = self._get_headers()
                    response = requests.request(
                        method,
                        url,
                        params=params,
                        json=data,
                        headers=headers,
                        cookies=cookies,
                        timeout=30,
                    )

            return self._handle_response(response)
        except requests.RequestException as e:
            return False, {"error": "NETWORK_ERROR", "message": str(e)}

    def _handle_response(self, response: requests.Response) -> tuple[bool, dict]:
        """Handle HTTP response."""
        try:
            body = response.json()
        except json.JSONDecodeError:
            body = {"message": response.text}

        if response.status_code >= 200 and response.status_code < 300:
            return True, body
        else:
            return False, {
                "error": "API_ERROR",
                "code": response.status_code,
                "message": body.get("message", "Unknown error"),
                "details": body,
            }

    def _refresh_token(self) -> bool:
        """Refresh access token using refresh token."""
        state = self._load_session()
        if not state.refresh_token:
            return False

        url = f"{self.base_url}/api/v1/auth/refresh"
        data = {"refresh_token": state.refresh_token}

        try:
            response = requests.post(url, json=data, timeout=30)
            if response.status_code == 200:
                body = response.json()
                data = body.get("data", {})
                access_token = data.get("access_token")
                refresh_token = data.get("refresh_token")

                # Calculate expiry (30 minutes from now)
                expires_at = datetime.now(UTC) + timedelta(minutes=30)

                new_state = SessionState(
                    current_user_id=state.current_user_id,
                    username=state.username,
                    role=state.role,
                    access_token=access_token,
                    refresh_token=refresh_token,
                    token_expires_at=expires_at.isoformat(),
                    project_path=state.project_path,
                )
                self._save_session(new_state)
                return True
        except requests.RequestException:
            pass

        # Refresh failed, clear session
        self._clear_session_state()
        return False

    def _clear_session_state(self) -> None:
        """Clear session state."""
        self._session = None
        clear_session()

    # ============ Auth Operations ============

    def register(self, username: str, password: str, confirm_password: str) -> tuple[bool, dict]:
        """Register new user."""
        return self._request(
            "POST",
            "/api/v1/user/register",
            data={"username": username, "password": password, "confirm_password": confirm_password},
        )

    def login(self, username: str, password: str, remember: bool = False) -> tuple[bool, dict]:
        """Login user."""
        success, body = self._request(
            "POST",
            "/api/v1/user/login",
            data={"username": username, "password": password, "remember_me": remember},
        )

        if success:
            data = body.get("data", {})
            access_token = data.get("access_token")
            refresh_token = data.get("refresh_token")
            role = data.get("role", 0)

            # Calculate expiry (30 minutes from now)
            expires_at = datetime.now(UTC) + timedelta(minutes=30)

            # First, save session with token so subsequent requests can use it
            temp_state = SessionState(
                current_user_id=1,  # temporary, will be updated
                username=username,
                role=role,
                access_token=access_token,
                refresh_token=refresh_token,
                token_expires_at=expires_at.isoformat(),
                project_path=str(Path.cwd()),
            )
            self._save_session(temp_state)

            # Now get user info with the saved token
            user_success, user_body = self._request(
                "GET",
                "/api/v1/user/get_info",
                require_auth=True,
            )

            user_id = None
            if user_success:
                user_data = user_body.get("data", {})
                user_id = user_data.get("id")
                role = user_data.get("role", role)

            # Update session with correct user_id
            final_state = SessionState(
                current_user_id=user_id,
                username=username,
                role=role,
                access_token=access_token,
                refresh_token=refresh_token,
                token_expires_at=expires_at.isoformat(),
                project_path=str(Path.cwd()),
            )
            self._save_session(final_state)

        return success, body

    def logout(self) -> tuple[bool, dict]:
        """Logout user."""
        success, body = self._request("GET", "/api/v1/user/logout", require_auth=True)
        self._clear_session_state()
        return success, body

    def get_user_info(self) -> tuple[bool, dict]:
        """Get current user info."""
        return self._request("GET", "/api/v1/user/get_info", require_auth=True)

    def change_password(self, old_password: str, new_password: str, confirm_new: str) -> tuple[bool, dict]:
        """Change user password."""
        return self._request(
            "POST",
            "/api/v1/user/change_password",
            data={
                "old_password": old_password,
                "new_password": new_password,
                "confirm_new_password": confirm_new,
            },
            require_auth=True,
        )

    def get_user_articles(self, page: int = 1, page_size: int = 10) -> tuple[bool, dict]:
        """Get user's articles."""
        return self._request(
            "GET",
            "/api/v1/user/articles",
            params={"page": page, "page_size": page_size},
            require_auth=True,
        )

    def get_user_comments(self, page: int = 1, page_size: int = 10) -> tuple[bool, dict]:
        """Get user's comments."""
        return self._request(
            "GET",
            "/api/v1/user/comments",
            params={"page": page, "page_size": page_size},
            require_auth=True,
        )

    # ============ Article Operations ============

    def list_articles(
        self,
        page: int = 1,
        page_size: int = 10,
        category_id: Optional[int] = None,
        keyword: Optional[str] = None,
    ) -> tuple[bool, dict]:
        """List articles."""
        params = {"page": page, "page_size": page_size}
        if category_id:
            params["category_id"] = category_id
        if keyword:
            params["keyword"] = keyword
        return self._request("GET", "/api/v1/article/list", params=params)

    def get_article(self, article_id: int) -> tuple[bool, dict]:
        """Get article detail."""
        return self._request("GET", "/api/v1/article/detail", params={"article_id": article_id})

    def publish_article(self, title: str, content: str, category_id: int) -> tuple[bool, dict]:
        """Publish new article."""
        return self._request(
            "POST",
            "/api/v1/article/publish",
            data={"title": title, "content": content, "category_id": category_id},
            require_auth=True,
        )

    def edit_article(self, article_id: int, title: str, content: str, category_id: int) -> tuple[bool, dict]:
        """Edit article."""
        return self._request(
            "POST",
            "/api/v1/article/edit",
            data={"article_id": article_id, "title": title, "content": content, "category_id": category_id},
            require_auth=True,
        )

    def delete_article(self, article_id: int) -> tuple[bool, dict]:
        """Delete article."""
        return self._request(
            "POST",
            "/api/v1/article/delete",
            data={"article_id": article_id},
            require_auth=True,
        )

    # ============ Category Operations ============

    def list_categories(self) -> tuple[bool, dict]:
        """List categories."""
        return self._request("GET", "/api/v1/category/list")

    def create_category(self, name: str) -> tuple[bool, dict]:
        """Create category (admin only)."""
        return self._request(
            "POST",
            "/api/v1/admin/category/create",
            data={"name": name},
            require_auth=True,
        )

    def edit_category(self, category_id: int, name: str) -> tuple[bool, dict]:
        """Edit category (admin only)."""
        return self._request(
            "POST",
            "/api/v1/admin/category/edit",
            data={"category_id": category_id, "name": name},
            require_auth=True,
        )

    def delete_category(self, category_id: int) -> tuple[bool, dict]:
        """Delete category (admin only)."""
        return self._request(
            "POST",
            "/api/v1/admin/category/delete",
            data={"category_id": category_id},
            require_auth=True,
        )

    # ============ Comment Operations ============

    def list_comments(self, article_id: int, page: int = 1, page_size: int = 10) -> tuple[bool, dict]:
        """List comments for article."""
        return self._request(
            "GET",
            "/api/v1/comment/list",
            params={"article_id": article_id, "page": page, "page_size": page_size},
        )

    def publish_comment(
        self,
        article_id: int,
        content: str,
        anonymous_name: Optional[str] = None,
    ) -> tuple[bool, dict]:
        """Publish comment."""
        data = {"article_id": article_id, "content": content}
        if anonymous_name:
            data["anonymous_name"] = anonymous_name
        return self._request("POST", "/api/v1/comment/publish", data=data)

    def delete_comment(self, comment_id: int) -> tuple[bool, dict]:
        """Delete comment."""
        return self._request(
            "POST",
            "/api/v1/comment/delete",
            data={"comment_id": comment_id},
            require_auth=True,
        )

    # ============ Like Operations ============

    def toggle_like(self, target_type: str, target_id: int) -> tuple[bool, dict]:
        """Toggle like."""
        return self._request(
            "POST",
            "/api/v1/like",
            data={"target_type": target_type, "target_id": target_id},
            require_auth=True,
        )

    def get_like_status(self, target_type: str, target_id: int) -> tuple[bool, dict]:
        """Get like status."""
        return self._request(
            "GET",
            "/api/v1/like/status",
            params={"target_type": target_type, "target_id": target_id},
        )

    def get_like_batch(self, target_type: str, target_ids: list[int]) -> tuple[bool, dict]:
        """Batch get like status."""
        ids_str = ",".join(str(id) for id in target_ids)
        return self._request(
            "GET",
            "/api/v1/like/batch",
            params={"target_type": target_type, "target_ids": ids_str},
        )

    # ============ Favorite Operations ============

    def toggle_favorite(self, article_id: int) -> tuple[bool, dict]:
        """Toggle favorite."""
        return self._request(
            "POST",
            "/api/v1/favorite",
            data={"target_type": "article", "target_id": article_id},
            require_auth=True,
        )

    def get_favorite_status(self, article_id: int) -> tuple[bool, dict]:
        """Get favorite status."""
        return self._request(
            "GET",
            "/api/v1/favorite/status",
            params={"target_type": "article", "target_id": article_id},
        )

    def get_favorite_batch(self, article_ids: list[int]) -> tuple[bool, dict]:
        """Batch get favorite status."""
        ids_str = ",".join(str(id) for id in article_ids)
        return self._request(
            "GET",
            "/api/v1/favorite/batch",
            params={"target_type": "article", "target_ids": ids_str},
        )

    def get_my_favorites(self, page: int = 1, page_size: int = 10) -> tuple[bool, dict]:
        """Get my favorites."""
        return self._request(
            "GET",
            "/api/v1/favorite/my",
            params={"page": page, "page_size": page_size},
            require_auth=True,
        )

    # ============ Admin Operations ============

    def admin_dashboard(self) -> tuple[bool, dict]:
        """Get admin dashboard stats."""
        return self._request("GET", "/api/v1/admin/dashboard", require_auth=True)

    def admin_list_users(
        self,
        page: int = 1,
        page_size: int = 10,
        keyword: Optional[str] = None,
    ) -> tuple[bool, dict]:
        """List users (admin only)."""
        params = {"page": page, "page_size": page_size}
        if keyword:
            params["keyword"] = keyword
        return self._request("GET", "/api/v1/admin/user/list", params=params, require_auth=True)

    def admin_disable_user(self, user_id: int) -> tuple[bool, dict]:
        """Disable user (admin only)."""
        return self._request(
            "POST",
            "/api/v1/admin/user/disable",
            data={"user_id": user_id},
            require_auth=True,
        )

    def admin_list_articles(
        self,
        page: int = 1,
        page_size: int = 10,
        keyword: Optional[str] = None,
    ) -> tuple[bool, dict]:
        """List all articles (admin only)."""
        params = {"page": page, "page_size": page_size}
        if keyword:
            params["keyword"] = keyword
        return self._request("GET", "/api/v1/admin/article/list", params=params, require_auth=True)

    def admin_list_comments(
        self,
        page: int = 1,
        page_size: int = 10,
        keyword: Optional[str] = None,
    ) -> tuple[bool, dict]:
        """List all comments (admin only)."""
        params = {"page": page, "page_size": page_size}
        if keyword:
            params["keyword"] = keyword
        return self._request("GET", "/api/v1/admin/comment/list", params=params, require_auth=True)

    def admin_list_audit_logs(
        self,
        page: int = 1,
        page_size: int = 10,
        actor_id: Optional[int] = None,
        event_type: Optional[str] = None,
        start_time: Optional[str] = None,
        end_time: Optional[str] = None,
    ) -> tuple[bool, dict]:
        """List audit logs (admin only)."""
        params = {"page": page, "page_size": page_size}
        if actor_id:
            params["actor_id"] = actor_id
        if event_type:
            params["event_type"] = event_type
        if start_time:
            params["start_time"] = start_time
        if end_time:
            params["end_time"] = end_time
        return self._request("GET", "/api/v1/admin/audit/list", params=params, require_auth=True)

    def admin_list_pending_comments(
        self,
        page: int = 1,
        page_size: int = 10,
    ) -> tuple[bool, dict]:
        """List pending comments for review (admin only)."""
        params = {"page": page, "page_size": page_size}
        return self._request("GET", "/api/v1/admin/comments/pending", params=params, require_auth=True)

    def admin_review_comment(self, comment_id: int, approved: bool) -> tuple[bool, dict]:
        """Review comment (admin only)."""
        return self._request(
            "POST",
            "/api/v1/admin/comment/review",
            data={"comment_id": comment_id, "approved": approved},
            require_auth=True,
        )

    def admin_list_sensitive_words(
        self,
        page: int = 1,
        page_size: int = 50,
    ) -> tuple[bool, dict]:
        """List sensitive words (admin only)."""
        params = {"page": page, "page_size": page_size}
        return self._request("GET", "/api/v1/admin/sensitive-words", params=params, require_auth=True)

    def admin_add_sensitive_word(self, word: str, category: str = "spam") -> tuple[bool, dict]:
        """Add sensitive word (admin only)."""
        return self._request(
            "POST",
            "/api/v1/admin/sensitive-word",
            data={"word": word, "category": category},
            require_auth=True,
        )

    def admin_delete_sensitive_word(self, word_id: int) -> tuple[bool, dict]:
        """Delete sensitive word (admin only)."""
        return self._request(
            "DELETE",
            f"/api/v1/admin/sensitive-word/{word_id}",
            require_auth=True,
        )

    # ============ Session Helpers ============

    def get_session_state(self) -> SessionState:
        """Get current session state."""
        return self._load_session()

    def is_authenticated(self) -> bool:
        """Check if authenticated."""
        return self._load_session().is_authenticated

    def is_admin(self) -> bool:
        """Check if current user is admin."""
        return self._load_session().is_admin