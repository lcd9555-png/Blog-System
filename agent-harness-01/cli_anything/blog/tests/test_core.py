"""Unit tests for CLI Anything Blog System core modules."""

from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime, UTC, timedelta
from pathlib import Path
from unittest import mock

import pytest

from cli_anything.blog.core.session import (
    SessionState,
    load_session,
    save_session,
    clear_session,
    SESSION_FILE,
)
from cli_anything.blog.core.project import (
    ProjectConfig,
    find_project_root,
    load_project_config,
    save_project_config,
    PROJECT_CONFIG_FILE,
)
from cli_anything.blog.core.output import (
    CLIResult,
    format_article_human,
    format_category_human,
    format_comment_human,
    format_user_human,
    format_datetime,
    format_success,
    format_error,
    format_like_status,
    format_pagination_human,
)
from cli_anything.blog.core.client import BlogClient


# ============ Session Tests ============

class TestSessionState:
    """Tests for SessionState."""

    def test_session_state_creation(self):
        """Test creating a session state."""
        state = SessionState(
            current_user_id=123,
            username="testuser",
            role=0,
            access_token="token123",
            refresh_token="refresh123",
            token_expires_at="2024-01-15T10:30:00Z",
            project_path="/path/to/project",
        )
        assert state.current_user_id == 123
        assert state.username == "testuser"
        assert state.role == 0
        assert state.access_token == "token123"
        assert state.refresh_token == "refresh123"

    def test_session_state_defaults(self):
        """Test default session state."""
        state = SessionState()
        assert state.current_user_id is None
        assert state.username is None
        assert state.role is None
        assert state.access_token is None

    def test_is_authenticated(self):
        """Test authentication check."""
        authenticated = SessionState(
            current_user_id=123,
            access_token="token",
        )
        not_authenticated = SessionState()
        assert authenticated.is_authenticated is True
        assert not_authenticated.is_authenticated is False

    def test_is_admin(self):
        """Test admin role check."""
        admin = SessionState(role=1)
        user = SessionState(role=0)
        none = SessionState(role=None)
        assert admin.is_admin is True
        assert user.is_admin is False
        assert none.is_admin is False

    def test_token_expiry(self):
        """Test token expiration check."""
        # Expired token
        expired = SessionState(
            token_expires_at="2020-01-01T00:00:00Z",
        )
        assert expired.is_token_expired is True

        # Valid token
        future = (datetime.now(UTC) + timedelta(hours=1)).isoformat()
        valid = SessionState(token_expires_at=future)
        assert valid.is_token_expired is False

        # No token
        none = SessionState()
        assert none.is_token_expired is True

    def test_to_dict_and_from_dict(self):
        """Test serialization and deserialization."""
        original = SessionState(
            current_user_id=123,
            username="test",
            role=1,
            access_token="token",
            refresh_token="refresh",
            token_expires_at="2024-01-15T10:30:00Z",
            project_path="/path",
        )
        data = original.to_dict()
        restored = SessionState.from_dict(data)
        assert restored.current_user_id == original.current_user_id
        assert restored.username == original.username
        assert restored.role == original.role


class TestSessionPersistence:
    """Tests for session persistence."""

    def test_save_and_load_session(self, tmp_path):
        """Test saving and loading session."""
        # Use temp directory for session file
        with mock.patch.object(
            type(SESSION_FILE),
            "parent",
            tmp_path,
        ):
            state = SessionState(
                current_user_id=42,
                username="saveduser",
                role=0,
            )
            save_session(state)
            loaded = load_session()
            assert loaded.current_user_id == 42
            assert loaded.username == "saveduser"

    def test_clear_session(self, tmp_path):
        """Test clearing session."""
        with mock.patch.object(
            type(SESSION_FILE),
            "parent",
            tmp_path,
        ):
            state = SessionState(
                current_user_id=123,
                username="toclear",
            )
            save_session(state)
            clear_session()
            loaded = load_session()
            assert loaded.current_user_id is None
            assert loaded.username is None

    def test_load_nonexistent_session(self, tmp_path):
        """Test loading when no session exists."""
        with mock.patch.object(
            type(SESSION_FILE),
            "parent",
            tmp_path,
        ):
            loaded = load_session()
            assert loaded.current_user_id is None


# ============ Project Tests ============

