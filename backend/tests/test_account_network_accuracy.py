from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.connection import Base, get_db
from app.database.models import Transaction, RiskAssessment
from app.main import app


def test_account_network_known_expected_results():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, expire_on_commit=False)

    session = Session()

    transactions = [
        Transaction(transaction_id="T1", transaction_type="TRANSFER",
                    amount=100, name_orig="A", name_dest="B",
                    is_fraud=False, label_known=True),
        Transaction(transaction_id="T2", transaction_type="TRANSFER",
                    amount=200, name_orig="B", name_dest="C",
                    is_fraud=True, label_known=True),
        Transaction(transaction_id="T3", transaction_type="TRANSFER",
                    amount=300, name_orig="C", name_dest="D",
                    is_fraud=False, label_known=True),
        Transaction(transaction_id="T4", transaction_type="PAYMENT",
                    amount=400, name_orig="A", name_dest="E",
                    is_fraud=False, label_known=True)
    ]
    session.add_all(transactions)
    session.commit()

    risk_transaction = session.query(Transaction).filter_by(transaction_id="T3").one()
    session.add(RiskAssessment(
        transaction_id=risk_transaction.id,
        fraud_probability=0.75,
        anomaly_score=0.70,
        graph_risk=0.65,
        overall_risk_score=75,
        risk_level="high",
        explanation="Controlled test risk assessment.",
        recommended_action="Review",
    ))
    session.commit()

    def override_db():
        yield session

    app.dependency_overrides[get_db] = override_db
    app.state.auth_disabled = True

    try:
        client = TestClient(app)

        one = client.get("/api/accounts/A/network", params={"depth": 1}).json()
        two = client.get("/api/accounts/A/network", params={"depth": 2}).json()
        three = client.get("/api/accounts/A/network", params={"depth": 3}).json()

        assert one["transaction_count"] == 2
        assert {n["account_id"] for n in one["connected_accounts"]} == {"B", "E"}

        assert two["transaction_count"] == 3
        assert {n["account_id"] for n in two["connected_accounts"]} == {"B", "C", "E"}

        assert three["transaction_count"] == 4
        assert {n["account_id"] for n in three["connected_accounts"]} == {"B", "C", "D", "E"}

        assert one["suspicious_connections"] == 0
        assert two["suspicious_connections"] == 1
        assert three["suspicious_connections"] == 2

        print("1-hop:", one["transaction_count"], "transactions")
        print("2-hop:", two["transaction_count"], "transactions")
        print("3-hop:", three["transaction_count"], "transactions")
        print("Suspicious connections:", three["suspicious_connections"])
    finally:
        app.dependency_overrides.clear()
        app.state.auth_disabled = False
        session.close()
        engine.dispose()


