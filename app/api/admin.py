from __future__ import annotations

from flask import Blueprint, g, request

from app.middleware.request_context import admin_required
from app.services.admin_service import dashboard_stats, disable_user, list_audit_logs, list_admin_comments, list_users
from app.services.blog_service import create_category, delete_category, edit_category, list_articles, list_categories
from app.services.review_service import (
    add_sensitive_word,
    delete_sensitive_word,
    list_pending_comments,
    list_sensitive_words,
    review_comment,
)
from app.utils.responses import failure, success
from app.utils.validators import ValidationError


admin_api = Blueprint("admin_api", __name__)


@admin_api.get("/api/v1/admin/dashboard")
@admin_required
def admin_dashboard():
    return success("查询成功", dashboard_stats())


@admin_api.get("/api/v1/admin/user/list")
@admin_required
def admin_user_list():
    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", 10))
    keyword = request.args.get("keyword")
    return success("查询成功", list_users(page, page_size, keyword))


@admin_api.post("/api/v1/admin/user/disable")
@admin_required
def admin_user_disable():
    payload = request.get_json(silent=True) or {}
    try:
        disable_user(g.current_user, int(payload.get("user_id", 0)))
        return success("用户禁用成功")
    except LookupError as exc:
        return failure(str(exc), 404)
    except PermissionError as exc:
        return failure(str(exc), 403)


@admin_api.get("/api/v1/admin/article/list")
@admin_required
def admin_article_list():
    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", 10))
    keyword = request.args.get("keyword")
    return success("查询成功", list_articles(page, page_size, None, keyword))


@admin_api.post("/api/v1/admin/category/create")
@admin_required
@admin_api.post("/api/v1/category/create", endpoint="legacy_category_create")
@admin_required
def admin_category_create():
    payload = request.get_json(silent=True) or {}
    try:
        category = create_category(payload.get("name", ""), g.current_user)
        return success("分类创建成功", {"category_id": category.id})
    except ValidationError as exc:
        return failure(str(exc), 400)


@admin_api.post("/api/v1/admin/category/edit")
@admin_required
@admin_api.post("/api/v1/category/edit", endpoint="legacy_category_edit")
@admin_required
def admin_category_edit():
    payload = request.get_json(silent=True) or {}
    try:
        category = edit_category(int(payload.get("category_id", 0)), payload.get("name", ""), g.current_user)
        return success("分类修改成功", {"category_id": category.id})
    except ValidationError as exc:
        return failure(str(exc), 400)
    except LookupError as exc:
        return failure(str(exc), 404)


@admin_api.post("/api/v1/admin/category/delete")
@admin_required
@admin_api.post("/api/v1/category/delete", endpoint="legacy_category_delete")
@admin_required
def admin_category_delete():
    payload = request.get_json(silent=True) or {}
    try:
        delete_category(int(payload.get("category_id", 0)), g.current_user)
        return success("分类删除成功")
    except ValidationError as exc:
        return failure(str(exc), 400)
    except LookupError as exc:
        return failure(str(exc), 404)


@admin_api.get("/api/v1/admin/category/list")
@admin_required
def admin_category_list():
    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", 10))
    categories = list_categories()
    start = (page - 1) * page_size
    end = start + page_size
    return success(
        "查询成功",
        {
            "total": len(categories),
            "pages": max((len(categories) + page_size - 1) // page_size, 1),
            "page": page,
            "page_size": page_size,
            "list": categories[start:end],
        },
    )


@admin_api.get("/api/v1/admin/comment/list")
@admin_required
def admin_comment_list():
    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", 10))
    keyword = request.args.get("keyword")
    return success("查询成功", list_admin_comments(page, page_size, keyword))


@admin_api.get("/api/v1/admin/audit/list")
@admin_required
def admin_audit_list():
    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", 10))
    actor_id = request.args.get("actor_id")
    event_type = request.args.get("event_type")
    start_time = request.args.get("start_time")
    end_time = request.args.get("end_time")
    return success(
        "查询成功",
        list_audit_logs(page, page_size, int(actor_id) if actor_id else None, event_type, start_time, end_time),
    )


# ============ 评论审核功能 ============

@admin_api.get("/api/v1/admin/comments/pending")
@admin_required
def admin_pending_comments():
    """获取待审核评论列表"""
    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", 10))
    return success("查询成功", list_pending_comments(page, page_size))


@admin_api.post("/api/v1/admin/comment/review")
@admin_required
def admin_review_comment():
    """审核评论"""
    payload = request.get_json(silent=True) or {}
    comment_id = payload.get("comment_id")
    approved = payload.get("approved", True)

    if not comment_id:
        return failure("参数错误", 400)

    try:
        comment = review_comment(int(comment_id), approved, g.current_user.id)
        return success("审核成功", {"comment_id": comment.id, "status": comment.status})
    except LookupError as exc:
        return failure(str(exc), 404)
    except ValueError as exc:
        return failure(str(exc), 400)


@admin_api.get("/api/v1/admin/sensitive-words")
@admin_required
def admin_sensitive_words():
    """获取敏感词列表"""
    page = int(request.args.get("page", 1))
    page_size = int(request.args.get("page_size", 50))
    return success("查询成功", list_sensitive_words(page, page_size))


@admin_api.post("/api/v1/admin/sensitive-word")
@admin_required
def admin_add_sensitive_word():
    """添加敏感词"""
    payload = request.get_json(silent=True) or {}
    word = payload.get("word", "").strip()
    category = payload.get("category", "spam")

    if not word:
        return failure("敏感词不能为空", 400)

    try:
        word_record = add_sensitive_word(word, category, g.current_user.id)
        return success("添加成功", {"id": word_record.id, "word": word_record.word})
    except ValueError as exc:
        return failure(str(exc), 400)


@admin_api.delete("/api/v1/admin/sensitive-word/<int:word_id>")
@admin_required
def admin_delete_sensitive_word(word_id: int):
    """删除敏感词"""
    try:
        delete_sensitive_word(word_id, g.current_user.id)
        return success("删除成功")
    except LookupError as exc:
        return failure(str(exc), 404)