class TestProjectConfig:
    """Tests for ProjectConfig."""

    def test_project_config_creation(self):
        """Test creating project config."""
        config = ProjectConfig(
            database_path="custom.db",
            admin_username="custom_admin",
            admin_password="custom_pass",
            base_url="http://custom:8000",
        )
        assert config.database_path == "custom.db"
        assert config.admin_username == "custom_admin"

    def test_project_config_defaults(self):
        """Test default project config."""
        config = ProjectConfig()
        assert config.database_path == "instance/blog.db"
        assert config.admin_username == "admin"
        assert config.admin_password == "123456"
        assert config.base_url == "http://localhost:5000"

    def test_project_config_serialization(self):
        """Test project config serialization."""
        original = ProjectConfig(
            database_path="test.db",
            admin_username="testuser",
        )
        data = original.to_dict()
        restored = ProjectConfig.from_dict(data)
        assert restored.database_path == original.database_path


class TestProjectPersistence:
    """Tests for project persistence."""

    def test_save_and_load_project_config(self, tmp_path):
        """Test saving and loading project config."""
        config = ProjectConfig(
            database_path="test.db",
            admin_username="testadmin",
        )
        save_project_config(tmp_path, config)
        loaded = load_project_config(tmp_path)
        assert loaded.database_path == "test.db"
        assert loaded.admin_username == "testadmin"

    def test_find_project_root_with_pyproject(self, tmp_path):
        """Test finding project root with pyproject.toml."""
        project_dir = tmp_path / "myproject"
        project_dir.mkdir()
        (project_dir / "pyproject.toml").write_text("[project]\nname = 'test'")
        sub_dir = project_dir / "sub" / "deep"
        sub_dir.mkdir(parents=True)
        found = find_project_root(sub_dir)
        assert found == project_dir

    def test_find_project_root_with_run_py(self, tmp_path):
        """Test finding project root with run.py."""
        project_dir = tmp_path / "myproject2"
        project_dir.mkdir()
        (project_dir / "run.py").write_text("# app entry")
        sub_dir = project_dir / "app"
        sub_dir.mkdir()
        found = find_project_root(sub_dir)
        assert found == project_dir

    def test_find_project_root_not_found(self, tmp_path):
        """Test when project root not found."""
        # Search from tmp_path which has no markers
        found = find_project_root(tmp_path)
        # Should return None as no project markers exist
        assert found is None


# ============ Output Tests ============

class TestOutputFormatting:
    """Tests for output formatting."""

    def test_format_article_human(self):
        """Test article formatting."""
        article = {
            "id": 42,
            "title": "Test Article",
            "content": "This is the content of the article that should be truncated at some point.",
            "category_name": "Tech",
            "username": "author",
            "create_time": "2024-01-15T10:30:00Z",
            "like_count": 100,
            "favorite_count": 50,
        }
        formatted = format_article_human(article, truncate=30)
        assert "Article #42" in formatted
        assert "Test Article" in formatted
        assert "Tech" in formatted
        assert "author" in formatted
        assert "Likes: 100" in formatted

    def test_format_category_human(self):
        """Test category formatting."""
        category = {
            "id": 5,
            "name": "Technology",
            "article_count": 23,
        }
        formatted = format_category_human(category)
        assert "Category #5" in formatted
        assert "Technology" in formatted
        assert "23 articles" in formatted

    def test_format_comment_human(self):
        """Test comment formatting."""
        comment = {
            "id": 10,
            "content": "Great article!",
            "username": "commenter",
            "create_time": "2024-01-15T11:00:00Z",
        }
        formatted = format_comment_human(comment)
        assert "Comment #10" in formatted
        assert "Great article" in formatted
        assert "commenter" in formatted

    def test_format_user_human(self):
        """Test user formatting."""
        user = {
            "id": 123,
            "username": "testuser",
            "role": 0,
            "status": 0,
            "avatar_url": "/uploads/avatars/test.png",
            "create_time": "2024-01-01T00:00:00Z",
        }
        formatted = format_user_human(user)
        assert "User #123" in formatted
        assert "testuser" in formatted
        assert "Role: user" in formatted

    def test_format_datetime(self):
        """Test datetime formatting."""
        iso = "2024-01-15T10:30:00Z"
        formatted = format_datetime(iso)
        assert "2024-01-15" in formatted

        # None case
        assert format_datetime(None) == "N/A"

    def test_format_pagination_human(self):
        """Test pagination formatting."""
        data = {
            "total": 50,
            "page": 1,
            "pages": 5,
            "page_size": 10,
            "list": [
                {"id": 1, "name": "Item 1"},
                {"id": 2, "name": "Item 2"},
            ],
        }
        formatted = format_pagination_human(
            data,
            lambda x: f"Item #{x['id']}: {x['name']}",
            "Test Items",
        )
        assert "page 1/5" in formatted
        assert "50 total" in formatted

    def test_format_like_status(self):
        """Test like status formatting."""
        data = {"liked": True, "count": 42}
        formatted = format_like_status(data)
        assert "liked" in formatted
        assert "42" in formatted


