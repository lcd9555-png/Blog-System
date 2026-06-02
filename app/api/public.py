from __future__ import annotations

from flask import Blueprint, request

from app.middleware.request_context import login_required
from app.services.blog_service import (
    delete_article,
    delete_comment,
    edit_article,
    get_article_detail,
    get_batch_favorite_info,
    get_batch_like_info,
    get_user_favorites,
    is_favorited_by,
    is_liked_by,
    list_articles,
    list_categories,
    list_comments,
    publish_article,
    publish_comment,
    toggle_favorite,
    toggle_like,
)
from app.utils.responses import failure, success
from app.utils.validators import ValidationError


public_api = Blueprint("public_api", __name__)


@public_api.get("/api/v1/article/list")
def article_list():
    try:
        page = int(request.args.get("page", 1))
        page_size = int(request.args.get("page_size", 10))
        category_id = request.args.get("category_id")
        keyword = request.args.get("keyword")
        data = list_articles(page, page_size, int(category_id) if category_id else None, keyword)
        return success("查询成功", data)
    except ValueError:
        return failure("参数错误", 400)


@public_api.get("/api/v1/article/detail")
def article_detail():
    article_id = request.args.get("article_id")
    if not article_id:
        return failure("参数错误", 400)
    try:
        return success("查询成功", get_article_detail(int(article_id)))
    except LookupError as exc:
        return failure(str(exc), 404)


@public_api.post("/api/v1/article/publish")
@login_required
def article_publish():
    from flask import g

    payload = request.get_json(silent=True) or {}
    try:
        article = publish_article(
            g.current_user,
            payload.get("title", ""),
            payload.get("content", ""),
            int(payload.get("category_id", 0)),
        )
        return success("文章发布成功", {"article_id": article.id})
    except (ValidationError, ValueError) as exc:
        return failure(str(exc), 400)


@public_api.post("/api/v1/article/edit")
@login_required
def article_edit():
    from flask import g

    payload = request.get_json(silent=True) or {}
    try:
        article = edit_article(
            g.current_user,
            int(payload.get("article_id", 0)),
            payload.get("title", ""),
            payload.get("content", ""),
            int(payload.get("category_id", 0)),
        )
        return success("文章修改成功", {"article_id": article.id})
    except ValidationError as exc:
        return failure(str(exc), 400)
    except LookupError as exc:
        return failure(str(exc), 404)
    except PermissionError as exc:
        return failure(str(exc), 403)


@public_api.post("/api/v1/article/delete")
@login_required
def article_delete():
    from flask import g

    payload = request.get_json(silent=True) or {}
    try:
        delete_article(g.current_user, int(payload.get("article_id", 0)))
        return success("文章删除成功")
    except LookupError as exc:
        return failure(str(exc), 404)
    except PermissionError as exc:
        return failure(str(exc), 403)


@public_api.get("/api/v1/category/list")
def category_list():
    return success("查询成功", list_categories())


@public_api.get("/api/v1/comment/list")
def comment_list():
    article_id = request.args.get("article_id")
    if not article_id:
        return failure("参数错误", 400)
    try:
        data = list_comments(
            int(article_id),
            int(request.args.get("page", 1)),
            int(request.args.get("page_size", 10)),
        )
        return success("查询成功", data)
    except ValueError:
        return failure("参数错误", 400)


@public_api.post("/api/v1/comment/publish")
def comment_publish():
    """发表评论 - 支持登录用户和匿名用户"""
    from flask import g

    payload = request.get_json(silent=True) or {}
    article_id = int(payload.get("article_id", 0))
    content = payload.get("content", "")
    anonymous_name = payload.get("anonymous_name")  # 匿名用户名

    # 获取当前登录用户（可能为空）
    current_user = getattr(g, "current_user", None) if hasattr(g, "current_user") else None

    try:
        comment, has_sensitive = publish_comment(
            current_user,
            article_id,
            content,
            anonymous_name,
        )
        if has_sensitive:
            return success("评论已提交，包含敏感词需等待管理员审核后显示", {"comment_id": comment.id, "pending": True})
        return success("评论发表成功", {"comment_id": comment.id, "pending": False})
    except ValidationError as exc:
        return failure(str(exc), 400)
    except LookupError as exc:
        return failure(str(exc), 404)


@public_api.post("/api/v1/comment/delete")
@login_required
def comment_delete():
    from flask import g

    payload = request.get_json(silent=True) or {}
    try:
        delete_comment(g.current_user, int(payload.get("comment_id", 0)))
        return success("评论删除成功")
    except LookupError as exc:
        return failure(str(exc), 404)
    except PermissionError as exc:
        return failure(str(exc), 403)


