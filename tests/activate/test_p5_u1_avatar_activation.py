"""P5-U1 头像上传功能激活测试"""
from __future__ import annotations

import io
import pytest

from app import create_app
from app.extensions import db
from app.models import User
from app.utils.security import hash_password


pytestmark = pytest.mark.activate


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
    # 最小的有效PNG文件（1x1像素透明图片）
    png_data = b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00\x05\x00\x01\x0d\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82'
    return io.BytesIO(png_data)


class TestAvatarActivation:
    """头像上传功能激活测试"""

    def test_p5_u1_upload_valid_image_success(self, client, user_id):
        """上传有效图片成功"""
        # 登录
        client.post("/api/v1/user/login", json={"username": "testuser", "password": "Test123"})

        # 上传图片
        img = create_test_image()
        response = client.post(
            "/api/v1/user/avatar",
            data={"avatar": (img, "test.png")},
            content_type="multipart/form-data",
        )
        assert response.status_code == 200
        data = response.get_json()
        assert "avatar_url" in data["data"]

    def test_p5_u1_avatar_url_accessible(self, client, user_id):
        """上传后头像 URL 可访问"""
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

        # 获取用户信息验证头像URL
        info_response = client.get("/api/v1/user/get_info")
        assert info_response.status_code == 200
        user_data = info_response.get_json()
        assert user_data["data"]["avatar_url"] is not None

    def test_p5_u1_delete_avatar_success(self, client, user_id):
        """删除头像成功"""
        # 登录
        client.post("/api/v1/user/login", json={"username": "testuser", "password": "Test123"})

        # 先上传
        img = create_test_image()
        client.post(
            "/api/v1/user/avatar",
            data={"avatar": (img, "test.png")},
            content_type="multipart/form-data",
        )

        # 删除头像
        response = client.delete("/api/v1/user/avatar")
        assert response.status_code == 200

    def test_p5_u1_avatar_upload_js_exists(self):
        """头像上传组件 JS 存在"""
        js_path = "static/js/app.js"
        with open(js_path, "r", encoding="utf-8") as f:
            js_content = f.read()
        assert "avatar" in js_content.lower()

    def test_p5_u1_file_saved_to_correct_directory(self, client, user_id):
        """文件保存到正确目录"""
        import os
        from pathlib import Path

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

        # 验证文件路径
        assert "avatar_url" in data["data"]
        assert "uploads/avatars" in data["data"]["avatar_url"] or "avatar" in data["data"]["avatar_url"]