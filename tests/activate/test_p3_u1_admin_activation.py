import pytest


pytestmark = pytest.mark.activate


def _register_and_login_author(client, username="author_1"):
    client.post(
        "/api/v1/user/register",
        json={"username": username, "password": "abc123", "confirm_password": "abc123"},
    )
    login = client.post(
        "/api/v1/user/login",
        json={"username": username, "password": "abc123", "remember_me": True},
    )
    assert login.status_code == 200


def _publish_article(client, title, category_id=1):
    response = client.post(
        "/api/v1/article/publish",
        json={"title": title, "content": f"{title} content body", "category_id": category_id},
    )
    assert response.status_code == 200
    return response.json["data"]["article_id"]


def test_p3_u1_admin_article_list_supports_keyword_filter_and_page_state(client, admin_client):
    _register_and_login_author(client)
    _publish_article(client, "Alpha Post")
    _publish_article(client, "Beta Notes")

    response = admin_client.get("/api/v1/admin/article/list?page=1&page_size=10&keyword=Alpha")
    assert response.status_code == 200
    data = response.json["data"]
    assert data["total"] == 1
    assert data["page"] == 1
    assert data["page_size"] == 10
    assert data["list"][0]["title"] == "Alpha Post"


def test_p3_u1_admin_category_crud_flow(admin_client):
    created = admin_client.post("/api/v1/admin/category/create", json={"name": "Ops"})
    assert created.status_code == 200
    category_id = created.json["data"]["category_id"]

    edited = admin_client.post("/api/v1/admin/category/edit", json={"category_id": category_id, "name": "Ops Team"})
    assert edited.status_code == 200

    listed = admin_client.get("/api/v1/admin/category/list?page=1&page_size=20")
    assert listed.status_code == 200
    data = listed.json["data"]
    assert data["page"] == 1
    assert data["page_size"] == 20
    assert any(item["name"] == "Ops Team" for item in data["list"])

    deleted = admin_client.post("/api/v1/admin/category/delete", json={"category_id": category_id})
    assert deleted.status_code == 200

    refreshed = admin_client.get("/api/v1/admin/category/list?page=1&page_size=20")
    assert all(item["id"] != category_id for item in refreshed.json["data"]["list"])


def test_p3_u1_admin_comment_filter_and_delete_flow(client, admin_client):
    _register_and_login_author(client)
    article_id = _publish_article(client, "Comment Target")
    comment = client.post(
        "/api/v1/comment/publish",
        json={"article_id": article_id, "content": "needs moderation"},
    )
    assert comment.status_code == 200
    comment_id = comment.json["data"]["comment_id"]

    listed = admin_client.get("/api/v1/admin/comment/list?page=1&page_size=10&keyword=Comment")
    assert listed.status_code == 200
    data = listed.json["data"]
    assert data["total"] == 1
    assert data["page"] == 1
    assert data["page_size"] == 10
    assert data["list"][0]["id"] == comment_id

    deleted = admin_client.post("/api/v1/comment/delete", json={"comment_id": comment_id})
    assert deleted.status_code == 200

    refreshed = admin_client.get("/api/v1/admin/comment/list?page=1&page_size=10&keyword=Comment")
    assert refreshed.json["data"]["total"] == 0


def test_p3_u1_admin_audit_filters_flow(admin_client):
    created = admin_client.post("/api/v1/admin/category/create", json={"name": "TraceMe"})
    assert created.status_code == 200

    listed = admin_client.get(
        "/api/v1/admin/audit/list?page=1&page_size=10&actor_id=1&event_type=category_create"
        "&start_time=2000-01-01T00:00:00&end_time=2999-01-01T00:00:00"
    )
    assert listed.status_code == 200
    data = listed.json["data"]
    assert data["total"] >= 1
    assert data["page"] == 1
    assert data["page_size"] == 10
    assert all(item["actor_id"] == 1 for item in data["list"])
    assert all(item["event_type"] == "category_create" for item in data["list"])
