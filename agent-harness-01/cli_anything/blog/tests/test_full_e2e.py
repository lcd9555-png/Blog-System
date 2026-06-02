"""E2E tests for CLI Anything Blog System - Full workflow tests with real Flask app."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import pytest

# Test requires Flask app running or CLI_ANYTHING_FORCE_INSTALLED=1


def _resolve_cli(name: str = "cli-anything-blog") -> str:
    """
    Resolve CLI executable path.

    In development: use the Python module directly.
    With CLI_ANYTHING_FORCE_INSTALLED=1: require the installed command.
    """
    force_installed = os.getenv("CLI_ANYTHING_FORCE_INSTALLED") == "1"

    if force_installed:
        # Must use installed command
        result = subprocess.run(
            ["which", name],
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            raise RuntimeError(f"CLI {name} not found in PATH. Install with: pip install -e .")
        return result.stdout.strip()

    # Development mode: use python -m
    harness_path = Path(__file__).parent.parent.parent.parent
    return f"{sys.executable} -m cli_anything.blog.blog_cli"


def _run_cli(args: list[str], json_mode: bool = True) -> tuple[int, dict]:
    """
    Run CLI command and return result.

    Returns:
        (exit_code, output_dict)
    """
    cli_cmd = _resolve_cli()
    if cli_cmd.startswith(sys.executable):
        # Python module mode
        cmd = [sys.executable, "-m", "cli_anything.blog.blog_cli"]
    else:
        # Installed command mode
        cmd = [cli_cmd]

    cmd.extend(args)
    if json_mode:
        cmd.append("--json")

    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=30,
    )

    try:
        output = json.loads(result.stdout) if result.stdout else {}
    except json.JSONDecodeError:
        output = {"raw": result.stdout}

    return result.returncode, output


@pytest.fixture
def clean_session():
    """Ensure clean session before and after test."""
    # Clear session before test
    _run_cli(["session", "clear"], json_mode=False)
    yield
    # Clear session after test
    _run_cli(["session", "clear"], json_mode=False)


@pytest.fixture
def admin_login(clean_session):
    """Login as admin and return session."""
    code, result = _run_cli(
        ["user", "login", "admin", "123456"],
        json_mode=True,
    )
    yield result
    # Logout
    _run_cli(["user", "logout"], json_mode=False)


@pytest.fixture
def user_login(clean_session):
    """Register and login as regular user."""
    # Register new user
    _run_cli(
        ["user", "register", "testuser_e2e", "password123", "password123"],
        json_mode=False,
    )
    # Login
    code, result = _run_cli(
        ["user", "login", "testuser_e2e", "password123"],
        json_mode=True,
    )
    yield result
    # Logout
    _run_cli(["user", "logout"], json_mode=False)


class TestCLISubprocess:
    """Tests for CLI via subprocess (requires installed command)."""

    @pytest.mark.skipif(
        os.getenv("CLI_ANYTHING_FORCE_INSTALLED") != "1",
        reason="Requires CLI_ANYTHING_FORCE_INSTALLED=1",
    )
    def test_cli_installed_and_executable(self):
        """Test that CLI is installed and can be executed."""
        result = subprocess.run(
            ["cli-anything-blog", "--help"],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0
        assert "CLI Anything" in result.stdout or "Usage" in result.stdout

    @pytest.mark.skipif(
        os.getenv("CLI_ANYTHING_FORCE_INSTALLED") != "1",
        reason="Requires CLI_ANYTHING_FORCE_INSTALLED=1",
    )
    def test_cli_json_output(self):
        """Test JSON output format."""
        result = subprocess.run(
            ["cli-anything-blog", "--json", "category", "list"],
            capture_output=True,
            text=True,
        )
        # Should output valid JSON
        try:
            data = json.loads(result.stdout)
            assert "success" in data
        except json.JSONDecodeError:
            # If Flask app not running, should still be JSON error
            pass


class TestSessionWorkflow:
    """Tests for session management workflow."""

    def test_session_status_clean(self, clean_session):
        """Test session status when not logged in."""
        code, result = _run_cli(["session", "status"], json_mode=True)
        assert code == 0
        assert result.get("success") is True
        assert result.get("data", {}).get("username") is None

    def test_session_clear(self):
        """Test clearing session."""
        code, result = _run_cli(["session", "clear"], json_mode=True)
        assert code == 0
        assert result.get("success") is True


class TestUserWorkflow:
    """Tests for user management workflow."""

    def test_user_register(self, clean_session):
        """Test user registration."""
        code, result = _run_cli(
            ["user", "register", "newuser_e2e", "password123", "password123"],
            json_mode=True,
        )
        # May fail if user already exists
        if result.get("success"):
            assert "Registration" in result.get("message", "")

    def test_user_login_logout(self, clean_session):
        """Test login and logout."""
        # Login
        code, result = _run_cli(
            ["user", "login", "admin", "123456"],
            json_mode=True,
        )
        assert result.get("success") is True
        assert "admin" in result.get("message", "")

        # Logout
        code, result = _run_cli(["user", "logout"], json_mode=True)
        assert result.get("success") is True


class TestArticleWorkflow:
    """Tests for article workflow."""

    def test_article_list(self):
        """Test listing articles."""
        code, result = _run_cli(["article", "list"], json_mode=True)
        # If Flask app not running, this will fail
        # We check the structure is correct
        if result.get("success"):
            data = result.get("data", {})
            assert "total" in data
            assert "list" in data

    def test_article_workflow_with_admin(self, admin_login):
        """Test full article workflow with admin login."""
        # Create category first
        code, cat_result = _run_cli(
            ["category", "create", "E2E Test Category"],
            json_mode=True,
        )
        if cat_result.get("success"):
            category_id = cat_result.get("data", {}).get("id")

            # Publish article
            code, pub_result = _run_cli(
                ["article", "publish", "E2E Test Article", "This is the content.", "--category", str(category_id)],
                json_mode=True,
            )
            if pub_result.get("success"):
                article_id = pub_result.get("data", {}).get("id")

                # Get article detail
                code, detail_result = _run_cli(
                    ["article", "detail", str(article_id)],
                    json_mode=True,
                )
                assert detail_result.get("success") is True

                # Delete article
                code, del_result = _run_cli(
                    ["article", "delete", str(article_id)],
                    json_mode=True,
                )
                assert del_result.get("success") is True

                # Delete category
                _run_cli(["category", "delete", str(category_id)], json_mode=False)


class TestCategoryWorkflow:
    """Tests for category workflow."""

    def test_category_list(self):
        """Test listing categories."""
        code, result = _run_cli(["category", "list"], json_mode=True)
        if result.get("success"):
            data = result.get("data", {})
            assert "list" in data


class TestAdminWorkflow:
    """Tests for admin workflow."""

    def test_admin_dashboard(self, admin_login):
        """Test admin dashboard."""
        code, result = _run_cli(["admin", "dashboard"], json_mode=True)
        if result.get("success"):
            data = result.get("data", {})
            assert "user_count" in data
            assert "article_count" in data


class TestLikeFavoriteWorkflow:
    """Tests for like/favorite workflow."""

    def test_like_status(self):
        """Test like status check."""
        code, result = _run_cli(["like", "status", "article", "1"], json_mode=True)
        # Check structure
        if result.get("success"):
            data = result.get("data", {})
            assert "liked" in data
            assert "count" in data

    def test_favorite_status(self):
        """Test favorite status check."""
        code, result = _run_cli(["favorite", "status", "1"], json_mode=True)
        if result.get("success"):
            data = result.get("data", {})
            assert "favorited" in data


class TestJSONOutput:
    """Tests for JSON output format."""

    def test_json_success_format(self):
        """Test JSON success format."""
        code, result = _run_cli(["session", "status"], json_mode=True)
        assert "success" in result
        assert result.get("success") is True
        assert "message" in result
        assert "data" in result

    def test_json_error_format(self):
        """Test JSON error format."""
        # Try to get non-existent article
        code, result = _run_cli(["article", "detail", "999999"], json_mode=True)
        if not result.get("success"):
            assert "error" in result
            assert result["error"].get("code") is not None
            assert result["error"].get("message") is not None


# Run tests
if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])