class TestCLIResult:
    """Tests for CLIResult."""

    def test_success_result_to_json(self):
        """Test success result JSON output."""
        result = CLIResult(
            success=True,
            message="Operation succeeded",
            data={"id": 123, "name": "test"},
        )
        json_dict = result.to_json_dict()
        assert json_dict["success"] is True
        assert json_dict["message"] == "Operation succeeded"
        assert json_dict["data"]["id"] == 123

    def test_error_result_to_json(self):
        """Test error result JSON output."""
        result = CLIResult(
            success=False,
            message="Not found",
            error_code="NOT_FOUND",
            error_details={"target_id": 999},
        )
        json_dict = result.to_json_dict()
        assert json_dict["success"] is False
        assert json_dict["error"]["code"] == "NOT_FOUND"
        assert json_dict["error"]["message"] == "Not found"


class TestFormatMessages:
    """Tests for format_success and format_error."""

    def test_format_success_human(self):
        """Test success message in human mode."""
        msg = format_success("Article created", {"id": 42})
        assert "\u2713" in msg  # Checkmark
        assert "Article created" in msg

    def test_format_success_json(self):
        """Test success message in JSON mode."""
        msg = format_success("Article created", {"id": 42}, json_mode=True)
        data = json.loads(msg)
        assert data["success"] is True
        assert data["data"]["id"] == 42

    def test_format_error_human(self):
        """Test error message in human mode."""
        msg = format_error("Not found")
        assert "\u2717" in msg  # X mark
        assert "Not found" in msg

    def test_format_error_json(self):
        """Test error message in JSON mode."""
        msg = format_error("Not found", code="NOT_FOUND", json_mode=True)
        data = json.loads(msg)
        assert data["success"] is False
        assert data["error"]["code"] == "NOT_FOUND"


# ============ Client Tests (Mocked) ============

class TestBlogClient:
    """Tests for BlogClient with mocked HTTP."""

    def test_client_creation(self):
        """Test creating client."""
        config = ProjectConfig(base_url="http://test:5000")
        client = BlogClient(config)
        assert client.base_url == "http://test:5000"

    @mock.patch("requests.request")
    def test_client_register_success(self, mock_request):
        """Test successful registration."""
        mock_response = mock.Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"message": "Registration successful"}
        mock_request.return_value = mock_response

        config = ProjectConfig()
        client = BlogClient(config)
        success, body = client.register("testuser", "pass123", "pass123")
        assert success is True
        assert "Registration successful" in body.get("message", "")

    @mock.patch("requests.request")
    def test_client_login_success(self, mock_request):
        """Test successful login."""
        # First call: login
        mock_login = mock.Mock()
        mock_login.status_code = 200
        mock_login.json.return_value = {
            "message": "Login successful",
            "data": {
                "access_token": "access_token_123",
                "refresh_token": "refresh_token_123",
                "role": 1,
            },
        }

        # Second call: get_info
        mock_info = mock.Mock()
        mock_info.status_code = 200
        mock_info.json.return_value = {
            "message": "User info",
            "data": {"id": 123, "username": "testuser", "role": 1},
        }

        mock_request.side_effect = [mock_login, mock_info]

        config = ProjectConfig()
        client = BlogClient(config)
        success, body = client.login("testuser", "pass123")
        assert success is True

    @mock.patch("requests.request")
    def test_client_list_articles(self, mock_request):
        """Test listing articles."""
        mock_response = mock.Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "message": "Articles found",
            "data": {
                "total": 2,
                "list": [{"id": 1, "title": "Article 1"}],
            },
        }
        mock_request.return_value = mock_response

        config = ProjectConfig()
        client = BlogClient(config)
        success, body = client.list_articles(page=1, page_size=10)
        assert success is True
        assert body["data"]["total"] == 2

    @mock.patch("requests.request")
    def test_client_error_handling(self, mock_request):
        """Test error handling."""
        mock_response = mock.Mock()
        mock_response.status_code = 404
        mock_response.json.return_value = {"message": "Not found"}
        mock_request.return_value = mock_response

        config = ProjectConfig()
        client = BlogClient(config)
        success, body = client.get_article(999)
        assert success is False
        assert "error" in body

    def test_client_session_state(self):
        """Test getting session state."""
        config = ProjectConfig()
        client = BlogClient(config)
        state = client.get_session_state()
        # Should be empty initially
        assert state.current_user_id is None

    def test_client_is_authenticated(self):
        """Test authentication check."""
        config = ProjectConfig()
        client = BlogClient(config)
        assert client.is_authenticated() is False


# Run tests
if __name__ == "__main__":
    pytest.main([__file__, "-v"])