"""用户服务层 - 头像上传等功能"""
from __future__ import annotations

import os
from datetime import UTC, datetime
from pathlib import Path

from flask import current_app
from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename

from app.extensions import db
from app.models import User
from app.services.audit_service import log_audit


ALLOWED_EXTENSIONS = {'jpg', 'jpeg', 'png', 'gif', 'webp'}
MAX_FILE_SIZE = 2 * 1024 * 1024  # 2MB


def allowed_file(filename: str) -> bool:
    """检查文件扩展名是否允许"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def validate_avatar_file(file: FileStorage) -> tuple[bool, str]:
    """
    验证头像文件

    Returns:
        (is_valid, error_message)
    """
    if not file:
        return False, "未选择文件"

    if not file.filename:
        return False, "文件名为空"

    if not allowed_file(file.filename):
        return False, f"不支持的文件格式，仅支持: {', '.join(ALLOWED_EXTENSIONS)}"

    # 检查文件大小
    file.seek(0, os.SEEK_END)
    file_size = file.tell()
    file.seek(0)

    if file_size > MAX_FILE_SIZE:
        return False, f"文件大小超过限制 (最大 {MAX_FILE_SIZE // 1024 // 1024}MB)"

    return True, ""


def upload_avatar(user: User, file: FileStorage) -> dict:
    """
    上传用户头像

    Args:
        user: 当前用户
        file: 上传的文件

    Returns:
        {"avatar_url": "/uploads/avatars/1_1234567890.png"}

    Raises:
        ValueError: 文件验证失败
    """
    is_valid, error = validate_avatar_file(file)
    if not is_valid:
        raise ValueError(error)

    # 获取文件扩展名
    ext = file.filename.rsplit('.', 1)[1].lower()

    # 生成文件名: {user_id}_{timestamp}.{ext}
    timestamp = int(datetime.now(UTC).timestamp())
    filename = f"{user.id}_{timestamp}.{ext}"

    # 确保上传目录存在
    upload_folder = Path(current_app.config.get('UPLOAD_FOLDER', 'instance/uploads/avatars'))
    upload_folder.mkdir(parents=True, exist_ok=True)

    # 删除旧头像
    if user.avatar_url:
        old_path = get_avatar_path(user.avatar_url)
        if old_path.exists():
            old_path.unlink()

    # 保存新头像
    file_path = upload_folder / filename
    file.save(file_path)

    # 更新用户记录
    user.avatar_url = f"/uploads/avatars/{filename}"
    user.avatar_updated_at = datetime.now(UTC)
    db.session.commit()

    log_audit("avatar.uploaded", result="success", actor_id=user.id, target_type="user", target_id=user.id)

    return {"avatar_url": user.avatar_url}


def delete_avatar(user: User) -> None:
    """删除用户头像"""
    if not user.avatar_url:
        return

    # 删除文件
    file_path = get_avatar_path(user.avatar_url)
    if file_path.exists():
        file_path.unlink()

    # 更新用户记录
    user.avatar_url = None
    user.avatar_updated_at = None
    db.session.commit()

    log_audit("avatar.deleted", result="success", actor_id=user.id, target_type="user", target_id=user.id)


def get_avatar_path(avatar_url: str) -> Path:
    """从 URL 获取文件路径"""
    # avatar_url 格式: /uploads/avatars/{filename}
    filename = avatar_url.split('/')[-1]
    upload_folder = Path(current_app.config.get('UPLOAD_FOLDER', 'instance/uploads/avatars'))
    return upload_folder / filename