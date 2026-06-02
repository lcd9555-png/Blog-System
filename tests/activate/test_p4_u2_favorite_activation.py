"""P4-U2 收藏功能激活测试"""
from __future__ import annotations

import pytest

from app import create_app
from app.extensions import db
from app.models import User, Article, Category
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
def user_id(app):
    with app.app_context():
        user = User(username="testuser", password=hash_password("Test123"), role=0)
        db.session.add(user)
        db.session.commit()
        return user.id


@pytest.fixture
def article_id(app, user_id):
    with app.app_context():
        category = Category.query.first()
        article = Article(
            title="Test Article",
            content="This is a test article content.",
            category_id=category.id,
            user_id=user_id,
        )
        db.session.add(article)
        db.session.commit()
        return article.id


class TestFavoriteActivation:
    """收藏功能激活测试"""

    def test_p4_u2_favorite_article_toggle_updates_count(self, client, user_id, article_id):
        """文章收藏切换并更新计数"""
        # 登录
        client.post("/api/v1/user/login", json={"username": "testuser", "password": "Test123"})

        # 收藏
        response = client.post(
            "/api/v1/favorite",
            json={"target_type": "article", "target_id": article_id},
        )
        assert response.status_code == 200
        data = response.get_json()
        assert data["data"]["favorited"] is True
        assert data["data"]["count"] >= 1

        # 再次请求取消收藏
        response = client.post(
            "/api/v1/favorite",
            json={"target_type": "article", "target_id": article_id},
        )
        assert response.status_code == 200
        data = response.get_json()
        assert data["data"]["favorited"] is False

    def test_p4_u2_batch_favorite_status_endpoint(self, client, article_id):
        """批量获取收藏状态接口"""
        response = client.get(
            f"/api/v1/favorite/batch?target_type=article&target_ids={article_id}"
        )
        assert response.status_code == 200
        data = response.get_json()
        assert "data" in data
        assert str(article_id) in data["data"] or article_id in data["data"]

    def test_p4_u2_favorite_count_formats_over_999(self):
        """收藏数格式化测试"""
        from app.services.blog_service import format_favorite_count

        assert format_favorite_count(0) == "0"
        assert format_favorite_count(999) == "999"
        assert format_favorite_count(1000) == "1k"
        assert format_favorite_count(1234) == "1.2k"
        assert format_favorite_count(9999) == "10k"
        assert format_favorite_count(12345) == "12.3k"

    def test_p4_u2_favorite_button_js_exists(self):
        """收藏按钮渲染函数存在于 JS 中"""
        js_path = "static/js/app.js"
        with open(js_path, "r", encoding="utf-8") as f:
            js_content = f.read()
        assert "createFavoriteButton" in js_content
        assert "formatFavoriteCount" in js_content

    def test_p4_u2_my_favorites_endpoint(self, client, user_id, article_id):
        """我的收藏列表接口"""
        # 登录
        client.post("/api/v1/user/login", json={"username": "testuser", "password": "Test123"})

        # 先收藏文章
        client.post("/api/v1/favorite", json={"target_type": "article", "target_id": article_id})

        # 获取我的收藏列表
        response = client.get("/api/v1/favorite/my")
        assert response.status_code == 200
        data = response.get_json()
        assert "data" in data
        assert "list" in data["data"]
        assert len(data["data"]["list"]) >= 1