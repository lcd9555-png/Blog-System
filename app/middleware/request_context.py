from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime
from functools import wraps
from time import perf_counter

from flask import Flask, current_app, g, redirect, request, url_for

from app.extensions import db
from app.models import User
from app.services.audit_service import log_audit
from app.utils.responses import failure
from app.utils.security import decode_token


def _read_token_from_request(cookie_name: str) -> str | None:
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        return auth_header.removeprefix("Bearer ").strip()
    return request.cookies.get(cookie_name)


def register_request_hooks(app: Flask) -> None:
    @app.before_request
    def before_request() -> None:
        g.trace_id = str(uuid.uuid4())
        g.request_started_at = perf_counter()
        g.current_user = None
        token = _read_token_from_request(app.config["ACCESS_COOKIE_NAME"])
        if token:
            try:
                payload = decode_token(token, expected_type="access")
                g.current_user = db.session.get(User, payload["sub"])
            except Exception:
                g.current_user = None

    @app.after_request
    def after_request(response):
        started_at = getattr(g, "request_started_at", None)
        duration_ms = round((perf_counter() - started_at) * 1000, 2) if started_at else None
        current_app.logger.info(
            json.dumps(
                {
                    "metric_name": "request_duration_ms",
                    "trace_id": getattr(g, "trace_id", None),
                    "path": request.path,
                    "method": request.method,
                    "status": response.status_code,
                    "duration_ms": duration_ms,
                    "timestamp": datetime.now(UTC).isoformat(),
                },
                ensure_ascii=False,
            )
        )
        response.headers["X-Trace-Id"] = getattr(g, "trace_id", "")
        return response


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not getattr(g, "current_user", None):
            return failure("未登录", 401)
        return view(*args, **kwargs)

    return wrapped


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        user = getattr(g, "current_user", None)
        if not user:
            return failure("未登录", 401)
        if not user.is_admin:
            log_audit("admin_forbidden", result="fail", actor_id=user.id, details={"path": request.path})
            return failure("权限不足，请联系管理员", 403)
        return view(*args, **kwargs)

    return wrapped


def page_login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not getattr(g, "current_user", None):
            return redirect(url_for("pages.login_page"))
        return view(*args, **kwargs)

    return wrapped


def page_admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        user = getattr(g, "current_user", None)
        if not user:
            return redirect(url_for("pages.login_page"))
        if not user.is_admin:
            return redirect(url_for("pages.index_page"))
        return view(*args, **kwargs)

    return wrapped
