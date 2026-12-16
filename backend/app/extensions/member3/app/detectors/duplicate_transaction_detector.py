
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation


DEFAULT_DUPLICATE_WINDOW_SECONDS = 120


def _normalize_text(value):
    """Normalize text for reliable comparisons."""
    if value is None:
        return ""

    return " ".join(str(value).split()).casefold()


def _normalize_amount(value):
    """Convert numeric amounts to Decimal for safe comparison."""
    try:
        return Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return None


def _parse_timestamp(value):
    """
    Parse ISO 8601 or common datetime strings.

    Naive timestamps are treated as UTC because the event
    service stores and compares timestamps in UTC.
    """
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, str):
        cleaned = value.strip()

        if not cleaned:
            return None

        if cleaned.endswith("Z"):
            cleaned = cleaned[:-1] + "+00:00"

        try:
            parsed = datetime.fromisoformat(cleaned)
        except ValueError:
            return None
    else:
        return None

    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)

    return parsed.astimezone(timezone.utc)


def detect_duplicate_transaction(
    transaction,
    previous_transactions,
    window_seconds=DEFAULT_DUPLICATE_WINDOW_SECONDS,
):
    """
    Detect potential duplicate payments within a time window.

    A match requires the same account, amount and merchant,
    with timestamps within the configured time window.

    This identifies potential duplicates, not confirmed fraud.
    """
    if window_seconds < 0:
        raise ValueError("window_seconds cannot be negative.")

    current_account = _normalize_text(
        transaction.get("account_id")
    )
    current_amount = _normalize_amount(
        transaction.get("amount")
    )
    current_merchant = _normalize_text(
        transaction.get("merchant")
    )
    current_timestamp = _parse_timestamp(
        transaction.get("timestamp")
    )

    if not all((
        current_account,
        current_amount is not None,
        current_merchant,
        current_timestamp is not None,
    )):
        return {
            "is_duplicate": False,
            "status": "Unable to Compare",
            "reasons": [
                "Required transaction fields or a valid timestamp are missing."
            ],
        }

    matching_transaction = None
    smallest_time_difference = None

    for previous in previous_transactions:
        previous_account = _normalize_text(
            previous.get("account_id")
        )
        previous_amount = _normalize_amount(
            previous.get("amount")
        )
        previous_merchant = _normalize_text(
            previous.get("merchant")
        )
        previous_timestamp = _parse_timestamp(
            previous.get("timestamp")
        )

        if previous_timestamp is None:
            continue

        same_transaction_details = (
            current_account == previous_account
            and current_amount == previous_amount
            and current_merchant == previous_merchant
        )

        if not same_transaction_details:
            continue

        time_difference = abs(
            (current_timestamp - previous_timestamp).total_seconds()
        )

        if time_difference <= window_seconds:
            if (
                smallest_time_difference is None
                or time_difference < smallest_time_difference
            ):
                smallest_time_difference = time_difference
                matching_transaction = previous

    if matching_transaction is not None:
        return {
            "is_duplicate": True,
            "status": "Potential Duplicate",
            "reasons": [
                "Potential duplicate payment: matching account, amount "
                "and merchant within the configured time window."
            ],
            "time_difference_seconds": round(
                smallest_time_difference, 2
            ),
            "window_seconds": window_seconds,
        }

    return {
        "is_duplicate": False,
        "status": "Unique",
        "reasons": [],
        "window_seconds": window_seconds,
    }


if __name__ == "__main__":
    current_transaction = {
        "account_id": "ACC001",
        "amount": 5000,
        "merchant": "ABC Store",
        "timestamp": "2026-11-26T10:30:05+00:00",
    }

    previous_transactions = [
        {
            "account_id": "ACC001",
            "amount": 5000,
            "merchant": "ABC Store",
            "timestamp": "2026-11-26T10:30:00+00:00",
        }
    ]

    result = detect_duplicate_transaction(
        current_transaction,
        previous_transactions,
    )

    print("\n===== DUPLICATE TRANSACTION ANALYSIS =====")
    print("Duplicate:", result["is_duplicate"])
    print("Status:", result["status"])
    print("Reasons:", result["reasons"])
