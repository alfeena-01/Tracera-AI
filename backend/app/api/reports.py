from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.database.models import InvestigationCase, InvestigationReport, RiskAssessment, Transaction
from app.database.schemas import ReportCreate, ReportRead
from app.services.auth_security import identity_user_id, require_roles

router = APIRouter(prefix="/reports", tags=["investigation reports"])


@router.get("/", response_model=list[ReportRead])
def list_reports(db: Session = Depends(get_db), _identity: dict = Depends(require_roles("admin", "analyst", "investigator"))):
    return db.scalars(
        select(InvestigationReport)
        .where(InvestigationReport.user_id == identity_user_id(_identity))
        .order_by(InvestigationReport.created_at.desc())
    ).all()


@router.get("/{report_id}", response_model=ReportRead)
def get_report(report_id: int, db: Session = Depends(get_db), _identity: dict = Depends(require_roles("admin", "analyst", "investigator"))):
    report = db.scalar(
        select(InvestigationReport).where(
            InvestigationReport.id == report_id,
            InvestigationReport.user_id == identity_user_id(_identity),
        )
    )
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found.")
    return report


@router.post("/", response_model=ReportRead, status_code=201)
def create_report(payload: ReportCreate, db: Session = Depends(get_db), _identity: dict = Depends(require_roles("admin", "analyst", "investigator"))):
    user_id = identity_user_id(_identity)
    case = (
        db.scalar(
            select(InvestigationCase).where(
                InvestigationCase.id == payload.case_id,
                InvestigationCase.user_id == user_id,
            )
        )
        if payload.case_id is not None
        else None
    )
    transaction = (
        db.scalar(
            select(Transaction).where(
                Transaction.id == payload.transaction_id,
                Transaction.user_id == user_id,
            )
        )
        if payload.transaction_id is not None
        else None
    )
    if payload.case_id is not None and case is None:
        raise HTTPException(status_code=404, detail="Case not found.")
    if payload.transaction_id is not None and transaction is None:
        raise HTTPException(status_code=404, detail="Transaction not found.")
    content = payload.content
    if not content:
        summary = [f"Investigation: {payload.title}"]
        if case:
            summary.extend([
                f"Case: {case.case_number} — {case.status} ({case.priority} priority)",
                f"Case description: {case.description or 'No description supplied.'}",
                f"Investigation notes: {case.notes or 'No notes recorded.'}",
            ])
        if transaction:
            risk = db.scalar(select(RiskAssessment).where(RiskAssessment.transaction_id == transaction.id))
            summary.extend([
                f"Transaction: {transaction.public_transaction_id}",
                f"Type and amount: {transaction.transaction_type} / {transaction.amount:.2f}",
                f"Ground-truth label: "
                f"{'fraud' if transaction.label_known and transaction.is_fraud else 'legitimate' if transaction.label_known else 'unknown'}",
                (
                    f"Model estimate: {risk.model_classification} "
                    f"({risk.fraud_probability:.1%} fraud probability; "
                    f"{risk.classification_threshold:.1%} threshold)"
                    if risk else "Model estimate: not yet performed."
                ),
                f"Risk assessment: {risk.risk_level} ({risk.overall_risk_score:.1f}/100)"
                if risk else "Risk assessment: not yet performed.",
            ])
        summary.append(
            "Decision-support disclaimer: Risk scores and security signals are investigation indicators, "
            "not proof that fraud or malicious activity occurred."
        )
        content = "\n\n".join(summary)
    report = InvestigationReport(
        user_id=user_id,
        case_id=payload.case_id,
        transaction_id=payload.transaction_id,
        title=payload.title,
        content=content,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report