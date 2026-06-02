"""P5-U1 头像上传功能护栏测试"""
from __future__ import annotations

import io
import pytest

from app import create_app
from app.extensions import db
from app.models import User
from app.utils.security import hash_password


pytestmark = pytest.mark.guardrail


@pytest.fixture
def app():
    test_app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "AUTO_CREATE_DB": True,
        "ADMIN_USERNAME": "admin",
        "ADMIN_PASSWORD": "123456",
        "DEFAULT_CATEGORY": "技术",
        "UPLOAD_FOLDER": "instance/uploads/avatars",
    })
    return test_app


@pytest.fixture
def client(app):
    with app.app_context():
        yield app.test_client()


@pytest.fixture
def user_id(app):
    with app.app_context():
        user = User(username="testuser", password=hash_password("Test123"), role=0)
        db.session.add(user)
        db.session.commit()
        return user.id


def create_test_image():
    """创建测试图片（最小有效PNG）"""
    png_data = b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00\x05\x00\x01\x0d\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82'
    return io.BytesIO(png_data)


def create_large_image():
    """创建大图片（模拟超过2MB）"""
    # 创建一个大于2MB的文件
    large_data = b'x' * (3 * 1024 * 1024)  # 3MB
    return io.BytesIO(large_data)


class TestAvatarGuardrails:
    """头像上传功能护栏测试"""

    def test_p5_u1_upload_requires_login(self, client):
        """未登录用户不能上传头像"""
        img = create_test_image()
        response = client.post(
            "/api/v1/user/avatar",
            data={"avatar": (img, "test.png")},
            content_type="multipart/form-data",
        )
        assert response.status_code == 401

    def test_p5_u1_file_too_large_rejected(self, client, user_id):
        """文件大小超过 2MB 被拒绝"""
        # 登录
        client.post("/api/v1/user/login", json={"username": "testuser", "password": "Test123"})

        # 上传大图片
        img = create_large_image()
        response = client.post(
            "/api/v1/user/avatar",
            data={"avatar": (img, "large.png")},
            content_type="multipart/form-data",
        )
        # 应该返回 400 或 413
        assert response.status_code in [400, 413, 422]

    def test_p5_u1_invalid_format_rejected(self, client, user_id):
        """不支持的文件格式被拒绝"""
        # 登录
        client.post("/api/v1/user/login", json={"username": "testuser", "password": "Test123"})

        # 创建一个非图片文件
        fake_file = io.BytesIO(b"not an image")
        response = client.post(
            "/api/v1/user/avatar",
            data={"avatar": (fake_file, "test.txt")},
            content_type="multipart/form-data",
        )
        assert response.status_code == 400

    def test_p5_u1_avatar_url_uses_relative_path(self, client, user_id):
        """头像 URL 使用相对路径"""
        # 登录
        client.post("/api/v1/user/login", json={"username": "testuser", "password": "Test123"})

        # 上传图片
        img = create_test_image()
        response = client.post(
            "/api/v1/user/avatar",
            data={"avatar": (img, "test.png")},
            content_type="multipart/form-data",
        )
        data = response.get_json()

        # URL 不应该包含完整域名
        assert "http://" not in data["data"]["avatar_url"]
        assert "https://" not in data["data"]["avatar_url"]

    def test_p5_u1_upload_updates_user_info(self, client, user_id):
        """上传成功后更新用户信息"""
        # 登录
        client.post("/api/v1/user/login", json={"username": "testuser", "password": "Test123"})

        # 获取上传前的用户信息
        info_before = client.get("/api/v1/user/get_info").get_json()

        # 上传图片
        img = create_test_image()
        client.post(
            "/api/v1/user/avatar",
            data={"avatar": (img, "test.png")},
            content_type="multipart/form-data",
        )

        # 获取上传后的用户信息
        info_after = client.get("/api/v1/user/get_info").get_json()

        # 头像URL应该已更新
        assert info_after["data"]["avatar_url"] != info_before["data"].get("avatar_url")

    def test_p5_u1_avatar_audit_event_recorded(self, client, user_id):
        """上传成功后记录审计事件"""
        from app.models import AuditLog

        # 登录
        client.post("/api/v1/user/login", json={"username": "testuser", "password": "Test123"})

        # 上传图片
        img = create_test_image()
        client.post(
            "/api/v1/user/avatar",
            data={"avatar": (img, "test.png")},
            content_type="multipart/form-data",
        )

        # 检查审计日志
        log = AuditLog.query.filter_by(event_type="avatar.uploaded").first()
        assert log is not None
        assert log.actor_id == user_id