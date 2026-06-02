from __future__ import annotations

from sqlalchemy import func

from app.extensions import db
from app.models import Article, Category, Comment, FavoriteRecord, LikeRecord, User
from app.services.audit_service import log_audit
from app.utils.pagination import paginate
from app.utils.validators import (
    ValidationError,
    require_article_content,
    require_article_title,
    require_category_name,
    require_comment_content,
)


def list_categories() -> list[dict]:
    categories = (
        db.session.query(Category, func.count(Article.id).label("article_count"))
        .outerjoin(Article, Article.category_id == Category.id)
        .group_by(Category.id)
        .order_by(Category.create_time.desc())
        .all()
    )
    return [
        {
            "id": category.id,
            "name": category.name,
            "create_time": category.create_time.isoformat(),
            "article_count": article_count,
        }
        for category, article_count in categories
    ]


def create_category(name: str, actor: User) -> Category:
    name = require_category_name(name)
    if Category.query.filter_by(name=name).first():
        raise ValidationError("该分类已存在，请更换名称")
    category = Category(name=name)
    db.session.add(category)
    db.session.commit()
    log_audit("category_create", result="success", actor_id=actor.id, target_type="category", target_id=category.id)
    return category


def edit_category(category_id: int, name: str, actor: User) -> Category:
    category = db.session.get(Category, category_id)
    if not category:
        raise LookupError("分类不存在")
    name = require_category_name(name)
    existing = Category.query.filter(Category.name == name, Category.id != category_id).first()
    if existing:
        raise ValidationError("该分类已存在，请更换名称")
    category.name = name
    db.session.commit()
    log_audit("category_edit", result="success", actor_id=actor.id, target_type="category", target_id=category.id)
    return category


def delete_category(category_id: int, actor: User) -> None:
    category = db.session.get(Category, category_id)
    if not category:
        raise LookupError("分类不存在")
    if Article.query.filter_by(category_id=category_id).count():
        raise ValidationError("该分类下存在文章，无法删除，请先删除该分类下的所有文章")
    db.session.delete(category)
    db.session.commit()
    log_audit("category_delete", result="success", actor_id=actor.id, target_type="category", target_id=category_id)


def publish_article(user: User, title: str, content: str, category_id: int) -> Article:
    title = require_article_title(title)
    content = require_article_content(content)
    category = db.session.get(Category, category_id)
    if not category:
        raise ValidationError("请选择文章分类")
    article = Article(title=title, content=content, category_id=category.id, user_id=user.id)
    db.session.add(article)
    db.session.commit()
    log_audit("article_publish", result="success", actor_id=user.id, target_type="article", target_id=article.id)
    return article


def edit_article(user: User, article_id: int, title: str, content: str, category_id: int) -> Article:
    article = db.session.get(Article, article_id)
    if not article:
        raise LookupError("文章不存在")
    if article.user_id != user.id and not user.is_admin:
        raise PermissionError("权限不足，请联系管理员")
    title = require_article_title(title)
    content = require_article_content(content)
    category = db.session.get(Category, category_id)
    if not category:
        raise ValidationError("请选择文章分类")
    article.title = title
    article.content = content
    article.category_id = category.id
    article.update_time = db.func.now()
    db.session.commit()
    log_audit("article_edit", result="success", actor_id=user.id, target_type="article", target_id=article.id)
    return article


def delete_article(user: User, article_id: int) -> None:
    article = db.session.get(Article, article_id)
    if not article:
        raise LookupError("文章不存在")
    if article.user_id != user.id and not user.is_admin:
        raise PermissionError("权限不足，请联系管理员")
    db.session.delete(article)
    db.session.commit()
    log_audit("article_delete", result="success", actor_id=user.id, target_type="article", target_id=article_id)


def article_payload(article: Article) -> dict:
    return {
        "id": article.id,
        "title": article.title,
        "content": article.content,
        "create_time": article.create_time.isoformat(),
        "update_time": article.update_time.isoformat() if article.update_time else None,
        "category_id": article.category_id,
        "category_name": article.category.name,
        "user_id": article.user_id,
        "username": article.author.username,
    }


