import pathlib

import pytest


pytestmark = [pytest.mark.guardrail, pytest.mark.guardrails]


def test_p1_u1_home_page_has_search_and_empty_state_shell(client):
    response = client.get("/")
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert 'id="hero-panel"' in html
    assert 'id="article-search-form"' in html
    assert 'id="article-empty-state"' in html


def test_p1_u1_article_detail_page_has_comment_form_placeholder(client):
    response = client.get("/article/1")
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert 'id="comment-form"' in html
    assert 'id="comment-empty-state"' in html
    assert 'id="comment-loading-state"' in html


def test_p1_u1_admin_dashboard_has_quick_links(admin_client):
    response = admin_client.get("/admin")
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert 'id="admin-quick-links"' in html
    assert "文章管理" in html
    assert "审计日志" in html


def test_p1_u1_frontend_js_does_not_use_alert():
    js_text = pathlib.Path("static/js/app.js").read_text(encoding="utf-8")
    assert "alert(" not in js_text
