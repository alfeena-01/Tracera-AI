import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session

from app.database.connection import Base
from app.database.models import Transaction
from app.services.account_behavior import (
    analyze_sender_behavior,
    analyze_sender_behavior_batch,
)


@pytest.fixture
def db():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session
    engine.dispose()


def _transaction(transaction_id, sender, amount):
    return Transaction(
        transaction_id=transaction_id,
        transaction_type="PAYMENT",
        amount=amount,
        name_orig=sender,
    )


def test_batch_sender_history_matches_exact_single_transaction_cutoffs(db):
    db.add_all(
        _transaction(f"prior-{index}", "sender-a", 10.0)
        for index in range(5)
    )
    db.add_all(
        _transaction(f"short-history-{index}", "sender-c", 10.0)
        for index in range(4)
    )
    db.flush()

    first = _transaction("batch-first", "sender-a", 1000.0)
    db.add(first)
    db.flush()
    db.add(_transaction("between-batch-rows", "sender-a", 100.0))
    db.flush()
    second = _transaction("batch-second", "sender-a", 50.0)

    old_history = [
        _transaction(f"old-{index}", "sender-b", 1000.0)
        for index in range(1001)
    ]
    recent_history = [
        _transaction(f"recent-{index}", "sender-b", 10.0)
        for index in range(1000)
    ]
    db.add_all([*old_history, *recent_history])
    db.flush()
    capped = _transaction("batch-capped", "sender-b", 50.0)
    missing_sender = _transaction("batch-no-sender", None, 50.0)
    insufficient = _transaction("batch-insufficient", "sender-c", 50.0)
    db.add_all([second, capped, missing_sender, insufficient])
    db.flush()

    transactions = [first, second, capped, missing_sender, insufficient]
    query_statements = []

    def record_query(_connection, _cursor, statement, _parameters, _context, _executemany):
        query_statements.append(statement)

    event.listen(db.get_bind(), "before_cursor_execute", record_query)
    try:
        batch_results = analyze_sender_behavior_batch(db, transactions)
    finally:
        event.remove(db.get_bind(), "before_cursor_execute", record_query)
    single_results = {
        transaction.id: analyze_sender_behavior(
            db,
            transaction.name_orig,
            float(transaction.amount),
            current_transaction_pk=transaction.id,
        )
        for transaction in transactions
    }

    assert batch_results == single_results
    assert len(query_statements) == 1
    assert batch_results[first.id]["history_count"] == 5
    assert batch_results[second.id]["history_count"] == 7
    assert batch_results[second.id]["current_to_median_ratio"] == 5.0
    assert batch_results[capped.id]["history_count"] == 1000
    assert batch_results[capped.id]["median_amount"] == 10.0
    assert batch_results[capped.id]["current_to_median_ratio"] == 5.0
    assert batch_results[missing_sender.id]["status"] == "unavailable"
    assert batch_results[insufficient.id]["status"] == "insufficient_history"
    assert batch_results[insufficient.id]["history_count"] == 4
