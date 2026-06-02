from __future__ import annotations

from flask import Blueprint, render_template

from app.middleware.request_context import page_admin_required, page_login_required
from app.services.blog_service import get_article_detail


pages = Blueprint("pages", __name__)


@pages.get("/")
def index_page():
    return render_template("index.html", page_id="index")


@pages.get("/article/<int:article_id>")
def article_page(article_id: int):
    return render_template("article_detail.html", page_id="article-detail", article_id=article_id)


@pages.get("/login")
def login_page():
    return render_template("login.html", page_id="login")


@pages.get("/register")
def register_page():
    return render_template("register.html", page_id="register")


@pages.get("/publish")
@page_login_required
def publish_page():
    return render_template("publish_article.html", page_id="publish", edit_mode=False, article=None)


@pages.get("/article/<int:article_id>/edit")
@page_login_required
def edit_article_page(article_id: int):
    article = get_article_detail(article_id)
    return render_template("publish_article.html", page_id="publish", edit_mode=True, article=article)


@pages.get("/profile")
@page_login_required
def profile_page():
    return render_template("personal_center.html", page_id="profile")


@pages.get("/change-password")
@page_login_required
def change_password_page():
    return render_template("change_password.html", page_id="change-password")


@pages.get("/admin")
@page_admin_required
def admin_index_page():
    return render_template("admin_index.html", page_id="admin-index")


@pages.get("/admin/articles")
@page_admin_required
def admin_articles_page():
    return render_template("admin_article.html", page_id="admin-articles")


@pages.get("/admin/users")
@page_admin_required
def admin_users_page():
    return render_template("admin_user.html", page_id="admin-users")


@pages.get("/admin/categories")
@page_admin_required
def admin_categories_page():
    return render_template("admin_category.html", page_id="admin-categories")


@pages.get("/admin/comments")
@page_admin_required
def admin_comments_page():
    return render_template("admin_comment.html", page_id="admin-comments")


@pages.get("/admin/audits")
@page_admin_required
def admin_audits_page():
    return render_template("admin_audit.html", page_id="admin-audits")
