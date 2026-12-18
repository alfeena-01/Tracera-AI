import csv
import hashlib
import io
import math
from collections.abc import Iterator
from typing import BinaryIO

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import func, insert, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.connection import get_db
from app.database.models import Alert, DatasetUpload, RiskAssessment, Transaction
from app.services.auth_security import require_roles

router = APIRouter(prefix="/dataset", tags=["dataset"])

REQUIRED_COLUMNS = {"type", "amount", "nameorig", "namedest"}
MISSING_VALUES = {"", "na", "n/a", "nan", "null", "none", "missing"}
BATCH_SIZE = 500


def _optional_text(value: str | None) -> str | None:
    cleaned = (value or "").strip()
    return None if cleaned.lower() in MISSING_VALUES else cleaned


def _number(row: dict[str, str], key: str, row_number: int, integer: bool = False):
    value = (row.get(key) or "").strip()
    if value.lower() in MISSING_VALUES:
        return None if integer else 0.0
    try:
        parsed = float(value)
        if not math.isfinite(parsed) or parsed < 0 or (integer and not parsed.is_integer()):
            raise ValueError
        return int(parsed) if integer else parsed
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=f"Invalid {key} value at CSV row {row_number}.") from exc


def _fraud_label(row: dict[str, str], row_number: int) -> tuple[bool, bool]:
    value = (row.get("isfraud") or "").strip().lower()
    if value in MISSING_VALUES:
        return False, False
    if value in {"1", "true", "yes"}:
        return True, True
    if value in {"0", "false", "no"}:
        return False, True
    raise HTTPException(
        status_code=422,
        detail=f"Invalid isFraud label at CSV row {row_number}.",
    )


def _records(file: BinaryIO, upload_key: str, dataset_upload_id: int | None = None) -> Iterator[dict]:
    file.seek(0)
    text = io.TextIOWrapper(file, encoding="utf-8-sig", newline="")
    try:
        reader = csv.DictReader(text)
        if not reader.fieldnames:
            raise HTTPException(status_code=422, detail="CSV has no header row.")
        normalized = {name.strip().lower(): name for name in reader.fieldnames if name}
        missing = sorted(REQUIRED_COLUMNS - normalized.keys())
        if missing:
            raise HTTPException(status_code=422, detail=f"Missing required CSV columns: {', '.join(missing)}.")
        for row_number, source_row in enumerate(reader, start=2):
            row = {key: (source_row.get(original) or "").strip() for key, original in normalized.items()}
            source_id = _optional_text(row.get("transactionid")) or f"csv-{upload_key}-{row_number}"
            if len(source_id) > 128:
                raise HTTPException(status_code=422, detail=f"Transaction ID is too long at CSV row {row_number}.")
            transaction_type = (_optional_text(row.get("type")) or "UNKNOWN").upper()
            if len(transaction_type) > 32:
                raise HTTPException(status_code=422, detail=f"Transaction type is too long at CSV row {row_number}.")
            fraud_label, label_known = _fraud_label(row, row_number)
            yield {
                "transaction_id": source_id,
                "step": _number(row, "step", row_number, integer=True),
                "transaction_type": transaction_type,
                "amount": _number(row, "amount", row_number),
                "name_orig": _optional_text(row.get("nameorig")),
                "old_balance_org": _number(row, "oldbalanceorg", row_number),
                "new_balance_orig": _number(row, "newbalanceorig", row_number),
                "name_dest": _optional_text(row.get("namedest")),
                "old_balance_dest": _number(row, "oldbalancedest", row_number),
                "new_balance_dest": _number(row, "newbalancedest", row_number),
                "is_fraud": fraud_label,
                "label_known": label_known,
                "is_flagged_fraud": (row.get("isflaggedfraud") or "0").lower() in {"1", "true", "yes"},
                "dataset_upload_id": dataset_upload_id,
            }
    except UnicodeDecodeError as exc:
        raise HTTPException(status_code=422, detail="CSV must be UTF-8 encoded.") from exc
    except csv.Error as exc:
        raise HTTPException(status_code=422, detail="CSV contains malformed rows.") from exc
    finally:
        text.detach()


def _insert_batch(db: Session, rows: list[dict]) -> tuple[int, int]:
    batch_ids: set[str] = set()
    unique_rows = []
    duplicate_count = 0
    for row in rows:
        if row["transaction_id"] in batch_ids:
            duplicate_count += 1
        else:
            batch_ids.add(row["transaction_id"])
            unique_rows.append(row)
    existing = set(db.scalars(
        select(Transaction.transaction_id).where(Transaction.transaction_id.in_(batch_ids))
    ).all())
    new_rows = [row for row in unique_rows if row["transaction_id"] not in existing]
    duplicate_count += len(unique_rows) - len(new_rows)
    if new_rows:
        db.execute(insert(Transaction), new_rows)
    return len(new_rows), duplicate_count


