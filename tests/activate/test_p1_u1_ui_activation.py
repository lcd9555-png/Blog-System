import pytest


pytestmark = pytest.mark.activate


def test_p1_u1_home_page_renders_hero_and_results_shell(client):
    response = client.get("/")
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert 'id="hero-panel"' in html
    assert 'id="article-summary"' in html
    assert 'id="article-list"' in html


def test_p1_u1_admin_page_requires_admin_and_renders_dashboard_shell(client, admin_client):
    client.post(
        "/api/v1/user/register",
        json={"username": "reader_1", "password": "abc123", "confirm_password": "abc123"},
    )
    client.post(
        "/api/v1/user/login",
        json={"username": "reader_1", "password": "abc123", "remember_me": True},
    )
    denied = client.get("/admin", follow_redirects=False)
    assert denied.status_code == 302
    assert denied.headers["Location"].endswith("/")

    allowed = admin_client.get("/admin")
    html = allowed.get_data(as_text=True)
    assert allowed.status_code == 200
    assert 'id="dashboard-cards"' in html
    assert 'id="admin-quick-links"' in html
