"""评论审核服务层"""
from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import func

from app.extensions import db
from app.models import Comment, SensitiveWord
from app.services.audit_service import log_audit
from app.utils.pagination import paginate


def check_sensitive_words(content: str) -> tuple[bool, list[str]]:
    """
    检查内容是否包含敏感词

    Args:
        content: 要检查的内容

    Returns:
        (是否包含敏感词, 匹配的敏感词列表)
    """
    words = SensitiveWord.query.all()
    matched = []
    content_lower = content.lower()

    for word_record in words:
        if word_record.word.lower() in content_lower:
            matched.append(word_record.word)

    return len(matched) > 0, matched


def add_sensitive_word(word: str, category: str, admin_id: int) -> SensitiveWord:
    """
    添加敏感词

    Args:
        word: 敏感词
        category: 分类
        admin_id: 管理员ID

    Returns:
        SensitiveWord 对象
    """
    existing = SensitiveWord.query.filter_by(word=word).first()
    if existing:
        raise ValueError("该敏感词已存在")

    word_record = SensitiveWord(word=word, category=category, created_by=admin_id)
    db.session.add(word_record)
    db.session.commit()

    log_audit(
        "sensitive_word.created",
        result="success",
        actor_id=admin_id,
        target_type="sensitive_word",
        target_id=word_record.id,
    )

    return word_record


def delete_sensitive_word(word_id: int, admin_id: int) -> None:
    """
    删除敏感词

    Args:
        word_id: 敏感词ID
        admin_id: 管理员ID
    """
    word_record = db.session.get(SensitiveWord, word_id)
    if not word_record:
        raise LookupError("敏感词不存在")

    db.session.delete(word_record)
    db.session.commit()

    log_audit(
        "sensitive_word.deleted",
        result="success",
        actor_id=admin_id,
        target_type="sensitive_word",
        target_id=word_id,
    )


def list_sensitive_words(page: int = 1, page_size: int = 50) -> dict:
    """
    获取敏感词列表

    Args:
        page: 页码
        page_size: 每页数量

    Returns:
        {"total": int, "list": list[dict]}
    """
    query = SensitiveWord.query.order_by(SensitiveWord.created_at.desc())
    data = paginate(query, page, page_size)

    return {
        "total": data["total"],
        "list": [
            {
                "id": item.id,
                "word": item.word,
                "category": item.category,
                "created_at": item.created_at.isoformat(),
            }
            for item in data["items"]
        ],
    }


def review_comment(comment_id: int, approved: bool, admin_id: int) -> Comment:
    """
    审核评论

    Args:
        comment_id: 评论ID
        approved: 是否通过
        admin_id: 管理员ID

    Returns:
        Comment 对象
    """
    comment = db.session.get(Comment, comment_id)
    if not comment:
        raise LookupError("评论不存在")

    if comment.status != 0:
        raise ValueError("该评论已被审核")

    comment.status = 1 if approved else 2
    comment.reviewed_at = datetime.now(UTC)
    comment.reviewed_by = admin_id
    db.session.commit()

    event_type = "comment.approved" if approved else "comment.rejected"
    log_audit(
        event_type,
        result="success",
        actor_id=admin_id,
        target_type="comment",
        target_id=comment_id,
    )

    return comment


def list_pending_comments(page: int, page_size: int) -> dict:
    """
    获取待审核评论列表

    Args:
        page: 页码
        page_size: 每页数量

    Returns:
        {"total": int, "pages": int, "page": int, "list": list[dict]}
    """
    from app.models import Article, User

    query = (
        Comment.query
        .join(Article)
        .filter(Comment.status == 0)
        .order_by(Comment.create_time.desc())
    )
    data = paginate(query, page, page_size)

    return {
        "total": data["total"],
        "pages": data["pages"],
        "page": data["page"],
        "page_size": data["page_size"],
        "list": [
            {
                "id": item.id,
                "content": item.content,
                "username": item.anonymous_name or (item.author.username if item.author else "匿名用户"),
                "user_id": item.user_id,
                "article_id": item.article_id,
                "article_title": item.article.title,
                "create_time": item.create_time.isoformat(),
            }
            for item in data["items"]
        ],
    }