def _find_duplicate_source_upload_id(
    db: Session,
    file: BinaryIO,
    upload_key: str,
) -> int | None:
    source_upload_ids: set[int] = set()
    unresolved_transaction = False
    transaction_ids: set[str] = set()

    def collect_sources(ids: set[str]) -> None:
        nonlocal unresolved_transaction
        if not ids:
            return
        rows = db.execute(
            select(Transaction.transaction_id, Transaction.dataset_upload_id).where(
                Transaction.transaction_id.in_(ids)
            )
        ).all()
        sources_by_transaction = {
            transaction_id: source_id
            for transaction_id, source_id in rows
        }
        if sources_by_transaction.keys() != ids:
            unresolved_transaction = True
        for source_id in sources_by_transaction.values():
            if source_id is None:
                unresolved_transaction = True
            else:
                source_upload_ids.add(source_id)

    for row in _records(file, upload_key):
        transaction_ids.add(row["transaction_id"])
        if len(transaction_ids) == BATCH_SIZE:
            collect_sources(transaction_ids)
            transaction_ids.clear()
    collect_sources(transaction_ids)

    if unresolved_transaction or len(source_upload_ids) != 1:
        return None

    source_upload = db.get(DatasetUpload, next(iter(source_upload_ids)))
    if source_upload is None or source_upload.status == "legacy" or not source_upload.inserted:
        return None
    return source_upload.id


def _duplicate_source_summary(
    upload_id: int | None,
    uploads_by_id: dict[int, DatasetUpload],
) -> dict[str, int | str] | None:
    if upload_id is None:
        return None
    upload = uploads_by_id.get(upload_id)
    if upload is None or upload.status == "legacy" or not upload.inserted:
        return None
    return {"id": upload.id, "filename": upload.filename}


@router.post("/upload")
def upload_dataset(file: UploadFile = File(...), db: Session = Depends(get_db), _identity: dict = Depends(require_roles("admin", "analyst"))):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=415, detail="Upload a .csv file.")
    file.file.seek(0, io.SEEK_END)
    file_size = file.file.tell()
    file.file.seek(0)
    if file_size > settings.max_upload_bytes:
        raise HTTPException(status_code=413, detail="CSV exceeds the configured upload limit.")
    upload_key = hashlib.file_digest(file.file, "sha256").hexdigest()[:16]
    validated_rows = sum(1 for _ in _records(file.file, upload_key))
    if not validated_rows:
        raise HTTPException(status_code=422, detail="CSV contains no transaction rows.")

    upload = DatasetUpload(
        filename=file.filename[:255],
        rows_validated=validated_rows,
        status="processing",
    )
    batch: list[dict] = []
    inserted = 0
    duplicate_count = 0
    try:
        db.add(upload)
        db.flush()
        for row in _records(file.file, upload_key, upload.id):
            batch.append(row)
            if len(batch) == BATCH_SIZE:
                added, duplicates = _insert_batch(db, batch)
                inserted += added
                duplicate_count += duplicates
                batch.clear()
        if batch:
            added, duplicates = _insert_batch(db, batch)
            inserted += added
            duplicate_count += duplicates

        upload.inserted = inserted
        upload.duplicates_skipped = duplicate_count
        upload.fraud_labels = db.scalar(
            select(func.count(Transaction.id)).where(
                Transaction.dataset_upload_id == upload.id,
                Transaction.label_known.is_(True),
                Transaction.is_fraud.is_(True),
            )
        ) or 0
        upload.status = "uploaded" if inserted else "duplicates_only"
        if upload.status == "duplicates_only":
            upload.duplicate_of_upload_id = _find_duplicate_source_upload_id(
                db, file.file, upload_key
            )
        db.commit()
    except (HTTPException, SQLAlchemyError):
        db.rollback()
        raise

    original_upload = (
        db.get(DatasetUpload, upload.duplicate_of_upload_id)
        if upload.duplicate_of_upload_id is not None
        else None
    )
    return {
        "upload_id": upload.id,
        "filename": upload.filename,
        "rows_validated": validated_rows,
        "inserted": inserted,
        "duplicates_skipped": duplicate_count,
        "fraud_labels": upload.fraud_labels,
        "status": upload.status,
        "duplicate_of_upload_id": (
            original_upload.id if original_upload is not None else None
        ),
        "duplicate_of_upload": (
            _duplicate_source_summary(
                original_upload.id,
                {original_upload.id: original_upload},
            )
            if original_upload is not None
            else None
        ),
        "missing_values_defaulted": True,
        "message": "Blank amounts and balances default to 0; blank account IDs are stored as null.",
    }