def list_articles(page: int, page_size: int, category_id: int | None = None, keyword: str | None = None):
    query = Article.query.join(Category).join(User).order_by(Article.create_time.desc())
    if category_id:
        query = query.filter(Article.category_id == category_id)
    if keyword:
        query = query.filter(Article.title.contains(keyword))
    data = paginate(query, page, page_size)
    return {
        "total": data["total"],
        "pages": data["pages"],
        "page": data["page"],
        "page_size": data["page_size"],
        "list": [article_payload(article) for article in data["items"]],
    }


def get_article_detail(article_id: int) -> dict:
    article = db.session.get(Article, article_id)
    if not article:
        raise LookupError("文章不存在")
    return article_payload(article)


def publish_comment(user: User | None, article_id: int, content: str, anonymous_name: str | None = None) -> Comment:
    from app.services.review_service import check_sensitive_words

    article = db.session.get(Article, article_id)
    if not article:
        raise LookupError("文章不存在")

    content = require_comment_content(content)

    # 检查敏感词
    has_sensitive, matched_words = check_sensitive_words(content)

    # 如果包含敏感词，设置状态为待审核；否则直接通过
    status = 0 if has_sensitive else 1

    # 处理匿名用户名
    if user is None:
        # 匿名评论：使用传入的匿名名或默认"匿名用户"
        anon_name = anonymous_name.strip() if anonymous_name and anonymous_name.strip() else None
        # 禁止自定义昵称为"匿名用户"
        if anon_name and anon_name == "匿名用户":
            anon_name = None
        if not anon_name:
            anon_name = "匿名用户"
        if len(anon_name) > 20:
            anon_name = anon_name[:20]
        comment = Comment(
            content=content,
            article_id=article.id,
            user_id=None,
            anonymous_name=anon_name,
            status=status,
        )
    else:
        # 登录用户评论
        # 显示用户名不全称：取前部分或首字母
        display_name = user.username
        if len(display_name) > 4:
            display_name = display_name[:2] + "***"
        comment = Comment(
            content=content,
            article_id=article.id,
            user_id=user.id,
            anonymous_name=display_name,  # 用anonymous_name存储显示名
            status=status,
        )
    db.session.add(comment)
    db.session.commit()

    event_type = "comment.pending" if has_sensitive else "comment_publish"
    actor_id = user.id if user else None
    log_audit(event_type, result="success", actor_id=actor_id, target_type="comment", target_id=comment.id)

    return comment, has_sensitive


def delete_comment(user: User, comment_id: int) -> None:
    comment = db.session.get(Comment, comment_id)
    if not comment:
        raise LookupError("评论不存在")
    if comment.user_id != user.id and not user.is_admin:
        raise PermissionError("权限不足，请联系管理员")
    db.session.delete(comment)
    db.session.commit()
    log_audit("comment_delete", result="success", actor_id=user.id, target_type="comment", target_id=comment_id)


def list_comments(article_id: int, page: int, page_size: int):
    query = (
        Comment.query
        .filter(Comment.article_id == article_id)
        .filter(Comment.status == 1)  # 只显示已通过的评论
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
                "avatar_url": item.author.avatar_url if item.author else None,
                "create_time": item.create_time.isoformat(),
            }
            for item in data["items"]
        ],
    }


# ============ 点赞功能 ============

def toggle_like(user: User, target_type: str, target_id: int) -> dict:
    """
    切换点赞状态

    Args:
        user: 当前登录用户
        target_type: 'article' | 'comment'
        target_id: 目标ID

    Returns:
        {"liked": True, "count": 128}

    Raises:
        ValueError: 目标不存在或类型无效
    """
    # 验证目标类型
    if target_type not in ("article", "comment"):
        raise ValueError("无效的目标类型")

    # 验证目标存在
    model = LikeRecord.get_target_model(target_type)
    target = db.session.get(model, target_id)
    if not target:
        raise LookupError(f"{target_type}不存在")

    # 检查是否已点赞
    existing = LikeRecord.query.filter_by(
        user_id=user.id,
        target_type=target_type,
        target_id=target_id,
    ).first()

    if existing:
        # 取消点赞
        db.session.delete(existing)
        target.like_count = max(0, target.like_count - 1)
        db.session.commit()
        log_audit("like.deleted", result="success", actor_id=user.id, target_type=target_type, target_id=target_id)
        return {"liked": False, "count": target.like_count}
    else:
        # 添加点赞
        like = LikeRecord(user_id=user.id, target_type=target_type, target_id=target_id)
        db.session.add(like)
        target.like_count = target.like_count + 1
        db.session.commit()
        log_audit("like.created", result="success", actor_id=user.id, target_type=target_type, target_id=target_id)
        return {"liked": True, "count": target.like_count}


