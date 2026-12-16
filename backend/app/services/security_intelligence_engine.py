from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models import (
    SecurityAssessment,
    SecurityEvent,
    Transaction,
)
from app.database.schemas import SecurityEventCreate

from app.extensions.member3.app.detectors.account_takeover_detector import (
    detect_account_takeover,
)
from app.extensions.member3.app.detectors.device_fingerprinting import (
    check_device,
    generate_device_fingerprint,
)
from app.extensions.member3.app.detectors.duplicate_transaction_detector import (
    detect_duplicate_transaction,
)
from app.extensions.member3.app.detectors.fraud_pattern_recognition import (
    detect_fraud_patterns,
)
from app.extensions.member3.app.detectors.phishing_url_detector import (
    detect_phishing_url,
)
from app.extensions.member3.app.detectors.suspicious_login_detector import (
    detect_suspicious_login,
)


ENGINE_VERSION = "tracera-security-events-v1"

GROUP_WEIGHTS = {
    "authentication": 0.35,
    "phishing": 0.25,
    "device": 0.20,
    "transaction": 0.20,
}


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _complete_device(device: dict | None) -> bool:
    if not device:
        return False

    required = ("device_type", "os", "browser", "screen_resolution")
    for field in required:
        value = device.get(field)
        if not isinstance(value, str) or not value.strip():
            return False
        if value.strip().lower() == "unknown":
            return False

    return True


def _event_payload(event: SecurityEventCreate) -> dict:
    # Pydantic JSON mode converts datetime values into JSON-safe strings.
    # Client-supplied history is not part of this schema.
    return event.model_dump(
        mode="json",
        exclude_none=True,
        exclude={"client_event_id", "event_type", "account_id",
                 "related_transaction_ref", "occurred_at"},
    )


def _load_account_history(
    db: Session,
    account_id: str | None,
    occurred_at: datetime,
) -> list[SecurityEvent]:
    if not account_id:
        return []

    statement = (
        select(SecurityEvent)
        .where(
            SecurityEvent.account_id == account_id,
            SecurityEvent.occurred_at <= _as_utc(occurred_at),
        )
        .order_by(SecurityEvent.occurred_at.desc())
        .limit(100)
    )
    return list(db.scalars(statement).all())


def _risk_level(score: int) -> str:
    if score >= 70:
        return "high"
    if score >= 40:
        return "medium"
    return "low"


def _recommended_action(
    risk_level: str,
    assessment_status: str,
) -> str:
    if assessment_status == "unavailable":
        return "Collect additional security evidence before assessing risk."
    if risk_level == "high":
        return "Escalate for immediate security review and verify the activity."
    if risk_level == "medium":
        return "Request additional verification and review the supporting evidence."
    if assessment_status == "partial":
        return "Continue monitoring; this is a partial assessment with limited evidence."
    return "Continue normal monitoring; this rule-based assessment is not a guarantee of safety."


