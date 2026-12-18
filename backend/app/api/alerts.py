from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.database.connection import get_db
from app.database.models import Alert, DatasetUpload, Transaction, dataset_upload_transactions
from app.services.auth_security import identity_user_id, require_roles

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.get("/")
def list_alerts(status: str | None = Query(default=None, pattern="^(open|acknowledged|resolved)$"),
                limit: int = Query(default=10, ge=1, le=100),
                upload_id: int | None = None,
                db: Session = Depends(get_db),
                _identity: dict = Depends(require_roles("admin", "analyst", "investigator"))):
    user_id = identity_user_id(_identity)
    query = select(Alert).join(Transaction, Alert.transaction_id == Transaction.id).options(
        joinedload(Alert.transaction).joinedload(Transaction.risk_assessment)
    ).where(Transaction.user_id == user_id).order_by(Alert.id.desc())
    if status:
        query = query.where(Alert.status == status)
    if upload_id is not None:
        if db.scalar(
            select(DatasetUpload.id).where(
                DatasetUpload.id == upload_id,
                DatasetUpload.user_id == user_id,
            )
        ) is None:
            raise HTTPException(status_code=404, detail="CSV upload not found.")
        query = query.join(
            dataset_upload_transactions,
            dataset_upload_transactions.c.transaction_id == Transaction.id,
        ).where(
            dataset_upload_transactions.c.dataset_upload_id == upload_id
        )
    query = query.limit(limit)
    return [{
        "id": alert.id,
        "transaction_id": alert.transaction_id,
        "transaction_ref": alert.transaction.public_transaction_id,
        "amount": alert.transaction.amount,
        "title": alert.title,
        "severity": alert.severity,
        "status": alert.status,
        "created_at": alert.created_at,
        "risk_level": (
            alert.transaction.risk_assessment.risk_level
            if alert.transaction.risk_assessment else None
        ),
        "fraud_probability": (
            alert.transaction.risk_assessment.fraud_probability
            if alert.transaction.risk_assessment else None
        ),
        "model_classification": (
            alert.transaction.risk_assessment.model_classification
            if alert.transaction.risk_assessment else None
        ),
        "explanation": (
            alert.transaction.risk_assessment.explanation
            if alert.transaction.risk_assessment else "Risk assessment unavailable."
        ),
    } for alert in db.scalars(query).unique().all()]


@router.patch("/{alert_id}")
def update_alert(alert_id: int, status: str, db: Session = Depends(get_db), _identity: dict = Depends(require_roles("admin", "analyst"))):
    if status not in {"open", "acknowledged", "resolved"}:
        raise HTTPException(status_code=422, detail="Status must be open, acknowledged, or resolved.")
    alert = db.scalar(
        select(Alert)
        .join(Transaction, Alert.transaction_id == Transaction.id)
        .where(
            Alert.id == alert_id,
            Transaction.user_id == identity_user_id(_identity),
        )
    )
    if alert is None:
        raise HTTPException(status_code=404, detail="Alert not found.")
    alert.status = status
    db.commit()
    return {"id": alert.id, "status": alert.status}