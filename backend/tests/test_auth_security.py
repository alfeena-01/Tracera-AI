import hashlib
import hmac
import json

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.connection import Base, get_db
from app.database.models import User
from app.main import app
import app.main as main_module
import app.services.auth_security as security


@pytest.fixture
def auth_client(monkeypatch):
    monkeypatch.setattr(security, "SECRET_KEY", "test-secret-key-that-is-long-enough-123456")
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(test_engine)
    factory = sessionmaker(bind=test_engine, autoflush=False, expire_on_commit=False)

    def override_db():
        db = factory()
        try:
            yield db
        finally:
            db.close()

    previous_auth_disabled = getattr(app.state, "auth_disabled", False)
    previous_overrides = app.dependency_overrides.copy()
    app.dependency_overrides[get_db] = override_db
    app.state.auth_disabled = False
    monkeypatch.setattr(main_module, "SessionLocal", factory)
    client = TestClient(app)
    try:
        yield client, factory, monkeypatch
    finally:
        client.close()
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous_overrides)
        app.state.auth_disabled = previous_auth_disabled
        test_engine.dispose()


def register_user(client, *, email, role=None):
    payload = {
        "email": email,
        "full_name": "Test User",
        "password": "a-long-test-password",
    }
    if role is not None:
        payload["role"] = role
    return client.post("/api/auth/register", json=payload)


def create_user(factory, email, role):
    with factory() as db:
        user = User(
            email=email,
            full_name=email.split("@")[0],
            password_hash=security.hash_password("a-long-test-password"),
            role=role,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return user.id


def auth_headers(user_id, role):
    return {"Authorization": f"Bearer {security.create_access_token(user_id, role)}"}


def malformed_identity_token(subject):
    payload = {"sub": subject, "role": "admin", "exp": 4_102_444_800}
    body = security._b64(json.dumps(payload, separators=(",", ":")).encode())
    signature = security._b64(
        hmac.new(security.SECRET_KEY.encode(), body.encode(), hashlib.sha256).digest()
    )
    return f"{body}.{signature}"


def test_password_hash_and_signed_token(monkeypatch):
    monkeypatch.setattr(security, "SECRET_KEY", "x" * 48)
    encoded = security.hash_password("correct-horse-battery")
    assert security.verify_password("correct-horse-battery", encoded)
    assert not security.verify_password("wrong-password", encoded)
    token = security.create_access_token(17, "analyst")
    assert security.decode_access_token(token)["sub"] == "17"
    assert security.decode_access_token(token + "x") is None


def test_registration_login_and_active_analyst_access(auth_client):
    client, _, _ = auth_client
    registration = register_user(client, email="analyst@example.com", role="investigator")
    assert registration.status_code == 201
    assert registration.json()["role"] == "analyst"
    assert register_user(client, email="admin@example.com", role="admin").json()["role"] == "analyst"
    assert register_user(client, email="analyst@example.com").status_code == 409
    assert client.post(
        "/api/auth/login",
        json={"email": "analyst@example.com", "password": "wrong-password"},
    ).status_code == 401
    login = client.post(
        "/api/auth/login",
        json={"email": "analyst@example.com", "password": "a-long-test-password"},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    assert client.get("/api/auth/me", headers=headers).json()["role"] == "analyst"
    assert client.get("/api/dashboard/metrics", headers=headers).status_code == 200
    assert client.get("/api/dashboard/metrics").status_code == 401
    csv = "type,amount,nameOrig,nameDest\nTRANSFER,100,acct-a,acct-b\n"
    assert client.post(
        "/api/dataset/upload",
        headers=headers,
        files={"file": ("sample.csv", csv, "text/csv")},
    ).status_code == 200


@pytest.mark.parametrize("account_state", ["inactive", "deleted"])
def test_inactive_or_deleted_user_is_rejected(auth_client, account_state):
    client, factory, _ = auth_client
    user_id = create_user(factory, f"{account_state}@example.com", "analyst")
    headers = auth_headers(user_id, "analyst")
    assert client.get("/api/dashboard/metrics", headers=headers).status_code == 200
    with factory() as db:
        user = db.get(User, user_id)
        if account_state == "inactive":
            user.is_active = False
        else:
            db.delete(user)
        db.commit()
    assert client.get("/api/dashboard/metrics", headers=headers).status_code == 401


def test_database_role_overrides_role_embedded_in_old_token(auth_client):
    client, factory, _ = auth_client
    user_id = create_user(factory, "role-change@example.com", "admin")
    headers = auth_headers(user_id, "admin")
    assert client.post(
        "/api/auth/users/provision",
        headers=headers,
        json={
            "email": "new-investigator@example.com",
            "full_name": "New Investigator",
            "password": "a-long-test-password",
            "role": "investigator",
        },
    ).status_code == 200

    with factory() as db:
        user = db.get(User, user_id)
        user.role = "analyst"
        db.commit()

    assert client.get("/api/dashboard/metrics", headers=headers).status_code == 200
    assert client.post(
        "/api/auth/users/provision",
        headers=headers,
        json={
            "email": "forbidden-admin@example.com",
            "full_name": "Forbidden User",
            "password": "a-long-test-password",
            "role": "admin",
        },
    ).status_code == 403


def test_analyst_cannot_provision_investigator_or_admin(auth_client):
    client, factory, _ = auth_client
    analyst_id = create_user(factory, "provision-analyst@example.com", "analyst")
    headers = auth_headers(analyst_id, "analyst")
    for role in ("investigator", "admin"):
        response = client.post(
            "/api/auth/users/provision",
            headers=headers,
            json={
                "email": f"prohibited-{role}@example.com",
                "full_name": "Prohibited User",
                "password": "a-long-test-password",
                "role": role,
            },
        )
        assert response.status_code == 403


@pytest.mark.parametrize("subject", ["not-a-user-id", 0, -1, True, None])
def test_malformed_token_identity_is_rejected(auth_client, subject):
    client, _, _ = auth_client
    token = malformed_identity_token(subject)
    response = client.get(
        "/api/dashboard/metrics",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 401


def test_database_lookup_failure_fails_closed(auth_client):
    client, _, monkeypatch = auth_client

    def unavailable_session():
        raise OperationalError("user lookup", {}, RuntimeError("database unavailable"))

    monkeypatch.setattr(main_module, "SessionLocal", unavailable_session)
    user_id = 1
    response = client.get(
        "/api/dashboard/metrics",
        headers=auth_headers(user_id, "admin"),
    )
    assert response.status_code == 503


def test_role_dependency_database_failure_fails_closed(auth_client):
    _, factory, _ = auth_client
    user_id = create_user(factory, "dependency-failure@example.com", "analyst")

    def unavailable_db():
        raise OperationalError("role authorization", {}, RuntimeError("database unavailable"))

    app.dependency_overrides[get_db] = unavailable_db
    client = TestClient(app, raise_server_exceptions=False)
    response = client.post(
        "/api/auth/users/provision",
        headers=auth_headers(user_id, "admin"),
        json={
            "email": "must-not-be-created@example.com",
            "full_name": "Must Not Be Created",
            "password": "a-long-test-password",
            "role": "investigator",
        },
    )
    client.close()
    assert response.status_code == 500
