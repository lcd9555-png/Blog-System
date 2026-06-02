"""Session management for CLI state persistence."""

from __future__ import annotations

import json
from datetime import datetime, UTC
from pathlib import Path
from dataclasses import dataclass, asdict
from typing import Optional


SESSION_DIR = Path.home() / ".cli-anything-blog"
SESSION_FILE = SESSION_DIR / "session.json"


@dataclass
class SessionState:
    """Represents the current CLI session state."""
    current_user_id: Optional[int] = None
    username: Optional[str] = None
    role: Optional[int] = None  # 0=user, 1=admin
    access_token: Optional[str] = None
    refresh_token: Optional[str] = None
    token_expires_at: Optional[str] = None  # ISO format
    project_path: Optional[str] = None

    @property
    def is_authenticated(self) -> bool:
        """Check if user is authenticated."""
        return self.access_token is not None and self.current_user_id is not None

    @property
    def is_admin(self) -> bool:
        """Check if current user is admin."""
        return self.role == 1

    @property
    def is_token_expired(self) -> bool:
        """Check if access token is expired."""
        if not self.token_expires_at:
            return True
        try:
            expires = datetime.fromisoformat(self.token_expires_at.replace("Z", "+00:00"))
            return expires < datetime.now(UTC)
        except (ValueError, TypeError):
            return True

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "SessionState":
        """Create from dictionary."""
        return cls(
            current_user_id=data.get("current_user_id"),
            username=data.get("username"),
            role=data.get("role"),
            access_token=data.get("access_token"),
            refresh_token=data.get("refresh_token"),
            token_expires_at=data.get("token_expires_at"),
            project_path=data.get("project_path"),
        )


def _ensure_session_dir() -> None:
    """Ensure session directory exists."""
    SESSION_DIR.mkdir(parents=True, exist_ok=True)


def load_session() -> SessionState:
    """Load session from disk."""
    if not SESSION_FILE.exists():
        return SessionState()
    try:
        with open(SESSION_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return SessionState.from_dict(data)
    except (json.JSONDecodeError, IOError):
        return SessionState()


def save_session(state: SessionState) -> None:
    """Save session to disk."""
    _ensure_session_dir()
    with open(SESSION_FILE, "w", encoding="utf-8") as f:
        json.dump(state.to_dict(), f, indent=2)


def clear_session() -> None:
    """Clear session from disk."""
    if SESSION_FILE.exists():
        SESSION_FILE.unlink()
    save_session(SessionState())


def get_current_session() -> SessionState:
    """Get current session, loading from disk if needed."""
    return load_session()


def set_current_session(state: SessionState) -> None:
    """Set and persist current session."""
    save_session(state)