def _build_assessment(
    event: SecurityEventCreate,
    history: list[SecurityEvent],
    occurred_at: datetime,
) -> dict:
    payload = _event_payload(event)
    occurred_at = _as_utc(occurred_at)

    detector_results: dict = {}
    evidence: list[str] = []
    unavailable: dict[str, str] = {}
    group_scores: dict[str, float] = {}

    # 1. Authentication signals. The two detectors overlap, so their
    # scores are grouped using the maximum rather than added together.
    if event.event_type == "login":
        auth_signals_present = any(
            value is not None
            for value in (
                event.failed_login_attempts,
                event.password_reset_attempts,
                event.new_device,
                event.unusual_time,
                event.unusual_location,
                event.profile_changed,
            )
        )

        if auth_signals_present:
            takeover = detect_account_takeover(
                failed_login_attempts=event.failed_login_attempts or 0,
                new_device=event.new_device is True,
                password_reset_attempts=event.password_reset_attempts or 0,
                profile_changed=event.profile_changed is True,
                unusual_location=event.unusual_location is True,
            )
            login = detect_suspicious_login(
                new_device=event.new_device is True,
                unusual_time=event.unusual_time is True,
                unusual_location=event.unusual_location is True,
                failed_attempts=event.failed_login_attempts or 0,
            )

            detector_results["account_takeover"] = takeover
            detector_results["suspicious_login"] = login

            group_scores["authentication"] = max(
                takeover["risk_score"],
                login["risk_score"],
            )
            evidence.extend(takeover.get("reasons", []))
            evidence.extend(login.get("reasons", []))
        else:
            unavailable["authentication"] = (
                "No authentication risk signals were supplied."
            )
    else:
        unavailable["authentication"] = (
            "Authentication detectors apply to login events."
        )

    # 2. URL analysis. Only assess a URL when one was actually supplied
    # for a URL-check event.
    if event.event_type == "url_check" and event.url:
        phishing = detect_phishing_url(event.url)
        detector_results["phishing_url"] = phishing
        group_scores["phishing"] = phishing["risk_score"]
        evidence.extend(phishing.get("reasons", []))
    else:
        unavailable["phishing"] = (
            "A URL-check event with an actual URL is required."
        )

    # 3. Device fingerprinting. Do not label the first observed device
    # as new unless the caller explicitly reports a device change.
    device_data = payload.get("device")
    if event.event_type == "device_change" and _complete_device(device_data):
        previous_fingerprints = []

        for previous_event in history:
            previous_device = (previous_event.payload or {}).get("device")
            if _complete_device(previous_device):
                previous_fingerprints.append(
                    generate_device_fingerprint(previous_device)
                )

        has_device_baseline = bool(previous_fingerprints)
        explicitly_new = event.new_device is True

        if has_device_baseline or explicitly_new:
            device_result = check_device(
                device_data,
                previous_fingerprints,
            )
            detector_results["device_fingerprinting"] = device_result
            group_scores["device"] = device_result["risk_score"]
            evidence.append(device_result["message"])
        else:
            unavailable["device"] = (
                "No previous device baseline exists; first-seen device "
                "is not automatically considered suspicious."
            )
    else:
        unavailable["device"] = (
            "A device-change event with complete device type, operating "
            "system, browser and screen resolution is required."
        )

    # 4. Transaction analysis. History is loaded from persisted events,
    # never from client-supplied previous_transactions.
    if event.event_type == "transaction_security":
        transaction_fields_present = (
            bool(event.account_id)
            and event.amount is not None
            and bool(event.merchant)
        )

        if transaction_fields_present:
            prior_transactions = []

            for previous_event in history:
                if previous_event.event_type != "transaction_security":
                    continue

                previous_payload = previous_event.payload or {}
                previous_amount = previous_payload.get("amount")
                previous_merchant = previous_payload.get("merchant")

                if previous_amount is None or not previous_merchant:
                    continue

                prior_transactions.append({
                    "account_id": previous_event.account_id,
                    "amount": previous_amount,
                    "merchant": previous_merchant,
                    "timestamp": _as_utc(previous_event.occurred_at).isoformat(),
                })

            current_transaction = {
                "account_id": event.account_id,
                "amount": event.amount,
                "merchant": event.merchant,
                "timestamp": occurred_at.isoformat(),
            }

            if prior_transactions:
                duplicate = detect_duplicate_transaction(
                    current_transaction,
                    prior_transactions,
                )
                detector_results["duplicate_transaction"] = duplicate

                duplicate_score = (
                    100 if duplicate.get("is_duplicate") else 0
                )
                if duplicate.get("reasons"):
                    evidence.extend(duplicate["reasons"])
            else:
                duplicate_score = None
                unavailable["duplicate_transaction"] = (
                    "No earlier transaction-security event exists for "
                    "this account."
                )

            transactions_for_pattern = prior_transactions + [{
                "amount": event.amount,
                "merchant": event.merchant,
            }]

            if len(transactions_for_pattern) >= 2:
                patterns = detect_fraud_patterns(
                    transactions_for_pattern
                )
                detector_results["fraud_patterns"] = patterns
                pattern_score = patterns["risk_score"]
                evidence.extend(patterns.get("patterns", []))
            else:
                pattern_score = None
                unavailable["fraud_patterns"] = (
                    "At least one previous transaction is required "
                    "for historical pattern analysis."
                )

            available_transaction_scores = [
                score
                for score in (duplicate_score, pattern_score)
                if score is not None
            ]

            if available_transaction_scores:
                group_scores["transaction"] = max(
                    available_transaction_scores
                )
        else:
            unavailable["transaction"] = (
                "Account ID, amount and merchant are required "
                "for transaction analysis."
            )
    else:
        unavailable["transaction"] = (
            "Transaction detectors apply to transaction-security events."
        )

    # 5. Normalize weights over eligible groups only.
    eligible_weight = sum(
        GROUP_WEIGHTS[group] for group in group_scores
    )

    if not group_scores or eligible_weight <= 0:
        overall_score = None
        risk_level = "unknown"
        assessment_status = "unavailable"
    else:
        weighted_score = sum(
            group_scores[group] * GROUP_WEIGHTS[group]
            for group in group_scores
        ) / eligible_weight

        overall_score = round(weighted_score)
        risk_level = _risk_level(overall_score)
        applicable_groups = {
            "login": {"authentication"},
            "url_check": {"phishing"},
            "device_change": {"device"},
            "transaction_security": {"transaction"},
        }

        required_groups = applicable_groups[event.event_type]
        missing_required_groups = required_groups.difference(group_scores)

        transaction_subanalysis_incomplete = (
            event.event_type == "transaction_security"
            and any(
                key in unavailable
                for key in (
                    "duplicate_transaction",
                    "fraud_patterns",
                )
            )
        )

        assessment_status = (
            "complete"
            if not missing_required_groups
            and not transaction_subanalysis_incomplete
            else "partial"
        )

    coverage = {
        "available_groups": list(group_scores.keys()),
        "unavailable_groups": unavailable,
        "group_weights": {
            group: GROUP_WEIGHTS[group]
            for group in group_scores
        },
        "history_events_considered": len(history),
        "historical_transaction_events": sum(
            1 for item in history
            if item.event_type == "transaction_security"
        ),
    }

    # Keep evidence unique while preserving its original order.
    evidence = list(dict.fromkeys(evidence))

    return {
        "assessment_status": assessment_status,
        "overall_score": overall_score,
        "risk_level": risk_level,
        "coverage": coverage,
        "detector_results": detector_results,
        "evidence": evidence,
        "recommended_action": _recommended_action(
            risk_level,
            assessment_status,
        ),
    }


