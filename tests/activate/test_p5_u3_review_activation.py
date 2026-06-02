"""P5-U3 评论审核机制激活测试"""
from __future__ import annotations

import pytest

from app import create_app
from app.extensions import db
from app.models import User, Article, Category, Comment, SensitiveWord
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
            content="Test content.",
            category_id=category.id,
            user_id=user_id,
        )
        db.session.add(article)
        db.session.commit()
        return article.id


@pytest.fixture
def sensitive_word_id(app, admin_id):
    with app.app_context():
        word = SensitiveWord(word="badword", category="spam")
        db.session.add(word)
        db.session.commit()
        return word.id


class TestReviewActivation:
    """评论审核机制激活测试"""

    def test_p5_u3_comment_with_sensitive_word_pending(self, client, user_id, article_id, sensitive_word_id):
        """发布包含敏感词的评论进入待审核"""
        client.post("/api/v1/user/login", json={"username": "testuser", "password": "Test123"})
        response = client.post(
            "/api/v1/comment/publish",
            json={"article_id": article_id, "content": "This is a badword comment"},
        )
        assert response.status_code == 200
        # 检查评论状态为待审核
        with client.application.app_context():
            comment = Comment.query.order_by(Comment.id.desc()).first()
            assert comment.status == 0  # 待审核

    def test_p5_u3_approved_comment_visible(self, client, admin_id, article_id):
        """管理员通过审核后评论可见"""
        # 先创建一条待审核评论
        with client.application.app_context():
            comment = Comment(
                content="Test pending comment",
                article_id=article_id,
                user_id=admin_id,
                status=0,
            )
            db.session.add(comment)
            db.session.commit()
            comment_id = comment.id

        # 管理员审核通过
        client.post("/api/v1/user/login", json={"username": "admin", "password": "123456"})
        response = client.post(
            "/api/v1/admin/comment/review",
            json={"comment_id": comment_id, "approved": True},
        )
        assert response.status_code == 200

        # 检查评论状态
        with client.application.app_context():
            comment = db.session.get(Comment, comment_id)
            assert comment.status == 1  # 已通过

    def test_p5_u3_rejected_comment_not_visible(self, client, admin_id, article_id):
        """管理员拒绝评论后评论不可见"""
        with client.application.app_context():
            comment = Comment(
                content="Test rejected comment",
                article_id=article_id,
                user_id=admin_id,
                status=0,
            )
            db.session.add(comment)
            db.session.commit()
            comment_id = comment.id

        client.post("/api/v1/user/login", json={"username": "admin", "password": "123456"})
        response = client.post(
            "/api/v1/admin/comment/review",
            json={"comment_id": comment_id, "approved": False},
        )
        assert response.status_code == 200

        with client.application.app_context():
            comment = db.session.get(Comment, comment_id)
            assert comment.status == 2  # 已拒绝

    def test_p5_u3_sensitive_word_crud(self, client, admin_id):
        """敏感词增删改功能正常"""
        client.post("/api/v1/user/login", json={"username": "admin", "password": "123456"})

        # 添加敏感词
        response = client.post(
            "/api/v1/admin/sensitive-word",
            json={"word": "testbadword", "category": "spam"},
        )
        assert response.status_code == 200

        # 获取列表
        response = client.get("/api/v1/admin/sensitive-words")
        assert response.status_code == 200
        data = response.get_json()
        assert "list" in data["data"]

    def test_p5_u3_pending_comments_list_loads(self, client, admin_id, article_id):
        """待审核列表加载成功"""
        with client.application.app_context():
            comment = Comment(
                content="Pending comment",
                article_id=article_id,
                user_id=admin_id,
                status=0,
            )
            db.session.add(comment)
            db.session.commit()

        client.post("/api/v1/user/login", json={"username": "admin", "password": "123456"})
        response = client.get("/api/v1/admin/comments/pending")
        assert response.status_code == 200
        data = response.get_json()
        assert "list" in data["data"]