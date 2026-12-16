import pytest
from datetime import datetime, timedelta, timezone
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.connection import Base, get_db
from app.database.schemas import SecurityEventCreate
from app.services.security_intelligence_engine import _load_account_history
from app.database.models import (
    SecurityAssessment,
    SecurityEvent,
    Transaction,
)
from app.main import app


@pytest.fixture
def api_client():
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(test_engine)

    TestSession = sessionmaker(
        bind=test_engine,
        autoflush=False,
        expire_on_commit=False,
    )

    def override_db():
        db = TestSession()
        try:
            yield db
        finally:
            db.close()

    previous_auth_disabled = getattr(
        app.state, "auth_disabled", False
    )
    app.dependency_overrides[get_db] = override_db
    app.state.auth_disabled = True

    try:
        with TestClient(app) as client:
            yield client, TestSession
    finally:
        app.dependency_overrides.clear()
        app.state.auth_disabled = previous_auth_disabled
        test_engine.dispose()


def test_url_event_is_persisted_with_assessment(api_client):
    client, TestSession = api_client

    response = client.post(
        "/api/member3/events",
        json={
            "client_event_id": "url-event-001",
            "event_type": "url_check",
            "account_id": "account-001",
            "url": "http://192.0.2.10/login",
        },
    )

    assert response.status_code == 200
    body = response.json()

    assert body["event"]["client_event_id"] == "url-event-001"
    assert body["event"]["event_type"] == "url_check"
    assert body["assessment"]["assessment_status"] == "complete"
    assert body["assessment"]["overall_score"] is not None
    assert "phishing_url" in body["assessment"]["detector_results"]

    with TestSession() as db:
        assert db.scalar(
            select(func.count()).select_from(SecurityEvent)
        ) == 1
        assert db.scalar(
            select(func.count()).select_from(SecurityAssessment)
        ) == 1


def test_duplicate_event_id_returns_original_assessment(api_client):
    client, TestSession = api_client

    payload = {
        "client_event_id": "duplicate-event-001",
        "event_type": "url_check",
        "account_id": "account-002",
        "url": "http://192.0.2.20/login",
    }

    first = client.post("/api/member3/events", json=payload)
    second = client.post("/api/member3/events", json=payload)

    assert first.status_code == 200
    assert second.status_code == 200

    first_body = first.json()
    second_body = second.json()

    assert first_body["event"]["id"] == second_body["event"]["id"]
    assert (
        first_body["assessment"]["id"]
        == second_body["assessment"]["id"]
    )

    with TestSession() as db:
        assert db.scalar(
            select(func.count()).select_from(SecurityEvent)
        ) == 1
        assert db.scalar(
            select(func.count()).select_from(SecurityAssessment)
        ) == 1


def test_missing_url_does_not_create_false_low_risk_assessment(api_client):
    client, _ = api_client

    response = client.post(
        "/api/member3/events",
        json={
            "client_event_id": "missing-url-001",
            "event_type": "url_check",
            "account_id": "account-003",
        },
    )

    assert response.status_code == 200
    assessment = response.json()["assessment"]

    assert assessment["assessment_status"] == "unavailable"
    assert assessment["overall_score"] is None
    assert assessment["risk_level"] == "unknown"
    assert "phishing" in assessment["coverage"]["unavailable_groups"]


def test_first_seen_device_is_not_automatically_suspicious(api_client):
    client, _ = api_client

    response = client.post(
        "/api/member3/events",
        json={
            "client_event_id": "first-device-001",
            "event_type": "device_change",
            "account_id": "account-004",
            "device": {
                "device_type": "Desktop",
                "os": "Windows 11",
                "browser": "Chrome",
                "screen_resolution": "1920x1080",
            },
        },
    )

    assert response.status_code == 200
    assessment = response.json()["assessment"]

    assert "device_fingerprinting" not in assessment["detector_results"]
    assert "device" in assessment["coverage"]["unavailable_groups"]
    assert assessment["overall_score"] is None


def test_incomplete_device_information_is_not_scored(api_client):
    client, _ = api_client

    response = client.post(
        "/api/member3/events",
        json={
            "client_event_id": "incomplete-device-001",
            "event_type": "device_change",
            "account_id": "account-005",
            "new_device": True,
            "device": {
                "device_type": "Desktop",
                "os": "Windows 11",
                "browser": "Unknown",
                "screen_resolution": "1920x1080",
            },
        },
    )

    assert response.status_code == 200
    assessment = response.json()["assessment"]

    assert "device_fingerprinting" not in assessment["detector_results"]
    assert assessment["overall_score"] is None