def process_security_event(
    db: Session,
    event: SecurityEventCreate,
    source: str = "api",
) -> tuple[SecurityEvent, SecurityAssessment]:
    # Idempotency: a repeated client event ID returns the original result.
    existing_event = db.scalar(
        select(SecurityEvent).where(
            SecurityEvent.client_event_id == event.client_event_id
        )
    )

    if existing_event is not None:
        existing_assessment = db.scalar(
            select(SecurityAssessment).where(
                SecurityAssessment.security_event_id == existing_event.id
            )
        )
        if existing_assessment is None:
            raise RuntimeError(
                "An event with this ID exists but has no assessment."
            )
        return existing_event, existing_assessment

    linked_transaction_id = None
    if event.related_transaction_ref:
        linked_transaction = db.scalar(
            select(Transaction).where(
                Transaction.transaction_id == event.related_transaction_ref
            )
        )
        if linked_transaction is None:
            raise ValueError(
                "The supplied related_transaction_ref does not match "
                "an existing transaction."
            )
        linked_transaction_id = linked_transaction.id

    occurred_at = _as_utc(event.occurred_at or _utc_now())
    history = _load_account_history(
        db,
        event.account_id,
        occurred_at,
    )
    result = _build_assessment(event, history, occurred_at)

    new_event = SecurityEvent(
        client_event_id=event.client_event_id,
        event_type=event.event_type,
        account_id=event.account_id,
        related_transaction_ref=event.related_transaction_ref,
        occurred_at=occurred_at,
        source=source,
        payload=_event_payload(event),
    )

    try:
        db.add(new_event)
        db.flush()

        new_assessment = SecurityAssessment(
            security_event_id=new_event.id,
            transaction_id=linked_transaction_id,
            assessment_status=result["assessment_status"],
            overall_score=result["overall_score"],
            risk_level=result["risk_level"],
            coverage=result["coverage"],
            detector_results=result["detector_results"],
            evidence=result["evidence"],
            recommended_action=result["recommended_action"],
            engine_version=ENGINE_VERSION,
        )
        db.add(new_assessment)
        db.commit()
        db.refresh(new_event)
        db.refresh(new_assessment)
        return new_event, new_assessment
    except Exception:
        db.rollback()
        raise



