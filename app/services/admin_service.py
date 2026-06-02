from __future__ import annotations

from app.extensions import db
from app.models import Article, AuditLog, Category, Comment, RefreshToken, User
from app.services.audit_service import log_audit
from app.utils.pagination import paginate


def dashboard_stats() -> dict:
    return {
        "user_count": User.query.count(),
        "article_count": Article.query.count(),
        "category_count": Category.query.count(),
        "comment_count": Comment.query.count(),
    }


def list_users(page: int, page_size: int, keyword: str | None):
    query = User.query.order_by(User.create_time.desc())
    if keyword:
        query = query.filter(User.username.contains(keyword))
    data = paginate(query, page, page_size)
    return {
        "total": data["total"],
        "pages": data["pages"],
        "page": data["page"],
        "page_size": data["page_size"],
        "list": [
            {
                "id": user.id,
                "username": user.username,
                "create_time": user.create_time.isoformat(),
                "role": user.role,
                "status": user.status,
            }
            for user in data["items"]
        ],
    }


def disable_user(admin: User, user_id: int) -> None:
    target = db.session.get(User, user_id)
    if not target:
        raise LookupError("用户不存在")
    if admin.id == user_id:
        raise PermissionError("无法禁用自己的账号，请更换其他管理员操作")
    target.status = 1
    target.lock_until = None
    target.login_fail_count = 0
    RefreshToken.query.filter_by(user_id=user_id, revoked=False).update({"revoked": True})
    log_audit("user_disable", result="success", actor_id=admin.id, target_type="user", target_id=user_id)
    db.session.commit()


def list_admin_comments(page: int, page_size: int, keyword: str | None):
    query = Comment.query.join(Article).join(User).order_by(Comment.create_time.desc())
    if keyword:
        query = query.filter(Article.title.contains(keyword))
    data = paginate(query, page, page_size)
    return {
        "total": data["total"],
        "pages": data["pages"],
        "page": data["page"],
        "page_size": data["page_size"],
        "list": [
            {
                "id": comment.id,
                "content": comment.content,
                "username": comment.author.username,
                "article_title": comment.article.title,
                "create_time": comment.create_time.isoformat(),
            }
            for comment in data["items"]
        ],
    }


def list_audit_logs(page: int, page_size: int, actor_id: int | None, event_type: str | None, start_time: str | None, end_time: str | None):
    query = AuditLog.query.order_by(AuditLog.created_at.desc())
    if actor_id:
        query = query.filter(AuditLog.actor_id == actor_id)
    if event_type:
        query = query.filter(AuditLog.event_type == event_type)
    if start_time:
        query = query.filter(AuditLog.created_at >= start_time)
    if end_time:
        query = query.filter(AuditLog.created_at <= end_time)
    data = paginate(query, page, page_size)
    return {
        "total": data["total"],
        "pages": data["pages"],
        "page": data["page"],
        "page_size": data["page_size"],
        "list": [
            {
                "id": item.id,
                "event_type": item.event_type,
                "actor_id": item.actor_id,
                "result": item.result,
                "ip": item.ip,
                "created_at": item.created_at.isoformat(),
                "trace_id": item.trace_id,
            }
            for item in data["items"]
        ],
    }
