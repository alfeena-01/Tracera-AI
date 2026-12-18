from __future__ import annotations

import os
import urllib.error
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.database.connection import get_db
from app.database.models import (
    DatasetUpload,
    RiskAssessment,
    Transaction,
    dataset_upload_transactions,
)
from app.services.auth_security import identity_user_id, require_roles
from app.services.chatbot_engine import (
    ChatRequest, ChatResponse, _general_topic_answer, _requested_ids,
    ask_ollama, local_answer,
)

router = APIRouter(prefix="/chat", tags=["Tracera AI Assistant"])
CHATBOT_PROVIDER = os.getenv("CHATBOT_PROVIDER", "rules").lower()

def _record_context(
    tx: Transaction,
    db: Session,
    user_id: int | None,
    upload_id: int | None,
) -> dict:
    risk = db.scalar(select(RiskAssessment).where(RiskAssessment.transaction_id == tx.id))
    related_query = select(Transaction).where(
        Transaction.user_id == user_id,
        or_(Transaction.name_orig == tx.name_orig, Transaction.name_dest == tx.name_orig,
            Transaction.name_orig == tx.name_dest, Transaction.name_dest == tx.name_dest),
    )
    if upload_id is None:
        related_query = related_query.where(Transaction.source != "csv")
    else:
        related_query = related_query.where(
            Transaction.id.in_(
                select(dataset_upload_transactions.c.transaction_id).where(
                    dataset_upload_transactions.c.dataset_upload_id == upload_id
                )
            )
        )
    related = db.scalars(related_query.limit(100)).all()
    connected = sorted({
        account for row in related for account in (row.name_orig, row.name_dest)
        if account and account not in {tx.name_orig, tx.name_dest}
    })
    context = {
        "transaction_id": tx.public_transaction_id, "transaction_type": tx.transaction_type,
        "amount": tx.amount, "sender_account": tx.name_orig, "receiver_account": tx.name_dest,
        "transaction_step": tx.step, "timestamp": tx.created_at.isoformat() if tx.created_at else None,
        "ground_truth_status": (
            "fraud" if tx.label_known and tx.is_fraud
            else "legitimate" if tx.label_known
            else "unknown"
        ),
        "evidence": (
            [f"Ground-truth dataset label is {'fraud' if tx.is_fraud else 'legitimate'}"]
            if tx.label_known
            else []
        ),
        "confirmed_evidence": [], "connected_accounts": connected,
    }
    if risk:
        context.update({
            "risk_score": risk.overall_risk_score, "risk_level": risk.risk_level,
            "fraud_probability": risk.fraud_probability, "anomaly_score": risk.anomaly_score,
            "model_classification": risk.model_classification,
            "classification_threshold": risk.classification_threshold,
            "anomaly_status": risk.anomaly_status,
            "behavior_status": risk.behavior_status,
            "behavior_findings": risk.behavior_findings,
            "graph_risk": risk.graph_risk, "reasons": risk.explanation,
            "recommended_action": risk.recommended_action,
        })
    return context


def _lookup_context(
    transaction_id: str,
    db: Session,
    user_id: int | None,
    upload_id: int | None,
) -> dict | None:
    query = (
        select(Transaction)
        .options(joinedload(Transaction.risk_assessment))
        .where(
            Transaction.user_id == user_id,
            func.coalesce(
                Transaction.external_transaction_id,
                Transaction.transaction_id,
            ) == transaction_id,
        )
    )
    if upload_id is None:
        query = query.where(Transaction.source != "csv")
    else:
        query = query.where(
            Transaction.id.in_(
                select(dataset_upload_transactions.c.transaction_id).where(
                    dataset_upload_transactions.c.dataset_upload_id == upload_id
                )
            )
        )
    tx = db.scalar(query)
    return _record_context(tx, db, user_id, upload_id) if tx is not None else None


@router.get("/health")
def chat_health():
    return {"status": "ok", "provider": CHATBOT_PROVIDER}

@router.post("", response_model=ChatResponse)
def chat(
    request: ChatRequest,
    db: Session = Depends(get_db),
    _identity: dict = Depends(require_roles("admin", "analyst", "investigator")),
):
    user_id = identity_user_id(_identity)
    upload_id = request.upload_id
    if upload_id is None:
        upload_id = db.scalar(
            select(DatasetUpload.id)
            .where(DatasetUpload.user_id == user_id)
            .order_by(DatasetUpload.uploaded_at.desc(), DatasetUpload.id.desc())
            .limit(1)
        )
    elif db.scalar(
        select(DatasetUpload.id).where(
            DatasetUpload.id == upload_id,
            DatasetUpload.user_id == user_id,
        )
    ) is None:
        raise HTTPException(status_code=404, detail="CSV upload not found.")

    context = request.transaction_context
    comparisons = request.comparison_context
    requested = _requested_ids(request.message)

    if requested:
        resolved = []
        for transaction_id in requested:
            record = _lookup_context(transaction_id, db, user_id, upload_id)
            if record is None:
                return ChatResponse(
                    reply=(
                        f"I couldn't find transaction {transaction_id} in the Tracera database. "
                        "Check the ID; I won't infer its scores or evidence."
                    ),
                    provider="database-lookup",
                    used_transaction_context=False,
                )
            resolved.append(record)
        context = resolved[0]
        if len(resolved) > 1:
            comparisons = resolved[:2]
    else:
        general_reply = _general_topic_answer(request.message)
        if general_reply:
            return ChatResponse(
                reply=general_reply,
                provider="local-knowledge",
                used_transaction_context=False,
            )

        context_id = context.get("transaction_id") if isinstance(context, dict) else None
        if isinstance(context_id, str) and context_id.strip():
            record = _lookup_context(context_id.strip(), db, user_id, upload_id)
            if record is None:
                return ChatResponse(
                    reply=(
                        f"I couldn't find transaction {context_id} in the Tracera database. "
                        "Check the ID; I won't infer its scores or evidence."
                    ),
                    provider="database-lookup",
                    used_transaction_context=False,
                )
            context = record
        else:
            context = None

    verified_comparisons = []
    for comparison in comparisons:
        comparison_id = comparison.get("transaction_id")
        if not isinstance(comparison_id, str) or not comparison_id.strip():
            continue
        record = _lookup_context(comparison_id.strip(), db, user_id, upload_id)
        if record is None:
            return ChatResponse(
                reply=(
                    f"I couldn't find transaction {comparison_id} in the Tracera database. "
                    "Check the ID; I won't infer its scores or evidence."
                ),
                provider="database-lookup",
                used_transaction_context=False,
            )
        verified_comparisons.append(record)
    comparisons = verified_comparisons

    if CHATBOT_PROVIDER == "ollama":
        try:
            reply = ask_ollama(request.message, request.history, context, comparisons)
            if reply:
                return ChatResponse(reply=reply, provider="ollama", used_transaction_context=bool(context or comparisons))
        except (urllib.error.URLError, TimeoutError, ValueError, KeyError):
            pass
    return ChatResponse(
        reply=local_answer(request.message, context, comparisons),
        provider="safe-fallback", used_transaction_context=bool(context or comparisons),
    )
