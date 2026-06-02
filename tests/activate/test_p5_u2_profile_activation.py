"""P5-U2 个人中心改版激活测试"""
from __future__ import annotations

import pytest

from app import create_app
from app.extensions import db
from app.models import User, Article, Comment, Category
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
def category_id(app):
    with app.app_context():
        category = Category.query.first()
        return category.id


@pytest.fixture
def article_id(app, user_id, category_id):
    with app.app_context():
        article = Article(
            title="Test Article",
            content="Test content for profile.",
            category_id=category_id,
            user_id=user_id,
        )
        db.session.add(article)
        db.session.commit()
        return article.id


@pytest.fixture
def comment_id(app, user_id, article_id):
    with app.app_context():
        comment = Comment(
            content="Test comment",
            article_id=article_id,
            user_id=user_id,
        )
        db.session.add(comment)
        db.session.commit()
        return comment.id


class TestProfileActivation:
    """个人中心改版激活测试"""

    def test_p5_u2_user_articles_list_loads(self, client, user_id, article_id):
        """用户文章列表加载成功"""
        client.post("/api/v1/user/login", json={"username": "testuser", "password": "Test123"})
        response = client.get("/api/v1/user/articles")
        assert response.status_code == 200
        data = response.get_json()
        assert "list" in data["data"]

    def test_p5_u2_user_comments_list_loads(self, client, user_id, comment_id):
        """用户评论列表加载成功"""
        client.post("/api/v1/user/login", json={"username": "testuser", "password": "Test123"})
        response = client.get("/api/v1/user/comments")
        assert response.status_code == 200
        data = response.get_json()
        assert "list" in data["data"]

    def test_p5_u2_user_favorites_list_loads(self, client, user_id, article_id):
        """用户收藏列表加载成功"""
        client.post("/api/v1/user/login", json={"username": "testuser", "password": "Test123"})
        # 先收藏一篇文章
        client.post("/api/v1/favorite", json={"target_type": "article", "target_id": article_id})
        response = client.get("/api/v1/favorite/my")
        assert response.status_code == 200
        data = response.get_json()
        assert "list" in data["data"]

    def test_p5_u2_profile_page_renders(self, client, user_id):
        """个人中心页面渲染成功"""
        client.post("/api/v1/user/login", json={"username": "testuser", "password": "Test123"})
        response = client.get("/profile")
        assert response.status_code == 200

    def test_p5_u2_tab_switch_js_exists(self):
        """标签切换 JS 函数存在"""
        js_path = "static/js/app.js"
        with open(js_path, "r", encoding="utf-8") as f:
            js_content = f.read()
        assert "switchProfileTab" in js_content or "profile-tab" in js_content