def test_explicit_new_device_with_complete_details_is_assessed(api_client):
    client, _ = api_client

    response = client.post(
        "/api/member3/events",
        json={
            "client_event_id": "new-device-001",
            "event_type": "device_change",
            "account_id": "account-006",
            "new_device": True,
            "device": {
                "device_type": "Mobile",
                "os": "Android 15",
                "browser": "Chrome",
                "screen_resolution": "1080x2400",
            },
        },
    )

    assert response.status_code == 200
    assessment = response.json()["assessment"]

    assert "device_fingerprinting" in assessment["detector_results"]
    assert assessment["overall_score"] is not None
    assert "device" in assessment["coverage"]["available_groups"]


@pytest.mark.parametrize(
    "extra_field",
    ["previous_transactions", "known_devices"],
)
def test_client_cannot_supply_trusted_security_history(
    api_client, extra_field
):
    client, _ = api_client

    payload = {
        "client_event_id": "untrusted-history-001",
        "event_type": "login",
        "account_id": "account-007",
        extra_field: [],
    }

    response = client.post("/api/member3/events", json=payload)

    assert response.status_code == 422


def test_invalid_related_transaction_reference_is_rejected(api_client):
    client, _ = api_client

    response = client.post(
        "/api/member3/events",
        json={
            "client_event_id": "invalid-link-001",
            "event_type": "transaction_security",
            "account_id": "account-008",
            "amount": 2500,
            "merchant": "Example Store",
            "related_transaction_ref": "transaction-does-not-exist",
        },
    )

    assert response.status_code == 404


def test_valid_related_transaction_is_linked(api_client):
    client, TestSession = api_client

    with TestSession() as db:
        transaction = Transaction(
            transaction_id="existing-transaction-001",
            transaction_type="TRANSFER",
            amount=2500,
        )
        db.add(transaction)
        db.commit()
        db.refresh(transaction)
        expected_transaction_id = transaction.id

    response = client.post(
        "/api/member3/events",
        json={
            "client_event_id": "valid-link-001",
            "event_type": "transaction_security",
            "account_id": "account-009",
            "amount": 2500,
            "merchant": "Example Store",
            "related_transaction_ref": "existing-transaction-001",
        },
    )

    assert response.status_code == 200
    assert (
        response.json()["assessment"]["transaction_id"]
        == expected_transaction_id
    )


def test_event_history_and_assessment_retrieval(api_client):
    client, _ = api_client

    created = client.post(
        "/api/member3/events",
        json={
            "client_event_id": "retrieval-event-001",
            "event_type": "url_check",
            "account_id": "account-010",
            "url": "https://example.com",
        },
    )

    assert created.status_code == 200
    body = created.json()
    assessment_id = body["assessment"]["id"]

    history = client.get(
        "/api/member3/events",
        params={"account_id": "account-010"},
    )

    assert history.status_code == 200
    assert history.json()["count"] == 1
    assert (
        history.json()["events"][0]["event"]["client_event_id"]
        == "retrieval-event-001"
    )

    retrieved = client.get(
        f"/api/member3/assessments/{assessment_id}"
    )

    assert retrieved.status_code == 200
    assert retrieved.json()["assessment"]["id"] == assessment_id

    missing = client.get("/api/member3/assessments/999999")
    assert missing.status_code == 404



def test_account_history_excludes_future_events(api_client):
    _, TestSession = api_client

    now = datetime.now(timezone.utc)

    with TestSession() as db:
        earlier = SecurityEvent(
            client_event_id="history-earlier-001",
            event_type="url_check",
            account_id="chronology-account",
            occurred_at=now - timedelta(hours=1),
            payload={"url": "https://earlier.example"},
        )
        future = SecurityEvent(
            client_event_id="history-future-001",
            event_type="url_check",
            account_id="chronology-account",
            occurred_at=now + timedelta(hours=1),
            payload={"url": "https://future.example"},
        )

        db.add_all([earlier, future])
        db.commit()

        history = _load_account_history(
            db,
            "chronology-account",
            now,
        )

        returned_ids = {
            event.client_event_id for event in history
        }

        assert "history-earlier-001" in returned_ids
        assert "history-future-001" not in returned_ids


def test_security_event_timestamp_is_normalized_to_utc():
    event = SecurityEventCreate(
        client_event_id="utc-normalization-001",
        event_type="url_check",
        occurred_at="2026-11-28T15:00:00+05:30",
    )

    assert event.occurred_at is not None
    assert event.occurred_at.utcoffset() == timedelta(0)
    assert event.occurred_at.hour == 9
    assert event.occurred_at.minute == 30


def test_naive_security_event_timestamp_is_treated_as_utc():
    event = SecurityEventCreate(
        client_event_id="naive-timestamp-001",
        event_type="url_check",
        occurred_at="2026-11-28T09:30:00",
    )

    assert event.occurred_at is not None
    assert event.occurred_at.utcoffset() == timedelta(0)
    assert event.occurred_at.hour == 9
    assert event.occurred_at.minute == 30
