from types import SimpleNamespace

from app.services.risk_investigation_engine.risk_scoring import (
    calculate_transaction_risk,
)


def test_decimal_probability_is_scaled_to_the_0_to_100_score():
    result = calculate_transaction_risk(
        transaction_id="tx-decimal",
        fraud_probability=0.37,
    )

    assert result["risk_score"] == 37
    assert result["risk_components"]["fraud_probability"] == 0.37


def test_available_anomaly_score_contributes_to_the_weighted_score():
    fraud_only = calculate_transaction_risk(
        transaction_id="tx-fraud-only",
        fraud_probability=0.2,
    )
    combined = calculate_transaction_risk(
        transaction_id="tx-combined",
        fraud_probability=0.2,
        anomaly_score=0.8,
        anomaly_detected=True,
    )

    assert fraud_only["risk_score"] == 20
    assert combined["risk_score"] == 45
    assert "Unusual transaction pattern" in combined["reasons"]


def test_missing_components_are_excluded_and_listed():
    result = calculate_transaction_risk(
        transaction_id="tx-missing",
        fraud_probability=0.2,
        anomaly_score=None,
        behaviour_deviation=None,
        graph_risk=None,
    )

    assert result["risk_score"] == 20
    assert result["unavailable_components"] == [
        "anomaly_score",
        "behaviour_deviation",
        "graph_risk",
    ]
    assert result["risk_components"]["anomaly_score"] is None


def test_anomaly_explanation_respects_detector_flag():
    not_detected = calculate_transaction_risk(
        transaction_id="tx-not-detected",
        fraud_probability=0.2,
        anomaly_score=0.95,
        anomaly_detected=False,
    )
    detected = calculate_transaction_risk(
        transaction_id="tx-detected",
        fraud_probability=0.2,
        anomaly_score=0.1,
        anomaly_detected=True,
    )

    assert "Unusual transaction pattern" not in not_detected["reasons"]
    assert "Unusual transaction pattern" in detected["reasons"]


def test_api_aggregates_anomaly_and_exposes_unavailable_components(monkeypatch):
    import app.api.transactions as transactions_api

    monkeypatch.setattr(
        transactions_api,
        "assess_transaction",
        lambda _transaction: {
            "fraud_probability": 0.2,
            "overall_risk_score": 20.0,
            "risk_level": "low",
            "explanation": "Model signals.",
            "graph_risk": 0.0,
        },
    )
    monkeypatch.setattr(
        transactions_api,
        "_get_anomaly_model",
        lambda _db, _transaction_id, _user_id: object(),
    )
    monkeypatch.setattr(
        transactions_api,
        "detect_transaction_anomaly",
        lambda _record, _bundle: {
            "anomaly_score": 0.8,
            "anomaly_detected": True,
            "anomaly_reason": "Transaction pattern differs from the reference distribution",
        },
    )
    monkeypatch.setattr(
        transactions_api,
        "analyze_sender_behavior",
        lambda *_args, **_kwargs: {
            "status": "insufficient_history",
            "history_count": 0,
            "findings": [],
        },
    )

    result = transactions_api._assessment_result(
        object(),
        SimpleNamespace(
            id=3,
            transaction_id="tx-api",
            public_transaction_id="tx-api",
            user_id=None,
            step=None,
            transaction_type="TRANSFER",
            old_balance_org=None,
            new_balance_orig=None,
            old_balance_dest=None,
            new_balance_dest=None,
            name_orig=None,
            amount=10.0,
        ),
    )

    assert result["overall_risk_score"] == 45
    assert result["risk_level"] == "medium"
    assert result["fraud_probability"] == 0.2
    assert result["anomaly_score"] == 0.8
    assert result["anomaly_detected"] is True
    assert result["unavailable_components"] == [
        "behaviour_deviation",
        "graph_risk",
    ]


def test_api_excludes_unavailable_anomaly_signal(monkeypatch):
    import app.api.transactions as transactions_api

    monkeypatch.setattr(
        transactions_api,
        "assess_transaction",
        lambda _transaction: {
            "fraud_probability": 0.2,
            "overall_risk_score": 20.0,
            "risk_level": "low",
            "explanation": "Model signals.",
            "graph_risk": 0.0,
        },
    )
    monkeypatch.setattr(
        transactions_api,
        "_get_anomaly_model",
        lambda _db, _transaction_id, _user_id: None,
    )
    monkeypatch.setattr(
        transactions_api,
        "analyze_sender_behavior",
        lambda *_args, **_kwargs: {
            "status": "insufficient_history",
            "history_count": 0,
            "findings": [],
        },
    )

    result = transactions_api._assessment_result(
        object(),
        SimpleNamespace(
            id=3,
            transaction_id="tx-no-anomaly-model",
            public_transaction_id="tx-no-anomaly-model",
            user_id=None,
            step=None,
            transaction_type="TRANSFER",
            old_balance_org=None,
            new_balance_orig=None,
            old_balance_dest=None,
            new_balance_dest=None,
            name_orig=None,
            amount=10.0,
        ),
    )

    assert result["anomaly_score"] == 0.0
    assert result["anomaly_detected"] is None
    assert result["risk_components"]["anomaly_score"] is None
    assert result["overall_risk_score"] == 20
    assert result["risk_level"] == "low"
    assert "anomaly_score" in result["unavailable_components"]