@router.get("/uploads")
def list_dataset_uploads(
    db: Session = Depends(get_db),
    _identity: dict = Depends(require_roles("admin", "analyst", "investigator")),
):
    uploads = db.scalars(
        select(DatasetUpload).order_by(DatasetUpload.uploaded_at.desc(), DatasetUpload.id.desc())
    ).all()
    uploads_by_id = {upload.id: upload for upload in uploads}
    results = []
    for upload in uploads:
        assessed = db.scalar(
            select(func.count(RiskAssessment.id))
            .join(Transaction, RiskAssessment.transaction_id == Transaction.id)
            .where(Transaction.dataset_upload_id == upload.id)
        ) or 0
        pending = max(upload.inserted - assessed, 0)
        total_amount = db.scalar(
            select(func.coalesce(func.sum(Transaction.amount), 0.0)).where(
                Transaction.dataset_upload_id == upload.id
            )
        ) or 0.0
        high_risk = db.scalar(
            select(func.count(RiskAssessment.id))
            .join(Transaction, RiskAssessment.transaction_id == Transaction.id)
            .where(
                Transaction.dataset_upload_id == upload.id,
                RiskAssessment.risk_level.in_(("high", "critical")),
            )
        ) or 0
        open_alerts = db.scalar(
            select(func.count(Alert.id))
            .join(Transaction, Alert.transaction_id == Transaction.id)
            .where(
                Transaction.dataset_upload_id == upload.id,
                Alert.status == "open",
            )
        ) or 0
        results.append({
            "id": upload.id,
            "filename": upload.filename,
            "uploaded_at": upload.uploaded_at,
            "rows_validated": upload.rows_validated,
            "inserted": upload.inserted,
            "duplicates_skipped": upload.duplicates_skipped,
            "fraud_labels": upload.fraud_labels,
            "duplicate_of_upload_id": (
                upload.duplicate_of_upload_id
                if _duplicate_source_summary(
                    upload.duplicate_of_upload_id, uploads_by_id
                )
                else None
            ),
            "duplicate_of_upload": _duplicate_source_summary(
                upload.duplicate_of_upload_id, uploads_by_id
            ),
            "total_amount": round(total_amount, 2),
            "high_risk_count": high_risk,
            "open_alert_count": open_alerts,
            "assessed_count": assessed,
            "pending_count": pending,
            "status": (
                "failed" if upload.status == "failed" else
                "completed" if upload.inserted and pending == 0 else
                "processing" if pending else upload.status
            ),
        })
    return results


@router.get("/summary")
def dataset_summary(
    upload_id: int | None = None,
    db: Session = Depends(get_db),
    _identity: dict = Depends(require_roles("admin", "analyst", "investigator")),
):
    query = select(Transaction)
    if upload_id is not None:
        if db.get(DatasetUpload, upload_id) is None:
            raise HTTPException(status_code=404, detail="CSV upload not found.")
        query = query.where(Transaction.dataset_upload_id == upload_id)

    scoped = query.subquery()
    total = db.scalar(select(func.count()).select_from(scoped)) or 0
    labeled = db.scalar(
        select(func.count(Transaction.id)).where(
            Transaction.label_known.is_(True),
            *([Transaction.dataset_upload_id == upload_id] if upload_id is not None else []),
        )
    ) or 0
    fraud_count = db.scalar(
        select(func.count(Transaction.id)).where(
            Transaction.label_known.is_(True),
            Transaction.is_fraud.is_(True),
            *([Transaction.dataset_upload_id == upload_id] if upload_id is not None else []),
        )
    ) or 0
    amount_query = select(func.coalesce(func.sum(Transaction.amount), 0.0))
    if upload_id is not None:
        amount_query = amount_query.where(Transaction.dataset_upload_id == upload_id)
    amount_total = db.scalar(amount_query) or 0.0
    return {
        "total_transactions": total,
        "labeled_transactions": labeled,
        "fraud_transactions": fraud_count,
        "legitimate_transactions": labeled - fraud_count,
        "fraud_rate": round(fraud_count / labeled, 6) if labeled else 0.0,
        "total_amount": round(amount_total, 2),
    }
