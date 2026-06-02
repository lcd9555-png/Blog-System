from __future__ import annotations

from flask import Blueprint, current_app, g, make_response, request

from app.middleware.request_context import login_required
from app.services.auth_service import (
    change_password,
    login_user,
    register_user,
    revoke_refresh_token,
    rotate_refresh_token,
)
from app.services.blog_service import get_user_articles, get_user_comments
from app.services.user_service import delete_avatar, upload_avatar
from app.utils.responses import failure, success
from app.utils.validators import ValidationError


user_api = Blueprint("user_api", __name__)


def _apply_token_cookies(response, access_token: str | None, refresh_token: str | None) -> None:
    if access_token:
        response.set_cookie(
            current_app.config["ACCESS_COOKIE_NAME"],
            access_token,
            secure=current_app.config["COOKIE_SECURE"],
            samesite=current_app.config["COOKIE_SAMESITE"],
            httponly=False,
            max_age=current_app.config["ACCESS_TOKEN_MINUTES"] * 60,
        )
    if refresh_token:
        response.set_cookie(
            current_app.config["REFRESH_COOKIE_NAME"],
            refresh_token,
            secure=current_app.config["COOKIE_SECURE"],
            samesite=current_app.config["COOKIE_SAMESITE"],
            httponly=True,
            max_age=current_app.config["REFRESH_TOKEN_DAYS"] * 24 * 3600,
        )


@user_api.post("/api/v1/user/register")
def user_register():
    payload = request.get_json(silent=True) or {}
    try:
        register_user(
            payload.get("username", ""),
            payload.get("password", ""),
            payload.get("confirm_password", ""),
        )
        return success("注册成功，请登录")
    except ValidationError as exc:
        return failure(str(exc), 400)


@user_api.post("/api/v1/user/login")
def user_login():
    payload = request.get_json(silent=True) or {}
    remember_me = bool(payload.get("remember_me"))
    try:
        user, access_token, refresh_token = login_user(
            payload.get("username", ""),
            payload.get("password", ""),
            remember_me,
        )
        response = make_response(
            success(
                "登录成功，欢迎回来",
                {
                    "username": user.username,
                    "role": user.role,
                    "access_token": access_token,
                    "refresh_token": refresh_token,
                },
            )
        )
        _apply_token_cookies(response, access_token, refresh_token)
        return response
    except ValidationError as exc:
        return failure(str(exc), 400)
    except PermissionError as exc:
        return failure(str(exc), 403)


@user_api.get("/api/v1/user/logout")
def user_logout():
    refresh_token = request.cookies.get(current_app.config["REFRESH_COOKIE_NAME"])
    revoke_refresh_token(refresh_token)
    response = make_response(success("已成功退出登录"))
    response.delete_cookie(current_app.config["ACCESS_COOKIE_NAME"])
    response.delete_cookie(current_app.config["REFRESH_COOKIE_NAME"])
    return response


@user_api.post("/api/v1/auth/refresh")
def auth_refresh():
    payload = request.get_json(silent=True) or {}
    refresh_token = payload.get("refresh_token") or request.cookies.get(current_app.config["REFRESH_COOKIE_NAME"])
    if not refresh_token:
        return failure("未登录", 401)
    try:
        _, access_token, new_refresh_token = rotate_refresh_token(refresh_token)
        response = make_response(
            success(
                "刷新成功",
                {"access_token": access_token, "refresh_token": new_refresh_token},
            )
        )
        _apply_token_cookies(response, access_token, new_refresh_token)
        return response
    except PermissionError as exc:
        return failure(str(exc), 401)


@user_api.post("/api/v1/user/change_password")
@login_required
def user_change_password():
    payload = request.get_json(silent=True) or {}
    try:
        change_password(
            g.current_user,
            payload.get("old_password", ""),
            payload.get("new_password", ""),
            payload.get("confirm_new_password", ""),
        )
        response = make_response(success("密码修改成功，请重新登录"))
        response.delete_cookie(current_app.config["ACCESS_COOKIE_NAME"])
        response.delete_cookie(current_app.config["REFRESH_COOKIE_NAME"])
        return response
    except ValidationError as exc:
        return failure(str(exc), 400)


@user_api.get("/api/v1/user/get_info")
@login_required
def user_get_info():
    return success(
        "查询成功",
        {
            "id": g.current_user.id,
            "username": g.current_user.username,
            "role": g.current_user.role,
            "status": g.current_user.status,
            "avatar_url": g.current_user.avatar_url,
        },
    )


@user_api.post("/api/v1/user/avatar")
@login_required
def user_upload_avatar():
    """上传头像"""
    if "avatar" not in request.files:
        return failure("未选择文件", 400)

    file = request.files["avatar"]
    if not file.filename:
        return failure("文件名为空", 400)

    try:
        result = upload_avatar(g.current_user, file)
        return success("头像上传成功", result)
    except ValueError as exc:
        return failure(str(exc), 400)


@user_api.delete("/api/v1/user/avatar")
@login_required
def user_delete_avatar():
    """删除头像"""
    delete_avatar(g.current_user)
    return success("头像已删除")


@user_api.get("/api/v1/user/articles")
@login_required
def user_articles():
    """获取用户文章列表"""
    try:
        page = int(request.args.get("page", 1))
        page_size = int(request.args.get("page_size", 10))
        data = get_user_articles(g.current_user.id, page, page_size)
        return success("查询成功", data)
    except ValueError:
        return failure("参数错误", 400)


@user_api.get("/api/v1/user/comments")
@login_required
def user_comments():
    """获取用户评论列表"""
    try:
        page = int(request.args.get("page", 1))
        page_size = int(request.args.get("page_size", 10))
        data = get_user_comments(g.current_user.id, page, page_size)
        return success("查询成功", data)
    except ValueError:
        return failure("参数错误", 400)
