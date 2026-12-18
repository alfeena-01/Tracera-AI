from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.database.models import (
    Alert,
    DatasetUpload,
    RiskAssessment,
    Transaction,
    dataset_upload_transactions,
)
from app.services.auth_security import identity_user_id, require_roles

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/metrics")
def dashboard_metrics(
    upload_id: int | None = None,
    db: Session = Depends(get_db),
    _identity: dict = Depends(require_roles("admin", "analyst", "investigator")),
):
    user_id = identity_user_id(_identity)
    if upload_id is None:
        active_upload = db.scalar(
            select(DatasetUpload)
            .where(DatasetUpload.user_id == user_id, DatasetUpload.included_count > 0)
            .order_by(DatasetUpload.uploaded_at.desc(), DatasetUpload.id.desc())
            .limit(1)
        )
        if active_upload is None:
            active_upload = db.scalar(
                select(DatasetUpload)
                .where(DatasetUpload.user_id == user_id)
                .order_by(DatasetUpload.uploaded_at.desc(), DatasetUpload.id.desc())
            )
    else:
        active_upload = db.scalar(
            select(DatasetUpload).where(
                DatasetUpload.id == upload_id,
                DatasetUpload.user_id == user_id,
            )
        )
        if active_upload is None:
            raise HTTPException(status_code=404, detail="CSV upload not found.")

    active_id = active_upload.id if active_upload else None
    scope = (
        [
            Transaction.user_id == user_id,
            Transaction.id.in_(
                select(dataset_upload_transactions.c.transaction_id).where(
                    dataset_upload_transactions.c.dataset_upload_id == active_id
                )
            ),
        ]
        if active_id is not None
        else [Transaction.id == -1]
    )

    total = db.scalar(select(func.count(Transaction.id)).where(*scope)) or 0
    amount = db.scalar(
        select(func.coalesce(func.sum(Transaction.amount), 0.0)).where(*scope)
    ) or 0.0
    labeled_transactions = db.scalar(
        select(func.count(Transaction.id)).where(Transaction.label_known.is_(True), *scope)
    ) or 0
    fraud = db.scalar(
        select(func.count(Transaction.id)).where(
            Transaction.label_known.is_(True),
            Transaction.is_fraud.is_(True),
            *scope,
        )
    ) or 0
    high_risk = db.scalar(
        select(func.count(RiskAssessment.id))
        .join(Transaction, RiskAssessment.transaction_id == Transaction.id)
        .where(RiskAssessment.risk_level.in_(("high", "critical")), *scope)
    ) or 0
    open_alerts = db.scalar(
        select(func.count(Alert.id))
        .join(Transaction, Alert.transaction_id == Transaction.id)
        .where(Alert.status == "open", *scope)
    ) or 0
    pending_assessments = db.scalar(
        select(func.count(Transaction.id))
        .outerjoin(RiskAssessment, RiskAssessment.transaction_id == Transaction.id)
        .where(*scope, RiskAssessment.id.is_(None))
    ) or 0
    activity = db.execute(
        select(Transaction.step, func.count(Transaction.id), func.sum(Transaction.amount))
        .where(Transaction.step.is_not(None), *scope)
        .group_by(Transaction.step)
        .order_by(Transaction.step.desc())
        .limit(14)
    ).all()
    distribution = db.execute(
        select(RiskAssessment.risk_level, func.count(RiskAssessment.id))
        .join(Transaction, RiskAssessment.transaction_id == Transaction.id)
        .where(*scope)
        .group_by(RiskAssessment.risk_level)
    ).all()
    return {
        "upload": ({
            "id": active_upload.id,
            "filename": active_upload.filename,
            "uploaded_at": active_upload.uploaded_at,
            "status": active_upload.status,
        } if active_upload else None),
        "total_transactions": total,
        "total_amount": round(amount, 2),
        "fraud_transactions": fraud,
        "fraud_labeled_transactions": labeled_transactions,
        "fraud_rate": round(fraud / labeled_transactions, 6) if labeled_transactions else 0.0,
        "high_risk_transactions": high_risk,
        "open_alerts": open_alerts,
        "pending_assessments": pending_assessments,
        "activity": [
            {"step": step, "count": count, "amount": round(total_amount or 0, 2)}
            for step, count, total_amount in reversed(activity)
        ],
        "risk_distribution": [
            {"risk_level": level, "count": count} for level, count in distribution
        ],
    }
