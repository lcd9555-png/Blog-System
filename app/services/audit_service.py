from __future__ import annotations

import json

from flask import current_app, g, request

from app.extensions import db
from app.models import AuditLog


def log_audit(
    event_type: str,
    *,
    result: str,
    actor_id: int | None = None,
    target_type: str | None = None,
    target_id: int | None = None,
    details: dict | None = None,
) -> None:
    payload = json.dumps(details or {}, ensure_ascii=False)
    entry = AuditLog(
        event_type=event_type,
        actor_id=actor_id,
        target_type=target_type,
        target_id=target_id,
        result=result,
        ip=request.headers.get("X-Forwarded-For", request.remote_addr),
        trace_id=getattr(g, "trace_id", None),
        details=payload,
    )
    db.session.add(entry)
    db.session.commit()
    current_app.logger.info(
        json.dumps(
            {
                "event_type": event_type,
                "actor_id": actor_id,
                "target_type": target_type,
                "target_id": target_id,
                "result": result,
                "trace_id": getattr(g, "trace_id", None),
            },
            ensure_ascii=False,
        )
    )
