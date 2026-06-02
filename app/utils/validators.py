from __future__ import annotations

import re


USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9_]{6,20}$")
PASSWORD_PATTERN = re.compile(r"^[A-Za-z0-9]{6,16}$")


class ValidationError(ValueError):
    pass


def require_username(username: str) -> str:
    if not USERNAME_PATTERN.fullmatch(username or ""):
        raise ValidationError("用户名仅支持字母、数字、下划线，长度6-20位")
    return username


def require_password(password: str) -> str:
    if not PASSWORD_PATTERN.fullmatch(password or ""):
        raise ValidationError("密码需为6-16位字母或数字")
    return password


def require_category_name(name: str) -> str:
    value = (name or "").strip()
    if not value:
        raise ValidationError("分类名称不能为空")
    if len(value) < 2:
        raise ValidationError("分类名称至少2位")
    if len(value) > 10:
        raise ValidationError("分类名称不能超过10位")
    return value


def require_article_title(title: str) -> str:
    value = (title or "").strip()
    if not value:
        raise ValidationError("文章标题不能为空")
    if len(value) > 50:
        raise ValidationError("文章标题不能超过50位")
    return value


def require_article_content(content: str) -> str:
    value = (content or "").strip()
    if not value:
        raise ValidationError("文章内容不能为空")
    if len(value) < 10:
        raise ValidationError("文章内容至少10位")
    if len(value) > 5000:
        raise ValidationError("文章内容不能超过5000位，请精简内容")
    return value


def require_comment_content(content: str) -> str:
    value = (content or "").strip()
    if not value:
        raise ValidationError("评论内容不能为空")
    if len(value) > 500:
        raise ValidationError("评论内容不能超过500位，请精简内容")
    return value