def get_like_count(target_type: str, target_id: int) -> int:
    """获取点赞数量"""
    return db.session.query(func.count(LikeRecord.id)).filter_by(
        target_type=target_type,
        target_id=target_id,
    ).scalar() or 0


def is_liked_by(user_id: int, target_type: str, target_id: int) -> bool:
    """检查用户是否已点赞"""
    return LikeRecord.query.filter_by(
        user_id=user_id,
        target_type=target_type,
        target_id=target_id,
    ).first() is not None


def get_batch_like_info(user_id: int | None, target_type: str, target_ids: list[int]) -> dict:
    """
    批量获取点赞信息

    Args:
        user_id: 用户ID（未登录时为 None）
        target_type: 'article' | 'comment'
        target_ids: 目标ID列表

    Returns:
        {target_id: {"liked": bool, "count": int}}
    """
    result = {}

    # 获取所有目标的点赞数
    counts = (
        db.session.query(LikeRecord.target_id, func.count(LikeRecord.id))
        .filter(LikeRecord.target_type == target_type)
        .filter(LikeRecord.target_id.in_(target_ids))
        .group_by(LikeRecord.target_id)
        .all()
    )
    count_map = {tid: count for tid, count in counts}

    # 获取用户点赞状态
    liked_set = set()
    if user_id:
        likes = (
            LikeRecord.query.filter_by(user_id=user_id, target_type=target_type)
            .filter(LikeRecord.target_id.in_(target_ids))
            .all()
        )
        liked_set = {like.target_id for like in likes}

    for tid in target_ids:
        result[tid] = {
            "liked": tid in liked_set,
            "count": count_map.get(tid, 0),
        }

    return result


def format_like_count(count: int) -> str:
    """
    格式化点赞数

    - 0-999: 原始数字
    - 1000+: k 格式
    """
    if count < 1000:
        return str(count)
    else:
        value = count / 1000
        if value == int(value):
            return f"{int(value)}k"
        else:
            # Format with one decimal, strip trailing zeros and decimal point
            formatted = f"{value:.1f}".rstrip("0").rstrip(".")
            return f"{formatted}k"


# ============ 收藏功能 ============

def toggle_favorite(user: User, target_type: str, target_id: int) -> dict:
    """
    切换收藏状态

    Args:
        user: 当前登录用户
        target_type: 'article'
        target_id: 目标ID

    Returns:
        {"favorited": True, "count": 128}

    Raises:
        ValueError: 目标不存在或类型无效
    """
    # 验证目标类型
    if target_type not in ("article",):
        raise ValueError("无效的目标类型")

    # 验证目标存在
    model = FavoriteRecord.get_target_model(target_type)
    target = db.session.get(model, target_id)
    if not target:
        raise LookupError(f"{target_type}不存在")

    # 检查是否已收藏
    existing = FavoriteRecord.query.filter_by(
        user_id=user.id,
        target_type=target_type,
        target_id=target_id,
    ).first()

    if existing:
        # 取消收藏
        db.session.delete(existing)
        target.favorite_count = max(0, target.favorite_count - 1)
        db.session.commit()
        log_audit("favorite.deleted", result="success", actor_id=user.id, target_type=target_type, target_id=target_id)
        return {"favorited": False, "count": target.favorite_count}
    else:
        # 添加收藏
        favorite = FavoriteRecord(user_id=user.id, target_type=target_type, target_id=target_id)
        db.session.add(favorite)
        target.favorite_count = target.favorite_count + 1
        db.session.commit()
        log_audit("favorite.created", result="success", actor_id=user.id, target_type=target_type, target_id=target_id)
        return {"favorited": True, "count": target.favorite_count}


