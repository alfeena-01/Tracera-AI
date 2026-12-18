from collections.abc import Generator

from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings


class Base(DeclarativeBase):
    pass


connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(settings.database_url, connect_args=connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def migrate_schema(bind=engine) -> None:
    inspector = inspect(bind)
    tables = set(inspector.get_table_names())
    if "transactions" in tables:
        columns = {column["name"] for column in inspector.get_columns("transactions")}
        indexes = {index["name"] for index in inspector.get_indexes("transactions")}
        if "label_known" not in columns:
            with bind.begin() as connection:
                connection.exec_driver_sql(
                    "ALTER TABLE transactions "
                    "ADD COLUMN label_known BOOLEAN NOT NULL DEFAULT FALSE"
                )
        if "source" not in columns:
            with bind.begin() as connection:
                connection.exec_driver_sql(
                    "ALTER TABLE transactions "
                    "ADD COLUMN source VARCHAR(24) NOT NULL DEFAULT 'csv'"
                )
        if "ix_transactions_source" not in indexes:
            with bind.begin() as connection:
                connection.exec_driver_sql(
                    "CREATE INDEX ix_transactions_source ON transactions (source)"
                )
        if "dataset_upload_id" not in columns:
            with bind.begin() as connection:
                connection.exec_driver_sql(
                    "ALTER TABLE transactions ADD COLUMN dataset_upload_id INTEGER"
                )
        if "external_transaction_id" not in columns:
            with bind.begin() as connection:
                connection.exec_driver_sql(
                    "ALTER TABLE transactions ADD COLUMN external_transaction_id VARCHAR(128)"
                )
                connection.exec_driver_sql(
                    "UPDATE transactions SET external_transaction_id = transaction_id "
                    "WHERE external_transaction_id IS NULL"
                )
        if "user_id" not in columns:
            with bind.begin() as connection:
                connection.exec_driver_sql(
                    "ALTER TABLE transactions ADD COLUMN user_id INTEGER"
                )
        if "ix_transactions_dataset_upload_id" not in indexes:
            with bind.begin() as connection:
                connection.exec_driver_sql(
                    "CREATE INDEX ix_transactions_dataset_upload_id "
                    "ON transactions (dataset_upload_id)"
                )
        for column, index_name in (
            ("external_transaction_id", "ix_transactions_external_transaction_id"),
            ("user_id", "ix_transactions_user_id"),
        ):
            if index_name not in indexes:
                with bind.begin() as connection:
                    connection.exec_driver_sql(
                        f"CREATE INDEX {index_name} ON transactions ({column})"
                    )
        # Existing CSV rows cannot be separated into their original files because
        # the old schema did not retain upload identifiers. Preserve them together
        # as one clearly labelled legacy dataset.
        if "dataset_uploads" in tables:
            with bind.begin() as connection:
                legacy_count = connection.exec_driver_sql(
                    "SELECT COUNT(*) FROM transactions "
                    "WHERE source = 'csv' AND dataset_upload_id IS NULL"
                ).scalar_one()
                if legacy_count:
                    connection.exec_driver_sql(
                        """
                        INSERT INTO dataset_uploads
                            (filename, uploaded_at, rows_validated, inserted,
                             duplicates_skipped, fraud_labels, assessed_count, status)
                        SELECT
                            'Legacy imports (before upload history)',
                            CURRENT_TIMESTAMP,
                            COUNT(*),
                            COUNT(*),
                            0,
                            SUM(CASE WHEN label_known = 1 THEN 1 ELSE 0 END),
                            0,
                            'legacy'
                        FROM transactions
                        WHERE source = 'csv' AND dataset_upload_id IS NULL
                        """
                    )
                    legacy_id = connection.exec_driver_sql(
                        "SELECT MAX(id) FROM dataset_uploads"
                    ).scalar_one()
                    connection.exec_driver_sql(
                        "UPDATE transactions SET dataset_upload_id = ? "
                        "WHERE source = 'csv' AND dataset_upload_id IS NULL",
                        (legacy_id,),
                    )
    if "dataset_uploads" in tables:
        upload_columns = {
            column["name"] for column in inspector.get_columns("dataset_uploads")
        }
        upload_indexes = {
            index["name"] for index in inspector.get_indexes("dataset_uploads")
        }
        if "duplicate_of_upload_id" not in upload_columns:
            with bind.begin() as connection:
                connection.exec_driver_sql(
                    "ALTER TABLE dataset_uploads "
                    "ADD COLUMN duplicate_of_upload_id INTEGER "
                    "REFERENCES dataset_uploads(id) ON DELETE SET NULL"
                )
        if "ix_dataset_uploads_duplicate_of_upload_id" not in upload_indexes:
            with bind.begin() as connection:
                connection.exec_driver_sql(
                    "CREATE INDEX ix_dataset_uploads_duplicate_of_upload_id "
                    "ON dataset_uploads (duplicate_of_upload_id)"
                )
        if "user_id" not in upload_columns:
            with bind.begin() as connection:
                connection.exec_driver_sql(
                    "ALTER TABLE dataset_uploads ADD COLUMN user_id INTEGER"
                )
        if "included_count" not in upload_columns:
            with bind.begin() as connection:
                connection.exec_driver_sql(
                    "ALTER TABLE dataset_uploads "
                    "ADD COLUMN included_count INTEGER NOT NULL DEFAULT 0"
                )
                connection.exec_driver_sql(
                    "UPDATE dataset_uploads SET included_count = inserted"
                )
        if "ix_dataset_uploads_user_id" not in upload_indexes:
            with bind.begin() as connection:
                connection.exec_driver_sql(
                    "CREATE INDEX ix_dataset_uploads_user_id "
                    "ON dataset_uploads (user_id)"
                )
        if "transactions" in tables:
            with bind.begin() as connection:
                connection.exec_driver_sql(
                    """
                    CREATE TABLE IF NOT EXISTS dataset_upload_transactions (
                        dataset_upload_id INTEGER NOT NULL
                            REFERENCES dataset_uploads(id) ON DELETE CASCADE,
                        transaction_id INTEGER NOT NULL
                            REFERENCES transactions(id) ON DELETE CASCADE,
                        PRIMARY KEY (dataset_upload_id, transaction_id)
                    )
                    """
                )
                connection.exec_driver_sql(
                    """
                    INSERT INTO dataset_upload_transactions
                        (dataset_upload_id, transaction_id)
                    SELECT t.dataset_upload_id, t.id
                    FROM transactions AS t
                    WHERE t.dataset_upload_id IS NOT NULL
                      AND NOT EXISTS (
                          SELECT 1
                          FROM dataset_upload_transactions AS membership
                          WHERE membership.dataset_upload_id = t.dataset_upload_id
                            AND membership.transaction_id = t.id
                      )
                    """
                )
    for table_name in ("investigation_cases", "investigation_reports"):
        if table_name in tables:
            columns = {
                column["name"] for column in inspector.get_columns(table_name)
            }
            if "user_id" not in columns:
                with bind.begin() as connection:
                    connection.exec_driver_sql(
                        f"ALTER TABLE {table_name} ADD COLUMN user_id INTEGER"
                    )
            index_name = f"ix_{table_name}_user_id"
            indexes = {
                index["name"] for index in inspector.get_indexes(table_name)
            }
            if index_name not in indexes:
                with bind.begin() as connection:
                    connection.exec_driver_sql(
                        f"CREATE INDEX {index_name} ON {table_name} (user_id)"
                    )
    if "risk_assessments" not in tables:
        return
    assessment_columns = {
        column["name"] for column in inspector.get_columns("risk_assessments")
    }
    new_columns = (
        ("model_classification", "VARCHAR(16) NOT NULL DEFAULT 'unknown'"),
        ("classification_threshold", "FLOAT NOT NULL DEFAULT 0.5"),
        ("anomaly_status", "VARCHAR(24) NOT NULL DEFAULT 'unavailable'"),
        ("anomaly_reason", "TEXT NOT NULL DEFAULT 'Not calculated.'"),
        ("anomaly_detected", "BOOLEAN"),
        ("behavior_status", "VARCHAR(24) NOT NULL DEFAULT 'unavailable'"),
        ("behavior_findings", "JSON NOT NULL DEFAULT '[]'"),
        ("risk_components", "JSON NOT NULL DEFAULT '{}'"),
        ("unavailable_components", "JSON NOT NULL DEFAULT '[]'"),
    )
    for column, definition in new_columns:
        if column not in assessment_columns:
            with bind.begin() as connection:
                connection.exec_driver_sql(
                    f"ALTER TABLE risk_assessments ADD COLUMN {column} {definition}"
                )


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()