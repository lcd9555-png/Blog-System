from __future__ import annotations

import pytest

from app import create_app


@pytest.fixture()
def app():
    app = create_app(
        {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "AUTO_CREATE_DB": True,
        }
    )
    return app


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def admin_client(app):
    client = app.test_client()
    client.post(
        "/api/v1/user/login",
        json={"username": "admin001", "password": "Admin123", "remember_me": True},
    )
    return client
