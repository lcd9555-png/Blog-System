"""P5-U4 后台管理改版激活测试"""
from __future__ import annotations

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
    })
    return test_app


@pytest.fixture
def client(app):
    with app.app_context():
        yield app.test_client()


@pytest.fixture
def admin_id(app):
    with app.app_context():
        admin = User.query.filter_by(role=1).first()
        return admin.id


class TestAdminActivation:
    """后台管理改版激活测试"""

    def test_p5_u4_admin_overview_page_renders(self, client, admin_id):
        """后台概览页面渲染"""
        client.post("/api/v1/user/login", json={"username": "admin", "password": "123456"})
        response = client.get("/admin")
        assert response.status_code == 200

    def test_p5_u4_admin_articles_page_works(self, client, admin_id):
        """文章管理页面功能正常"""
        client.post("/api/v1/user/login", json={"username": "admin", "password": "123456"})
        response = client.get("/admin/articles")
        assert response.status_code == 200

    def test_p5_u4_admin_users_page_works(self, client, admin_id):
        """用户管理页面功能正常"""
        client.post("/api/v1/user/login", json={"username": "admin", "password": "123456"})
        response = client.get("/admin/users")
        assert response.status_code == 200

    def test_p5_u4_sidebar_navigation_js_exists(self):
        """侧边栏导航 JS 存在"""
        js_path = "static/js/app.js"
        with open(js_path, "r", encoding="utf-8") as f:
            js_content = f.read()
        assert "admin" in js_content.lower()

    def test_p5_u4_stats_data_loads(self, client, admin_id):
        """统计数据加载成功"""
        client.post("/api/v1/user/login", json={"username": "admin", "password": "123456"})
        response = client.get("/api/v1/admin/dashboard")
        assert response.status_code == 200
        data = response.get_json()
        assert "data" in data