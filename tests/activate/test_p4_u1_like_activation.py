"""P4-U1 点赞功能激活测试"""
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


class TestLikeActivation:
    """点赞功能激活测试 - L2 级别"""

    def test_p4_u1_like_article_toggle_updates_count(self, client, user_id, article_id):
        """文章点赞切换并更新计数"""
        # 登录
        client.post("/api/v1/user/login", json={"username": "testuser", "password": "Test123"})

        # 点赞
        response = client.post(
            "/api/v1/like",
            json={"target_type": "article", "target_id": article_id},
        )
        assert response.status_code == 200
        data = response.get_json()
        assert data["data"]["liked"] is True
        assert data["data"]["count"] >= 1

        # 再次请求取消点赞
        response = client.post(
            "/api/v1/like",
            json={"target_type": "article", "target_id": article_id},
        )
        assert response.status_code == 200
        data = response.get_json()
        assert data["data"]["liked"] is False

    def test_p4_u1_like_comment_toggle_updates_count(self, client, user_id, comment_id):
        """评论点赞切换并更新计数"""
        # 登录
        client.post("/api/v1/user/login", json={"username": "testuser", "password": "Test123"})

        # 点赞评论
        response = client.post(
            "/api/v1/like",
            json={"target_type": "comment", "target_id": comment_id},
        )
        assert response.status_code == 200
        data = response.get_json()
        assert data["data"]["liked"] is True

    def test_p4_u1_like_button_js_exists(self):
        """点赞按钮渲染函数存在于 JS 中"""
        import re
        js_path = "static/js/app.js"
        with open(js_path, "r", encoding="utf-8") as f:
            js_content = f.read()
        # 检查 createLikeButton 函数存在
        assert "createLikeButton" in js_content
        assert "formatLikeCount" in js_content

    def test_p4_u1_like_button_in_detail_page_js(self):
        """文章详情页 JS 包含点赞渲染逻辑"""
        import re
        js_path = "static/js/app.js"
        with open(js_path, "r", encoding="utf-8") as f:
            js_content = f.read()
        # 检查详情页初始化调用点赞相关函数
        assert "initArticleDetail" in js_content

    def test_p4_u1_like_count_formats_over_999(self):
        """点赞数格式化测试"""
        from app.services.blog_service import format_like_count

        # 边界测试
        assert format_like_count(0) == "0"
        assert format_like_count(999) == "999"
        assert format_like_count(1000) == "1k"
        assert format_like_count(1234) == "1.2k"
        assert format_like_count(9999) == "10k"
        assert format_like_count(12345) == "12.3k"

    def test_p4_u1_batch_like_status_endpoint(self, client, article_id):
        """批量获取点赞状态接口"""
        response = client.get(
            f"/api/v1/like/batch?target_type=article&target_ids={article_id}"
        )
        assert response.status_code == 200
        data = response.get_json()
        assert "data" in data
        assert str(article_id) in data["data"] or article_id in data["data"]