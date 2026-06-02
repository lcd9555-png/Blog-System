import pytest


pytestmark = [pytest.mark.guardrail, pytest.mark.guardrails]


def test_p0_u1_register_rejects_invalid_username(client):
    response = client.post(
        "/api/v1/user/register",
        json={"username": "bad!", "password": "abc123", "confirm_password": "abc123"},
    )
    assert response.status_code == 400
    assert "用户名仅支持字母、数字、下划线" in response.json["message"]


def test_p0_u1_publish_requires_login(client):
    response = client.post(
        "/api/v1/article/publish",
        json={"title": "hello", "content": "hello world body", "category_id": 1},
    )
    assert response.status_code == 401
    assert response.json["message"] == "未登录"


def test_p0_u1_login_lock_after_five_failures(client):
    client.post(
        "/api/v1/user/register",
        json={"username": "tester_1", "password": "abc123", "confirm_password": "abc123"},
    )
    for _ in range(5):
        response = client.post(
            "/api/v1/user/login",
            json={"username": "tester_1", "password": "wrong123", "remember_me": False},
        )
    assert response.status_code == 400
    locked = client.post(
        "/api/v1/user/login",
        json={"username": "tester_1", "password": "abc123", "remember_me": False},
    )
    assert locked.status_code == 403
    assert "10分钟后再试" in locked.json["message"]


def test_p0_u1_admin_cannot_disable_self(admin_client):
    response = admin_client.post("/api/v1/admin/user/disable", json={"user_id": 1})
    assert response.status_code == 403
    assert "无法禁用自己的账号" in response.json["message"]
