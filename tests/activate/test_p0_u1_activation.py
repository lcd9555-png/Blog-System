import pytest


pytestmark = pytest.mark.activate


def test_p0_u1_http_flow_register_login_publish_comment_and_admin_dashboard(client, admin_client):
    register = client.post(
        "/api/v1/user/register",
        json={"username": "tester_1", "password": "abc123", "confirm_password": "abc123"},
    )
    assert register.status_code == 200

    login = client.post(
        "/api/v1/user/login",
        json={"username": "tester_1", "password": "abc123", "remember_me": True},
    )
    assert login.status_code == 200
    assert login.json["data"]["role"] == 0

    publish = client.post(
        "/api/v1/article/publish",
        json={"title": "first title", "content": "hello world content", "category_id": 1},
    )
    assert publish.status_code == 200
    article_id = publish.json["data"]["article_id"]

    comment = client.post(
        "/api/v1/comment/publish",
        json={"article_id": article_id, "content": "nice post"},
    )
    assert comment.status_code == 200

    detail = client.get(f"/api/v1/article/detail?article_id={article_id}")
    assert detail.status_code == 200
    assert detail.json["data"]["title"] == "first title"

    dashboard = admin_client.get("/api/v1/admin/dashboard")
    assert dashboard.status_code == 200
    assert dashboard.json["data"]["article_count"] == 1
