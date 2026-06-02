from __future__ import annotations

import os
from pathlib import Path


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "blog-system-dev-secret")
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL",
        f"sqlite:///{(Path.cwd() / 'instance' / 'blog.db').as_posix()}",
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    ACCESS_TOKEN_MINUTES = int(os.getenv("ACCESS_TOKEN_MINUTES", "30"))
    REFRESH_TOKEN_DAYS = int(os.getenv("REFRESH_TOKEN_DAYS", "7"))
    LOGIN_FAIL_THRESHOLD = int(os.getenv("LOGIN_FAIL_THRESHOLD", "5"))
    LOGIN_LOCK_MINUTES = int(os.getenv("LOGIN_LOCK_MINUTES", "10"))

    ACCESS_COOKIE_NAME = "blog_access_token"
    REFRESH_COOKIE_NAME = "blog_refresh_token"
    COOKIE_SECURE = False
    COOKIE_SAMESITE = "Lax"
    AUTO_CREATE_DB = os.getenv("AUTO_CREATE_DB", "1") == "1"
    ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "admin")
    ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "123456")
    DEFAULT_CATEGORY = os.getenv("DEFAULT_CATEGORY", "技术")
