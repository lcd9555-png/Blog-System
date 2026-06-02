"""P4-U1 点赞功能护栏测试"""
from __future__ import annotations

import pytest

from app import create_app
from app.extensions import db
from app.models import User, Article, Comment, Category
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


class TestLikeGuardrails:
    """点赞功能护栏测试"""

    def test_p4_u1_like_requires_login(self, client):
        """未登录用户不能点赞"""
        response = client.post(
            "/api/v1/like",
            json={"target_type": "article", "target_id": 1},
        )
        assert response.status_code == 401

    def test_p4_u1_like_invalid_target_type_rejected(self, client, user_id):
        """无效的 target_type 被拒绝"""
        # 登录
        client.post("/api/v1/user/login", json={"username": "testuser", "password": "Test123"})
        response = client.post(
            "/api/v1/like",
            json={"target_type": "invalid_type", "target_id": 1},
        )
        assert response.status_code == 400

    def test_p4_u1_like_nonexistent_target_rejected(self, client, user_id):
        """点赞不存在的目标被拒绝"""
        client.post("/api/v1/user/login", json={"username": "testuser", "password": "Test123"})
        response = client.post(
            "/api/v1/like",
            json={"target_type": "article", "target_id": 99999},
        )
        assert response.status_code == 404

    def test_p4_u1_like_status_returns_count_without_login(self, client, article_id):
        """未登录用户可以查看点赞数量"""
        response = client.get(
            f"/api/v1/like/status?target_type=article&target_id={article_id}"
        )
        assert response.status_code == 200
        data = response.get_json()
        assert "count" in data["data"]
        assert "liked" in data["data"]

    def test_p4_u1_like_count_uses_k_format_over_999(self):
        """点赞数超过 999 使用 k 格式"""
        from app.services.blog_service import format_like_count
        assert format_like_count(1000) == "1k"
        assert format_like_count(1234) == "1.2k"
        assert format_like_count(10000) == "10k"
        assert format_like_count(999) == "999"

    def test_p4_u1_like_button_color_uses_css_variable(self):
        """点赞按钮颜色使用 CSS 变量"""
        import re
        css_path = "static/css/site.css"
        with open(css_path, "r", encoding="utf-8") as f:
            css_content = f.read()
        assert "--like-color" in css_content

    def test_p4_u1_like_audit_event_recorded(self, client, user_id, article_id):
        """点赞成功后记录审计事件"""
        from app.models import AuditLog

        client.post("/api/v1/user/login", json={"username": "testuser", "password": "Test123"})
        client.post("/api/v1/like", json={"target_type": "article", "target_id": article_id})

        # 检查审计日志
        log = AuditLog.query.filter_by(event_type="like.created").first()
        assert log is not None
        assert log.actor_id == user_id