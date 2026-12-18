import hashlib

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database.models import Transaction


def find_owned_transactions(
    db: Session,
    user_id: int | None,
    external_ids: set[str],
) -> dict[str, Transaction]:
    if not external_ids:
        return {}
    rows = db.scalars(
        select(Transaction).where(
            Transaction.user_id == user_id,
            func.coalesce(
                Transaction.external_transaction_id,
                Transaction.transaction_id,
            ).in_(external_ids),
        )
    ).all()
    return {transaction.public_transaction_id: transaction for transaction in rows}


def storage_transaction_ids(
    db: Session,
    user_id: int | None,
    external_ids: set[str],
) -> dict[str, str]:
    if not external_ids:
        return {}
    existing_ids = set(
        db.scalars(
            select(Transaction.transaction_id).where(
                Transaction.transaction_id.in_(external_ids)
            )
        ).all()
    )
    owner_key = str(user_id) if user_id is not None else "legacy"
    result = {}
    for external_id in external_ids:
        if external_id not in existing_ids:
            result[external_id] = external_id
        else:
            digest = hashlib.sha256(
                f"{owner_key}\0{external_id}".encode()
            ).hexdigest()
            result[external_id] = f"tenant-{owner_key}-{digest}"
    candidates = set(result.values())
    existing_candidates = set(
        db.scalars(
            select(Transaction.transaction_id).where(
                Transaction.transaction_id.in_(candidates)
            )
        ).all()
    )
    for external_id, candidate in result.items():
        if candidate not in existing_candidates or candidate == external_id:
            continue
        digest = hashlib.sha256(f"{owner_key}\0{external_id}".encode()).hexdigest()
        suffix = 0
        while True:
            suffix += 1
            candidate = f"tenant-{owner_key}-{digest}-{suffix}"
            if candidate not in existing_candidates:
                break
        result[external_id] = candidate
        existing_candidates.add(candidate)
    return result
