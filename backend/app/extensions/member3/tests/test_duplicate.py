
from app.extensions.member3.app.detectors.duplicate_transaction_detector import (
    detect_duplicate_transaction,
)


def make_transaction(
    account_id="ACC001",
    amount=5000,
    merchant="ABC Store",
    timestamp="2026-11-26T10:30:00+00:00",
):
    return {
        "account_id": account_id,
        "amount": amount,
        "merchant": merchant,
        "timestamp": timestamp,
    }


def test_exact_duplicate_transaction():
    current = make_transaction()
    previous = [current.copy()]

    result = detect_duplicate_transaction(current, previous)

    assert result["is_duplicate"] is True
    assert result["status"] == "Potential Duplicate"
    assert result["time_difference_seconds"] == 0


def test_duplicate_within_two_minutes():
    current = make_transaction(
        timestamp="2026-11-26T10:30:05+00:00"
    )

    previous = [
        make_transaction(
            timestamp="2026-11-26T10:30:00+00:00"
        )
    ]

    result = detect_duplicate_transaction(current, previous)

    assert result["is_duplicate"] is True
    assert result["time_difference_seconds"] == 5


def test_transaction_outside_duplicate_window():
    current = make_transaction(
        timestamp="2026-11-26T10:33:00+00:00"
    )

    previous = [
        make_transaction(
            timestamp="2026-11-26T10:30:00+00:00"
        )
    ]

    result = detect_duplicate_transaction(current, previous)

    assert result["is_duplicate"] is False
    assert result["status"] == "Unique"


def test_different_account_is_not_duplicate():
    current = make_transaction(account_id="ACC002")
    previous = [make_transaction(account_id="ACC001")]

    result = detect_duplicate_transaction(current, previous)

    assert result["is_duplicate"] is False


def test_different_merchant_is_not_duplicate():
    current = make_transaction(merchant="XYZ Store")
    previous = [make_transaction(merchant="ABC Store")]

    result = detect_duplicate_transaction(current, previous)

    assert result["is_duplicate"] is False


def test_merchant_comparison_ignores_case_and_spaces():
    current = make_transaction(merchant="  ABC STORE  ")
    previous = [make_transaction(merchant="abc store")]

    result = detect_duplicate_transaction(current, previous)

    assert result["is_duplicate"] is True


def test_invalid_timestamp_is_not_duplicate():
    current = make_transaction(timestamp="not-a-date")
    previous = [make_transaction()]

    result = detect_duplicate_transaction(current, previous)

    assert result["is_duplicate"] is False
    assert result["status"] == "Unable to Compare"


def test_naive_and_utc_timestamps_are_comparable():
    current = make_transaction(
        timestamp="2026-11-26 10:30:05"
    )

    previous = [
        make_transaction(
            timestamp="2026-11-26T10:30:00+00:00"
        )
    ]

    result = detect_duplicate_transaction(current, previous)

    assert result["is_duplicate"] is True
    assert result["time_difference_seconds"] == 5


def test_custom_duplicate_window():
    current = make_transaction(
        timestamp="2026-11-26T10:30:30+00:00"
    )

    previous = [make_transaction()]

    result = detect_duplicate_transaction(
        current,
        previous,
        window_seconds=20,
    )

    assert result["is_duplicate"] is False