def get_favorite_count(target_type: str, target_id: int) -> int:
    """获取收藏数量"""
    return db.session.query(func.count(FavoriteRecord.id)).filter_by(
        target_type=target_type,
        target_id=target_id,
    ).scalar() or 0


def is_favorited_by(user_id: int, target_type: str, target_id: int) -> bool:
    """检查用户是否已收藏"""
    return FavoriteRecord.query.filter_by(
        user_id=user_id,
        target_type=target_type,
        target_id=target_id,
    ).first() is not None


def get_batch_favorite_info(user_id: int | None, target_type: str, target_ids: list[int]) -> dict:
    """
    批量获取收藏信息

    Args:
        user_id: 用户ID（未登录时为 None）
        target_type: 'article'
        target_ids: 目标ID列表

    Returns:
        {target_id: {"favorited": bool, "count": int}}
    """
    result = {}

    # 获取所有目标的收藏数
    counts = (
        db.session.query(FavoriteRecord.target_id, func.count(FavoriteRecord.id))
        .filter(FavoriteRecord.target_type == target_type)
        .filter(FavoriteRecord.target_id.in_(target_ids))
        .group_by(FavoriteRecord.target_id)
        .all()
    )
    count_map = {tid: count for tid, count in counts}

    # 获取用户收藏状态
    favorited_set = set()
    if user_id:
        favorites = (
            FavoriteRecord.query.filter_by(user_id=user_id, target_type=target_type)
            .filter(FavoriteRecord.target_id.in_(target_ids))
            .all()
        )
        favorited_set = {fav.target_id for fav in favorites}

    for tid in target_ids:
        result[tid] = {
            "favorited": tid in favorited_set,
            "count": count_map.get(tid, 0),
        }

    return result


def get_user_favorites(user_id: int, page: int, page_size: int) -> dict:
    """
    获取用户收藏的文章列表

    Args:
        user_id: 用户ID
        page: 页码
        page_size: 每页数量

    Returns:
        {"total": int, "pages": int, "page": int, "page_size": int, "list": list[dict]}
    """
    query = (
        Article.query.join(FavoriteRecord, FavoriteRecord.target_id == Article.id)
        .filter(FavoriteRecord.user_id == user_id)
        .filter(FavoriteRecord.target_type == "article")
        .order_by(FavoriteRecord.created_at.desc())
    )
    data = paginate(query, page, page_size)
    return {
        "total": data["total"],
        "pages": data["pages"],
        "page": data["page"],
        "page_size": data["page_size"],
        "list": [article_payload(article) for article in data["items"]],
    }


def get_user_articles(user_id: int, page: int, page_size: int) -> dict:
    """
    获取用户发布的文章列表

    Args:
        user_id: 用户ID
        page: 页码
        page_size: 每页数量

    Returns:
        {"total": int, "pages": int, "page": int, "page_size": int, "list": list[dict]}
    """
    query = (
        Article.query.join(Category)
        .filter(Article.user_id == user_id)
        .order_by(Article.create_time.desc())
    )
    data = paginate(query, page, page_size)
    return {
        "total": data["total"],
        "pages": data["pages"],
        "page": data["page"],
        "page_size": data["page_size"],
        "list": [article_payload(article) for article in data["items"]],
    }


def get_user_comments(user_id: int, page: int, page_size: int) -> dict:
    """
    获取用户发表的评论列表

    Args:
        user_id: 用户ID
        page: 页码
        page_size: 每页数量

    Returns:
        {"total": int, "pages": int, "page": int, "page_size": int, "list": list[dict]}
    """
    query = (
        Comment.query.join(Article)
        .filter(Comment.user_id == user_id)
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
                "article_id": item.article_id,
                "article_title": item.article.title,
                "create_time": item.create_time.isoformat(),
            }
            for item in data["items"]
        ],
    }


def format_favorite_count(count: int) -> str:
    """
    格式化收藏数

    - 0-999: 原始数字
    - 1000+: k 格式
    """
    if count < 1000:
        return str(count)
    else:
        value = count / 1000
        if value == int(value):
            return f"{int(value)}k"
        else:
            formatted = f"{value:.1f}".rstrip("0").rstrip(".")
            return f"{formatted}k"
