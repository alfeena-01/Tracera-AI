from statistics import median

from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session

from app.database.models import Transaction, dataset_upload_transactions

MINIMUM_ACCOUNT_HISTORY = 5
MAXIMUM_BEHAVIOR_SAMPLE = 1000
HIGH_AMOUNT_MULTIPLE = 5.0


def analyze_sender_behavior(
    db: Session,
    account_id: str | None,
    amount: float,
    current_transaction_pk: int | None = None,
    user_id: int | None = None,
) -> dict:
    if not account_id:
        return {
            "status": "unavailable",
            "history_count": 0,
            "median_amount": None,
            "current_to_median_ratio": None,
            "findings": [],
        }

    query = select(Transaction).where(
        Transaction.name_orig == account_id,
        Transaction.user_id == user_id,
    )
    if current_transaction_pk is not None:
        query = query.where(Transaction.id < current_transaction_pk)
    history = db.scalars(
        query.order_by(Transaction.id.desc()).limit(MAXIMUM_BEHAVIOR_SAMPLE)
    ).all()
    return _analyze_sender_amounts(
        [float(item.amount) for item in history],
        amount,
    )


def analyze_sender_behavior_batch(
    db: Session,
    transactions: list[Transaction],
) -> dict[int, dict]:
    """Analyze batch senders with each transaction's exact prior-history cutoff."""
    history_by_transaction = {transaction.id: [] for transaction in transactions}
    targets = [
        transaction
        for transaction in transactions
        if transaction.name_orig is not None
    ]

    if targets:
        target_transactions = (
            select(
                Transaction.id.label("target_id"),
                Transaction.name_orig.label("sender_id"),
                Transaction.user_id.label("user_id"),
            )
            .where(Transaction.id.in_([item.id for item in targets]))
            .subquery()
        )
        ranked_history = (
            select(
                target_transactions.c.target_id,
                Transaction.amount.label("history_amount"),
                func.row_number()
                .over(
                    partition_by=target_transactions.c.target_id,
                    order_by=Transaction.id.desc(),
                )
                .label("history_rank"),
            )
            .join(
                Transaction,
                and_(
                    Transaction.name_orig == target_transactions.c.sender_id,
                    Transaction.id < target_transactions.c.target_id,
                    Transaction.user_id.is_not_distinct_from(
                        target_transactions.c.user_id
                    ),
                ),
            )
            .subquery()
        )
        rows = db.execute(
            select(
                ranked_history.c.target_id,
                ranked_history.c.history_amount,
            )
            .where(ranked_history.c.history_rank <= MAXIMUM_BEHAVIOR_SAMPLE)
            .order_by(
                ranked_history.c.target_id,
                ranked_history.c.history_rank,
            )
        )
        for target_id, history_amount in rows:
            history_by_transaction[target_id].append(float(history_amount))

    return {
        transaction.id: (
            {
                "status": "unavailable",
                "history_count": 0,
                "median_amount": None,
                "current_to_median_ratio": None,
                "findings": [],
            }
            if not transaction.name_orig
            else _analyze_sender_amounts(
                history_by_transaction[transaction.id],
                float(transaction.amount),
            )
        )
        for transaction in transactions
    }


def _analyze_sender_amounts(history_amounts: list[float], amount: float) -> dict:
    if len(history_amounts) < MINIMUM_ACCOUNT_HISTORY:
        return {
            "status": "insufficient_history",
            "history_count": len(history_amounts),
            "median_amount": None,
            "current_to_median_ratio": None,
            "findings": [],
        }

    typical_amount = float(median(history_amounts))
    ratio = amount / typical_amount if typical_amount > 0 else None
    findings = []
    if ratio is not None and ratio >= HIGH_AMOUNT_MULTIPLE:
        findings.append(
            f"Outgoing amount is {ratio:.1f} times the sender's median "
            f"across {len(history_amounts)} prior transactions."
        )

    return {
        "status": "available",
        "history_count": len(history_amounts),
        "median_amount": round(typical_amount, 2),
        "current_to_median_ratio": round(ratio, 2) if ratio is not None else None,
        "findings": findings,
    }


def summarize_account_behavior(
    db: Session,
    account_id: str,
    user_id: int | None = None,
    upload_id: int | None = None,
) -> dict:
    scope = [Transaction.user_id == user_id]
    if upload_id is not None:
        scope.append(
            Transaction.id.in_(
                select(dataset_upload_transactions.c.transaction_id).where(
                    dataset_upload_transactions.c.dataset_upload_id == upload_id
                )
            )
        )
    outgoing_count, outgoing_total, outgoing_average, outgoing_minimum, outgoing_maximum = (
        db.execute(
            select(
                func.count(Transaction.id),
                func.coalesce(func.sum(Transaction.amount), 0.0),
                func.avg(Transaction.amount),
                func.min(Transaction.amount),
                func.max(Transaction.amount),
            ).where(
                Transaction.name_orig == account_id,
                *scope,
            )
        ).one()
    )
    incoming_count, incoming_total = db.execute(
        select(
            func.count(Transaction.id),
            func.coalesce(func.sum(Transaction.amount), 0.0),
        ).where(
            Transaction.name_dest == account_id,
            *scope,
        )
    ).one()
    types = db.execute(
        select(Transaction.transaction_type, func.count(Transaction.id))
        .where(
            Transaction.name_orig == account_id,
            *scope,
        )
        .group_by(Transaction.transaction_type)
        .order_by(func.count(Transaction.id).desc())
    ).all()
    recent = db.scalars(
        select(Transaction)
        .where(
            ((Transaction.name_orig == account_id) | (Transaction.name_dest == account_id)),
            *scope,
        )
        .order_by(Transaction.id.desc())
        .limit(20)
    ).all()

    return {
        "account_id": account_id,
        "history_status": "available" if outgoing_count or incoming_count else "no_history",
        "outgoing": {
            "transaction_count": outgoing_count,
            "total_amount": round(float(outgoing_total), 2),
            "average_amount": round(float(outgoing_average), 2) if outgoing_average is not None else None,
            "minimum_amount": float(outgoing_minimum) if outgoing_minimum is not None else None,
            "maximum_amount": float(outgoing_maximum) if outgoing_maximum is not None else None,
            "common_types": [
                {"transaction_type": transaction_type, "count": count}
                for transaction_type, count in types
            ],
        },
        "incoming": {
            "transaction_count": incoming_count,
            "total_amount": round(float(incoming_total), 2),
        },
        "recent_transactions": [
            {
                "transaction_id": item.public_transaction_id,
                "direction": "outgoing" if item.name_orig == account_id else "incoming",
                "amount": float(item.amount),
                "transaction_type": item.transaction_type,
                "created_at": item.created_at,
            }
            for item in recent
        ],
    }
