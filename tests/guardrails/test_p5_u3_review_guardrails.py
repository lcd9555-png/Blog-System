"""P5-U3 评论审核机制护栏测试"""
from __future__ import annotations

import pytest

from app import create_app
from app.extensions import db
from app.models import User, Article, Category, Comment, SensitiveWord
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


class TestReviewGuardrails:
    """评论审核机制护栏测试"""

    def test_p5_u3_sensitive_word_comment_auto_pending(self, client, user_id, article_id):
        """包含敏感词的评论自动标记待审核"""
        # 先添加敏感词
        with client.application.app_context():
            word = SensitiveWord(word="forbidden", category="spam")
            db.session.add(word)
            db.session.commit()

        client.post("/api/v1/user/login", json={"username": "testuser", "password": "Test123"})
        client.post(
            "/api/v1/comment/publish",
            json={"article_id": article_id, "content": "This is forbidden content"},
        )

        with client.application.app_context():
            comment = Comment.query.order_by(Comment.id.desc()).first()
            assert comment.status == 0

    def test_p5_u3_pending_comment_not_shown_publicly(self, client, article_id, user_id):
        """待审核评论不在前台展示"""
        with client.application.app_context():
            comment = Comment(
                content="Pending comment",
                article_id=article_id,
                user_id=user_id,
                status=0,
            )
            db.session.add(comment)
            db.session.commit()

        response = client.get(f"/api/v1/comment/list?article_id={article_id}")
        data = response.get_json()
        # 待审核评论不应该在列表中
        for item in data["data"]["list"]:
            assert item["content"] != "Pending comment"

    def test_p5_u3_admin_can_review_comment(self, client, admin_id, article_id):
        """管理员可以审核评论"""
        with client.application.app_context():
            comment = Comment(
                content="Test comment",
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
            json={"comment_id": comment_id, "approved": True},
        )
        assert response.status_code == 200

    def test_p5_u3_review_audit_event_recorded(self, client, admin_id, article_id):
        """审核操作记录审计日志"""
        from app.models import AuditLog

        with client.application.app_context():
            comment = Comment(
                content="Audit test",
                article_id=article_id,
                user_id=admin_id,
                status=0,
            )
            db.session.add(comment)
            db.session.commit()
            comment_id = comment.id

        client.post("/api/v1/user/login", json={"username": "admin", "password": "123456"})
        client.post(
            "/api/v1/admin/comment/review",
            json={"comment_id": comment_id, "approved": True},
        )

        with client.application.app_context():
            log = AuditLog.query.filter_by(event_type="comment.approved").first()
            assert log is not None

    def test_p5_u3_sensitive_word_check_function_exists(self):
        """敏感词检测函数存在"""
        from app.services import review_service
        assert hasattr(review_service, 'check_sensitive_words')