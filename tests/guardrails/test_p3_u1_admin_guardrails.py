import pathlib

import pytest


pytestmark = [pytest.mark.guardrail, pytest.mark.guardrails]


def test_p3_u1_admin_article_page_has_workflow_shell(admin_client):
    response = admin_client.get("/admin/articles")
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert 'id="admin-article-search"' in html
    assert 'id="admin-article-loading-state"' in html
    assert 'id="admin-article-empty-state"' in html
    assert 'id="admin-article-error-state"' in html
    assert 'id="admin-article-pagination"' in html


def test_p3_u1_admin_category_page_has_form_and_table_shell(admin_client):
    response = admin_client.get("/admin/categories")
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert 'id="category-form"' in html
    assert 'id="category-submit-btn"' in html
    assert 'id="category-form-mode"' in html
    assert 'id="admin-category-empty-state"' in html
    assert 'id="admin-category-error-state"' in html


def test_p3_u1_admin_audit_page_has_filter_shell(admin_client):
    response = admin_client.get("/admin/audits")
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert 'id="admin-audit-filter"' in html
    assert 'name="actor_id"' in html
    assert 'name="event_type"' in html
    assert 'name="start_time"' in html
    assert 'name="end_time"' in html
    assert 'id="admin-audit-pagination"' in html


def test_p3_u1_admin_frontend_js_avoids_prompt_and_reload_shortcuts():
    js_text = pathlib.Path("static/js/app.js").read_text(encoding="utf-8")
    assert "prompt(" not in js_text
    assert "location.reload(" not in js_text