# ============ 点赞功能 ============

@public_api.post("/api/v1/like")
@login_required
def like_toggle():
    """点赞/取消点赞"""
    from flask import g

    payload = request.get_json(silent=True) or {}
    target_type = payload.get("target_type")
    target_id = payload.get("target_id")

    if not target_type or not target_id:
        return failure("参数错误", 400)

    try:
        result = toggle_like(g.current_user, target_type, int(target_id))
        return success("操作成功", result)
    except ValueError as exc:
        return failure(str(exc), 400)
    except LookupError as exc:
        return failure(str(exc), 404)


@public_api.get("/api/v1/like/status")
def like_status():
    """获取点赞状态和数量（无需登录）"""
    target_type = request.args.get("target_type")
    target_id = request.args.get("target_id")

    if not target_type or not target_id:
        return failure("参数错误", 400)

    if target_type not in ("article", "comment"):
        return failure("无效的目标类型", 400)

    from flask import g
    user_id = g.current_user.id if hasattr(g, "current_user") and g.current_user else None

    try:
        result = get_batch_like_info(user_id, target_type, [int(target_id)])
        return success("查询成功", result[int(target_id)])
    except ValueError:
        return failure("参数错误", 400)


@public_api.get("/api/v1/like/batch")
def like_batch_status():
    """批量获取点赞状态"""
    target_type = request.args.get("target_type")
    target_ids_str = request.args.get("target_ids", "")

    if not target_type or not target_ids_str:
        return failure("参数错误", 400)

    if target_type not in ("article", "comment"):
        return failure("无效的目标类型", 400)

    try:
        target_ids = [int(tid) for tid in target_ids_str.split(",") if tid.strip()]
    except ValueError:
        return failure("参数错误", 400)

    from flask import g
    user_id = g.current_user.id if hasattr(g, "current_user") and g.current_user else None

    result = get_batch_like_info(user_id, target_type, target_ids)
    # 转换 key 为字符串以便 JSON 序列化
    return success("查询成功", {str(k): v for k, v in result.items()})


# ============ 收藏功能 ============

@public_api.post("/api/v1/favorite")
@login_required
def favorite_toggle():
    """收藏/取消收藏"""
    from flask import g

    payload = request.get_json(silent=True) or {}
    target_type = payload.get("target_type")
    target_id = payload.get("target_id")

    if not target_type or not target_id:
        return failure("参数错误", 400)

    try:
        result = toggle_favorite(g.current_user, target_type, int(target_id))
        return success("操作成功", result)
    except ValueError as exc:
        return failure(str(exc), 400)
    except LookupError as exc:
        return failure(str(exc), 404)


@public_api.get("/api/v1/favorite/status")
def favorite_status():
    """获取收藏状态和数量（无需登录）"""
    target_type = request.args.get("target_type")
    target_id = request.args.get("target_id")

    if not target_type or not target_id:
        return failure("参数错误", 400)

    if target_type not in ("article",):
        return failure("无效的目标类型", 400)

    from flask import g
    user_id = g.current_user.id if hasattr(g, "current_user") and g.current_user else None

    try:
        result = get_batch_favorite_info(user_id, target_type, [int(target_id)])
        return success("查询成功", result[int(target_id)])
    except ValueError:
        return failure("参数错误", 400)


@public_api.get("/api/v1/favorite/batch")
def favorite_batch_status():
    """批量获取收藏状态"""
    target_type = request.args.get("target_type")
    target_ids_str = request.args.get("target_ids", "")

    if not target_type or not target_ids_str:
        return failure("参数错误", 400)

    if target_type not in ("article",):
        return failure("无效的目标类型", 400)

    try:
        target_ids = [int(tid) for tid in target_ids_str.split(",") if tid.strip()]
    except ValueError:
        return failure("参数错误", 400)

    from flask import g
    user_id = g.current_user.id if hasattr(g, "current_user") and g.current_user else None

    result = get_batch_favorite_info(user_id, target_type, target_ids)
    return success("查询成功", {str(k): v for k, v in result.items()})


@public_api.get("/api/v1/favorite/my")
@login_required
def my_favorites():
    """获取我的收藏列表"""
    from flask import g

    try:
        page = int(request.args.get("page", 1))
        page_size = int(request.args.get("page_size", 10))
        data = get_user_favorites(g.current_user.id, page, page_size)
        return success("查询成功", data)
    except ValueError:
        return failure("参数错误", 400)
