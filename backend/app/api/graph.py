from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from app.database.connection import get_db
from app.database.models import (
    DatasetUpload,
    RiskAssessment,
    Transaction,
    dataset_upload_transactions,
)
from app.services.account_behavior import summarize_account_behavior
from app.services.auth_security import identity_user_id, require_roles

router = APIRouter(prefix="/accounts", tags=["account network"])


@router.get("/{account_id}/behavior")
def account_behavior(
    account_id: str,
    upload_id: int | None = None,
    db: Session = Depends(get_db),
    _identity: dict = Depends(require_roles("admin", "analyst", "investigator")),
):
    """Return observed transaction history without treating a new account as suspicious."""
    user_id = identity_user_id(_identity)
    if upload_id is not None and db.scalar(
        select(DatasetUpload.id).where(
            DatasetUpload.id == upload_id,
            DatasetUpload.user_id == user_id,
        )
    ) is None:
        raise HTTPException(status_code=404, detail="CSV upload not found.")
    return summarize_account_behavior(db, account_id, user_id, upload_id)


@router.get("/{account_id}/network")
def account_network(
    account_id: str,
    depth: int = 1,
    upload_id: int | None = None,
    db: Session = Depends(get_db),
    _identity: dict = Depends(require_roles("admin", "analyst", "investigator")),
):
    """Explore direct (depth=1) or multi-hop (depth=2..3) account relationships."""
    user_id = identity_user_id(_identity)
    if upload_id is not None and db.scalar(
        select(DatasetUpload.id).where(
            DatasetUpload.id == upload_id,
            DatasetUpload.user_id == user_id,
        )
    ) is None:
        raise HTTPException(status_code=404, detail="CSV upload not found.")
    depth = max(1, min(int(depth), 3))
    visited = {account_id}
    frontier = {account_id}
    nodes: dict[str, dict] = {}
    edge_map: dict[str, dict] = {}
    truncated = False

    for level in range(1, depth + 1):
        if not frontier:
            break
        batch = db.scalars(
            select(Transaction)
            .options(joinedload(Transaction.risk_assessment))
            .where(
                Transaction.user_id == user_id,
                or_(Transaction.name_orig.in_(frontier), Transaction.name_dest.in_(frontier)),
                *(
                    [
                        Transaction.id.in_(
                            select(dataset_upload_transactions.c.transaction_id).where(
                                dataset_upload_transactions.c.dataset_upload_id == upload_id
                            )
                        )
                    ]
                    if upload_id is not None
                    else []
                ),
            )
            .order_by(Transaction.id.desc())
            .limit(500)
        ).unique().all()
        if len(batch) >= 500:
            truncated = True
        next_frontier: set[str] = set()
        for tx in batch:
            source, target = tx.name_orig, tx.name_dest
            if not source or not target:
                continue
            suspicious = bool(
                (tx.label_known and tx.is_fraud)
                or (tx.risk_assessment and tx.risk_assessment.overall_risk_score >= 70)
            )
            edge_key = f"{tx.transaction_id}:{source}:{target}"
            if edge_key in edge_map:
                edge_map[edge_key]["depth"] = min(edge_map[edge_key]["depth"], level)
                continue
            edge_map[edge_key] = {
                "transaction_id": tx.public_transaction_id, "from": source, "to": target,
                "amount": tx.amount, "suspicious": suspicious, "depth": level,
            }
            for account in (source, target):
                if account == account_id:
                    continue
                node = nodes.setdefault(account, {"account_id": account, "transaction_count": 0,
                                                  "total_amount": 0.0, "depth": level,
                                                  "suspicious_transactions": 0})
                node["transaction_count"] += 1
                node["total_amount"] += float(tx.amount or 0)
                node["suspicious_transactions"] += int(suspicious)
                node["depth"] = min(node["depth"], level)
                if account not in visited:
                    next_frontier.add(account)
        visited.update(frontier)
        frontier = next_frontier - visited

    edges = list(edge_map.values())
    return {
        "account_id": account_id,
        "depth": depth,
        "transaction_count": len(edges),
        "connected_accounts": [
            {**value, "total_amount": round(value["total_amount"], 2)}
            for value in sorted(nodes.values(), key=lambda row: (row["depth"], -row["transaction_count"]))
        ],
        "suspicious_connections": sum(edge["suspicious"] for edge in edges),
        "edges": edges,
        "truncated": truncated,
        "disclaimer": "A shared transaction path is a relationship signal, not proof of coordinated fraud.",
    }
