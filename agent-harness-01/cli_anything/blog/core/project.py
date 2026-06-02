"""Project configuration and context management."""

from __future__ import annotations

import json
from pathlib import Path
from dataclasses import dataclass, asdict
from typing import Optional


PROJECT_CONFIG_FILE = ".cli-anything-blog.json"


@dataclass
class ProjectConfig:
    """Project-specific configuration."""
    database_path: str = "instance/blog.db"
    admin_username: str = "admin"
    admin_password: str = "123456"
    base_url: str = "http://localhost:5000"

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "ProjectConfig":
        """Create from dictionary."""
        return cls(
            database_path=data.get("database_path", "instance/blog.db"),
            admin_username=data.get("admin_username", "admin"),
            admin_password=data.get("admin_password", "123456"),
            base_url=data.get("base_url", "http://localhost:5000"),
        )


def find_project_root(start_path: Path) -> Optional[Path]:
    """Find project root by looking for pyproject.toml or run.py."""
    path = start_path.resolve()
    while path != path.parent:
        if (path / "pyproject.toml").exists() or (path / "run.py").exists():
            return path
        path = path.parent
    return None


def load_project_config(project_path: Path) -> ProjectConfig:
    """Load project configuration."""
    config_file = project_path / PROJECT_CONFIG_FILE
    if not config_file.exists():
        return ProjectConfig()
    try:
        with open(config_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        return ProjectConfig.from_dict(data)
    except (json.JSONDecodeError, IOError):
        return ProjectConfig()


def save_project_config(project_path: Path, config: ProjectConfig) -> None:
    """Save project configuration."""
    config_file = project_path / PROJECT_CONFIG_FILE
    with open(config_file, "w", encoding="utf-8") as f:
        json.dump(config.to_dict(), f, indent=2)


def init_project(project_path: Path) -> ProjectConfig:
    """Initialize project configuration."""
    config = load_project_config(project_path)
    save_project_config(project_path, config)
    return config