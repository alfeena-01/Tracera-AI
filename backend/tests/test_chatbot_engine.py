from app.services.chatbot_engine import local_answer


def test_chatbot_does_not_invent_transaction_records():
    answer = local_answer("Explain TXN-NOT-LOADED risk", None)
    assert "Choose a transaction" in answer or "don't have transaction data" in answer.lower()


def test_chatbot_explains_supplied_risk_as_estimate():
    answer = local_answer(
        "Why is this transaction suspicious?",
        {
            "transaction_id": "TXN-TEST-1",
            "risk_level": "high",
            "risk_score": 82,
            "reasons": ["Unusual transaction pattern"],
            "evidence": [],
        },
    )
    assert "82" in answer
    assert "not proof of fraud" in answer.lower()


def test_chatbot_uses_actual_comparison_records_only():
    answer = local_answer(
        "Compare these transactions",
        {"transaction_id": "TXN-A", "amount": 10},
        [{"transaction_id": "TXN-B", "amount": 20}],
    )
    assert "TXN-A" in answer and "TXN-B" in answer
    assert "10" in answer and "20" in answer


def test_chatbot_explains_fraud_detection_without_transaction():
    answer = local_answer(
        "Explain what fraud detection means in Tracera AI and how it helps a bank analyst review transactions.",
        None,
    )

    assert "choose a transaction" not in answer.lower()
    assert "fraud probability" in answer.lower()
    assert "review" in answer.lower()


def test_chatbot_explains_anomaly_detection_without_transaction():
    answer = local_answer("How does anomaly detection work?", None)

    assert "choose a transaction" not in answer.lower()
    assert "isolation forest" in answer.lower()
    assert "unusual" in answer.lower()


def test_chatbot_explains_general_risk_score_without_transaction():
    answer = local_answer("What does a high risk score mean?", None)

    assert "choose a transaction" not in answer.lower()
    assert "0–100" in answer
    assert "not a fraud verdict" in answer.lower()


def test_chatbot_explains_tracera_without_transaction():
    answer = local_answer("How does Tracera AI help a bank analyst?", None)

    assert "choose a transaction" not in answer.lower()
    assert "prototype" in answer.lower()
    assert "analyst" in answer.lower()


def test_chatbot_requests_context_for_transaction_specific_question():
    answer = local_answer(
        "What are the actual risk signals for this transaction?",
        None,
    )

    assert "select a transaction" in answer.lower()
    assert "transaction id" in answer.lower()


def test_chatbot_recognizes_dataset_transaction_ids_without_inventing():
    answer = local_answer(
        "Explain the risk for AMLNET2-99999999",
        None,
    )

    assert "AMLNET2-99999999" in answer
    assert "don't have transaction data" in answer.lower()


def test_chatbot_answers_transaction_field_questions_from_context():
    context = {
        "transaction_id": "AMLNET2-00049998",
        "transaction_type": "OSKO",
        "amount": 146.07430253053934,
        "sender_account": "C1452",
        "receiver_account": "C956",
    }
    questions = (
        ("check its amount", "146.07"),
        ("What is the amount of transaction AMLNET2-00049998?", "146.07"),
        ("What is its sender account?", "C1452"),
        ("What is its receiver account?", "C956"),
        ("What is the transaction type?", "OSKO"),
        ("What is the transaction ID?", "AMLNET2-00049998"),
    )

    for question, expected in questions:
        answer = local_answer(question, context)
        assert expected in answer
        assert "I have the details" not in answer


def test_chatbot_reports_missing_transaction_fields():
    context = {
        "transaction_id": "AMLNET2-00049998",
        "transaction_type": None,
        "amount": None,
        "sender_account": None,
        "receiver_account": None,
    }
    questions = (
        "What is its amount?",
        "What is its sender account?",
        "What is its receiver account?",
        "What is the transaction type?",
    )

    for question in questions:
        answer = local_answer(question, context)
        assert "unavailable" in answer.lower()
        assert "AMLNET2-00049998" in answer


def test_chatbot_asks_for_transaction_before_answering_field_question():
    answer = local_answer("Check its amount", None)

    assert "select a transaction" in answer.lower()
    assert "amount" in answer.lower()
