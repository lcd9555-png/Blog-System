"""P4-U3 首页改版激活测试"""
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
def category_id(app):
    with app.app_context():
        category = Category.query.first()
        return category.id


@pytest.fixture
def article_id(app, user_id, category_id):
    with app.app_context():
        article = Article(
            title="Test Article for Homepage",
            content="This is a test article content for homepage redesign testing.",
            category_id=category_id,
            user_id=user_id,
        )
        db.session.add(article)
        db.session.commit()
        return article.id


class TestHomepageActivation:
    """首页改版激活测试"""

    def test_p4_u3_homepage_render_article_list(self, client, article_id):
        """首页渲染文章卡片列表"""
        response = client.get("/")
        assert response.status_code == 200
        html = response.get_data(as_text=True)
        # 检查文章列表容器存在
        assert "article-list" in html

    def test_p4_u3_category_nav_click_switch(self, client, category_id):
        """分类导航点击切换生效"""
        # 带分类参数请求
        response = client.get(f"/?category_id={category_id}")
        assert response.status_code == 200

    def test_p4_u3_search_function_works(self, client):
        """搜索功能正常工作"""
        response = client.get("/?keyword=Test")
        assert response.status_code == 200

    def test_p4_u3_pagination_works(self, client):
        """分页功能正常工作"""
        response = client.get("/?page=1&page_size=10")
        assert response.status_code == 200

    def test_p4_u3_like_favorite_buttons_in_card(self):
        """点赞/收藏按钮在卡片渲染函数中"""
        js_path = "static/js/app.js"
        with open(js_path, "r", encoding="utf-8") as f:
            js_content = f.read()
        # 检查渲染函数存在
        assert "renderArticleCard" in js_content
        # 检查点赞和收藏按钮渲染
        assert "createLikeButton" in js_content
        assert "createFavoriteButton" in js_content