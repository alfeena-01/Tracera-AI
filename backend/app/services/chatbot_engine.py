from __future__ import annotations

import json
import math
import os
import re
import urllib.error
import urllib.request
from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv()

APP_NAME = "Tracera AI Assistant"
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434/api/chat")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2")
CHATBOT_PROVIDER = os.getenv("CHATBOT_PROVIDER", "ollama").lower()

app = FastAPI(title=APP_NAME, version="1.0.0", description="Tracera project assistant chatbot")
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

SYSTEM_PROMPT = """You are Tracera AI Assistant, a careful assistant inside a financial fraud detection and investigation prototype.
Help authorised users understand transaction risk, fraud probability, anomaly scores, account-network findings, alerts, investigation cases, reports, and how to use Tracera.
Rules:
- Sound warm, clear, and human. Use everyday language, short sentences, and answer the question first.
- Keep most answers to a few short sentences or 3 brief bullets. Avoid formal reports, jargon, repeated caveats, and long checklists unless the user asks for a full summary.
- Never invent transaction facts, account connections, scores, model outputs, or database records.
- Answer general educational and product questions without requiring transaction context.
- For transaction-specific questions, use only a matching transaction record supplied in the current request. If there is no matching record, say so and ask the user to select a transaction or provide its ID; never imply an ID was looked up unless a record was supplied.
- Clearly separate transaction facts supplied by Tracera, evidence supplied for review, model predictions/explanations, and your suggested next steps.
- Do not describe a model reason or score as confirmed evidence. Treat evidence records as supplied information, not independently verified facts.
- When asked to compare transactions, compare only the two supplied records and say when a field is missing from either record.
- A high risk score is an indicator for review, not proof of fraud. Never declare a person or transaction guilty.
- Do not recommend automatically freezing, blocking, or transferring money. Recommend review by an authorised investigator.
- Explain technical terms in simple language and give practical next steps.
- Do not request passwords, OTPs, PINs, card numbers, or full bank credentials.
- Make it clear that Tracera is a decision-support prototype, not a real banking service.
- Uploaded datasets and local demo events are not real-time bank payment monitoring.
"""

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    history: list[dict[str, str]] = Field(default_factory=list, max_length=12)
    transaction_context: dict[str, Any] | None = None
    comparison_context: list[dict[str, Any]] = Field(default_factory=list, max_length=2)

class ChatResponse(BaseModel):
    reply: str
    provider: str
    used_transaction_context: bool


def safe_context(context: dict[str, Any] | None, comparisons: list[dict[str, Any]] | None = None) -> str:
    # Keep the context small and remove likely secrets.
    allowed = {
        "transaction_id", "transaction_type", "amount", "sender_account", "receiver_account",
        "risk_score", "risk_level", "fraud_probability", "anomaly_score", "graph_risk",
        "reasons", "recommended_action", "anomaly_detected", "connected_accounts",
        "suspicious_path_detected", "evidence", "confirmed_evidence", "transaction_step",
        "status", "timestamp", "currency", "investigator_notes", "alert_details", "case_id"
    }
    def clean(record: dict[str, Any]) -> dict[str, Any]:
        return {k: v for k, v in record.items() if k in allowed}

    return json.dumps({
        "selected_transaction": clean(context) if context else None,
        "comparison_transactions": [clean(item) for item in (comparisons or [])],
    }, ensure_ascii=False, default=str)[:9000]


def _transaction_id(record: dict[str, Any]) -> str | None:
    value = record.get("transaction_id")
    return str(value) if value is not None else None


def _display(value: Any) -> str:
    if value is None:
        return "not provided"
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, default=str)
    return str(value)


def _available_records(context: dict[str, Any] | None, comparisons: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return ([context] if context else []) + comparisons


_TRANSACTION_ID_PATTERN = re.compile(
    r"\b(?:TXN?[-_]?[A-Z0-9][A-Z0-9_-]*|"
    r"[A-Z][A-Z0-9]*\d[A-Z0-9]*-[A-Z0-9_-]+|[A-Z]{2,}-\d{4,})\b",
    flags=re.IGNORECASE,
)


def _requested_ids(message: str) -> list[str]:
    return list(dict.fromkeys(match.group(0) for match in _TRANSACTION_ID_PATTERN.finditer(message)))


def _general_topic_answer(message: str) -> str | None:
    question = message.casefold()
    if not re.search(
        r"\b(?:what|how|explain|define|describe|tell|overview|meaning|mean|purpose|architecture|help|work|works)\b",
        question,
    ):
        return None

    transaction_reference = re.search(
        r"\b(?:this|that|selected|current|specific)\s+"
        r"(?:transaction|transfer|payment|record)(?:'s)?\b"
        r"|\bthis\s+(?:risk|score|anomaly|signal|result)\b"
        r"|\bactual\s+(?:risk|score|anomaly|signal|evidence)\b",
        question,
    )
    if _requested_ids(message) or transaction_reference:
        return None

    if re.search(r"\b(?:anomal(?:y|ies)|isolation forest|outlier)\b", question):
        return (
            "Tracera's Isolation Forest detector compares numeric transaction patterns "
            "with a reference distribution; transaction and account IDs and fraud labels "
            "are not model features. Its anomaly score runs from 0 to 1, with higher values "
            "meaning more unusual activity. An anomaly is a review signal, not proof of fraud, "
            "and the result can be unavailable when there is not enough history."
        )

    if re.search(r"\b(?:account network|network analysis|account relationships?)\b", question):
        return (
            "Account Network follows sender and receiver links in the transaction data, with "
            "a selectable depth from direct connections to three hops. It can flag edges using "
            "known fraud labels or saved high-risk assessments. A shared path is a relationship "
            "signal, not proof that accounts acted together."
        )

    if re.search(r"\b(?:investigation cases?|case management)\b", question):
        return (
            "Investigation Cases let authorised analysts create a case, optionally link a "
            "transaction, set priority and status, and add notes. They help track human review; "
            "creating a case does not change a model result or confirm fraud."
        )

    if re.search(r"\b(?:security intelligence|security events?|phishing|device change|login security)\b", question):
        return (
            "Security Intelligence assesses submitted login, URL, device-change, and "
            "transaction-security events with rule-based detectors. URL checks use heuristics "
            "rather than a live threat-intelligence feed; device checks need a baseline or an "
            "explicit new-device signal. Results are decision support, not live bank monitoring."
        )

    if re.search(r"\b(?:risk score|risk level|risk analysis|risk assessment)\b", question):
        return (
            "Tracera's overall risk score is a 0–100 combination of available fraud-probability, "
            "anomaly, account-behaviour, and network signals. Missing components are excluded "
            "and the remaining weights are adjusted. A higher score means closer analyst review "
            "is warranted; it is not a fraud verdict."
        )

    if re.search(r"\b(?:fraud|fraud detection)\b", question):
        return (
            "Fraud detection looks for transaction patterns that may need review. Tracera's "
            "trained model estimates fraud probability, and Risk Analysis combines available "
            "model, anomaly, account-behaviour, and network signals into a 0–100 review score "
            "with explanations. This helps analysts prioritize and investigate records; it "
            "does not prove fraud or monitor live bank payment rails."
        )

    if re.search(r"\b(?:investigate|suspicious activity)\b", question):
        return (
            "A practical review is to check the transaction details and saved risk explanation, "
            "compare the account's history and network links, then record findings in an "
            "Investigation Case. Risk and anomaly scores help prioritize review but do not "
            "confirm fraud."
        )

    if re.search(r"\b(?:tracera|platform|architecture|bank analyst|workflow|features)\b", question):
        return (
            "Tracera is a financial-fraud investigation decision-support prototype. Analysts "
            "can import transaction data, review risk and anomaly signals, explore account "
            "connections, manage cases and reports, and assess submitted security events. "
            "The React dashboard uses a FastAPI backend and a database; uploaded and simulated "
            "data are not real-time bank monitoring."
        )

    return None


def _context_for_question(
    message: str,
    context: dict[str, Any] | None,
    comparisons: list[dict[str, Any]]
) -> tuple[dict[str, Any] | None, str | None]:
    records = _available_records(context, comparisons)
    requested_ids = _requested_ids(message)
    for requested_id in requested_ids:
        match = next(
            (record for record in records
             if (_transaction_id(record) or "").casefold() == requested_id.casefold()),
            None
        )
        if match is None:
            return None, (
                f"I don't have transaction data for {requested_id}. Select it in Transaction Monitoring "
                "or provide a valid transaction ID; I won't infer its scores or evidence."
            )
    if requested_ids:
        return next(
            record for record in records
            if (_transaction_id(record) or "").casefold() == requested_ids[0].casefold()
        ), None
    return context, None


def _evidence_summary(context: dict[str, Any]) -> str:
    confirmed = context.get("confirmed_evidence")
    supplied = context.get("evidence")
    if confirmed:
        return f"The supplied record marks this evidence as confirmed: {_display(confirmed)}"
    if supplied:
        return f"Evidence to check (provided with the record, not independently verified): {_display(supplied)}"
    return "No evidence details were included with this transaction."


def _prediction_summary(context: dict[str, Any]) -> str:
    fields = [
        ("Risk level", context.get("risk_level")),
        ("Risk score", context.get("risk_score")),
        ("Fraud probability", context.get("fraud_probability")),
        ("Anomaly score", context.get("anomaly_score")),
        ("Graph risk", context.get("graph_risk")),
        ("Why the model flagged it", context.get("reasons")),
    ]
    return "\n".join(f"- {label}: {_display(value)}" for label, value in fields if value is not None)


def _next_steps(context: dict[str, Any]) -> str:
    steps = [
        "Check the transaction details and supporting evidence.",
        "Compare this activity with the account's usual behaviour.",
        "Review any linked accounts, then record what you find.",
    ]
    recommendation = context.get("recommended_action")
    if recommendation:
        steps = [f"The system suggests: {_display(recommendation)}", *steps[:2]]
    return "\n".join(f"{index}. {step}" for index, step in enumerate(steps, 1))


def _transaction_field_answer(
    message: str,
    context: dict[str, Any],
    heading: str,
) -> str | None:
    question = message.casefold()
    field: tuple[str, str] | None = None

    if re.search(
        r"\btransaction\s+(?:id|identifier|number)\b"
        r"|\b(?:id|identifier)\s+of\s+(?:(?:this|that|the)\s+)?transaction\b"
        r"|\b(?:its|this|that)\s+(?:transaction\s+)?(?:id|identifier)\b",
        question,
    ):
        field = ("Transaction ID", "transaction_id")
    elif re.search(r"\b(?:amount|value|how much)\b", question):
        field = ("Amount", "amount")
    elif re.search(
        r"\b(?:transaction\s+type|type\s+of\s+(?:(?:this|that|the)\s+)?transaction"
        r"|its\s+type|check\s+(?:the\s+)?type)\b",
        question,
    ):
        field = ("Transaction type", "transaction_type")
    elif re.search(r"\b(?:sender|originator|source)\s+(?:account|id|number)?\b|\bfrom account\b", question):
        field = ("Sender account", "sender_account")
    elif re.search(
        r"\b(?:receiver|recipient|destination|target)\s+(?:account|id|number)?\b"
        r"|\bto account\b",
        question,
    ):
        field = ("Receiver account", "receiver_account")

    if field is None:
        return None

    label, key = field
    if not context:
        return f"Select a transaction or include its ID to retrieve the {label.lower()}."

    value = context.get(key)
    if value is None or (isinstance(value, str) and not value.strip()):
        return f"The {label.lower()} is unavailable for {heading} in the available transaction record."

    if key == "amount":
        try:
            numeric_amount = float(value)
        except (TypeError, ValueError, OverflowError):
            return f"The {label.lower()} is unavailable for {heading} in the available transaction record."
        if not math.isfinite(numeric_amount):
            return f"The {label.lower()} is unavailable for {heading} in the available transaction record."
        value = f"{numeric_amount:.2f}"

    return f"{label} for {heading}: {_display(value)}."


def _compare_transactions(records: list[dict[str, Any]]) -> str:
    if len(records) < 2:
        return (
            "I can compare two transactions, but only one transaction record is available. "
            "Select or provide a second transaction record; I won't infer its details."
        )
    first, second = records[:2]
    fields = (
        ("Transaction ID", "transaction_id"),
        ("Type", "transaction_type"),
        ("Amount", "amount"),
        ("Risk level", "risk_level"),
        ("Risk score", "risk_score"),
        ("Fraud probability", "fraud_probability"),
        ("Anomaly score", "anomaly_score"),
        ("Connected accounts", "connected_accounts"),
        ("Model explanations/reasons", "reasons"),
    )
    lines = ["Here is a side-by-side comparison of the records you provided:"]
    for label, key in fields:
        left, right = first.get(key), second.get(key)
        if left is not None or right is not None:
            lines.append(f"- {label}: {_display(left)} | {_display(right)}")
    lines.extend([
        "",
        "Scores and model reasons are AI estimates, not proof of fraud. Review the evidence for each transaction."
    ])
    return "\n".join(lines)


def local_answer(
    message: str,
    context: dict[str, Any] | None,
    comparisons: list[dict[str, Any]] | None = None
) -> str:
    q = message.lower()
    comparisons = comparisons or []
    records = _available_records(context, comparisons)

    if re.search(r"\b(compare|comparison|versus|vs\.?)\b", q):
        return _compare_transactions(records)

    ctx, missing_id_reply = _context_for_question(message, context, comparisons)
    if missing_id_reply:
        return missing_id_reply
    ctx = ctx or {}
    tid = _transaction_id(ctx)
    heading = f"Transaction {tid}" if tid else "Selected transaction"

    if re.search(r"\b(hello|hi|hey|good morning)\b", q):
        return "Hi! I can help you understand a transaction, its risk signals, and what to check next. What would you like to look at?"
    general_answer = _general_topic_answer(message)
    if general_answer:
        return general_answer
    if any(term in q for term in ("summar", "overview", "case summary", "investigation summary")):
        if not ctx:
            return "Select a transaction or include its ID and I can summarize the saved details."
        amount = _display(ctx.get("amount"))
        currency = ctx.get("currency")
        if amount != "not provided" and currency:
            amount = f"{amount} {currency}"
        facts = [
            f"- Transaction data supplied by Tracera: {heading}; type {_display(ctx.get('transaction_type'))}; amount {amount}."
        ]
        if ctx.get("sender_account") is not None or ctx.get("receiver_account") is not None:
            facts.append(
                f"- Accounts supplied: sender {_display(ctx.get('sender_account'))}; "
                f"receiver {_display(ctx.get('receiver_account'))}."
            )
        predictions = _prediction_summary(ctx)
        return "\n".join([
            f"Quick summary: {heading}",
            *facts,
            "",
            "Evidence:",
            f"- {_evidence_summary(ctx)}",
            "",
            "AI estimates:",
            predictions or "- No AI results were included.",
            "",
            "What to check next:",
            _next_steps(ctx),
            "",
            "The AI can flag activity for review, but it can't confirm fraud."
        ])
    field_answer = _transaction_field_answer(message, ctx, heading)
    if field_answer:
        return field_answer
    if any(term in q for term in ("next", "what should", "examine", "recommend", "investigator")) and ctx:
        return f"For {heading}, I would start here:\n{_next_steps(ctx)}\n\nThese are suggestions, not confirmed findings."
    if any(term in q for term in ("connected", "network", "account path", "account(s)")):
        if not ctx:
            return "Select a transaction or include its ID to review its saved account links."
        connected = ctx.get("connected_accounts")
        if connected is None and not ctx.get("sender_account") and not ctx.get("receiver_account"):
            return f"I don't see any account-link details for {heading}, so I can't list connected accounts yet."
        accounts = []
        if ctx.get("sender_account") is not None:
            accounts.append(f"Sender: {_display(ctx['sender_account'])}")
        if ctx.get("receiver_account") is not None:
            accounts.append(f"Receiver: {_display(ctx['receiver_account'])}")
        if connected is not None:
            accounts.append(f"Connected accounts from supplied analysis: {_display(connected)}")
        if ctx.get("suspicious_path_detected") is not None:
            accounts.append(f"Suspicious path flag from supplied analysis: {_display(ctx['suspicious_path_detected'])}")
        return (
            f"Here is what I can see for {heading}:\n" + "\n".join(f"- {item}" for item in accounts) +
            "\n\nA link by itself doesn't mean anything is wrong. Check it in context."
        )
    if any(term in q for term in ("pattern", "anomaly", "unusual", "flagged", "risk", "score", "fraud", "suspicious")):
        if not ctx:
            return (
                "I need a saved transaction record to explain actual scores or evidence. "
                "Select a transaction or include its transaction ID so I can look it up."
            )
        predictions = _prediction_summary(ctx)
        return "\n".join([
            f"Here is why {tid or 'this transaction'} was flagged:",
            "AI estimates:",
            predictions or "- No AI scores or reasons were included.",
            "",
            "Evidence:",
            f"- {_evidence_summary(ctx)}",
            "",
            "What to check:",
            _next_steps(ctx),
            "",
            "These AI signals are a reason to take a closer look, not proof of fraud."
        ])
    if any(term in q for term in ("alert", "notification")):
        return "An alert means a transaction may need a closer look. Check its details and history; the alert itself doesn't confirm fraud."
    if any(term in q for term in ("case", "investigation", "investigate")):
        return "Open the transaction and check its evidence and AI results. If it needs more review, add it to a case and note what you find. AI scores aren't final decisions."
    if any(term in q for term in ("report", "pdf", "export")):
        return "A useful report includes the transaction, AI results, evidence, your notes, and what happens next. Double-check the details before exporting."
    if any(term in q for term in ("dashboard", "how do i use", "how to use", "features")):
        return "Use Transaction Monitoring to find activity, Risk Analysis to review a transaction, Account Network to see links, and Cases or Reports to track your investigation."
    if any(term in q for term in ("what is fraud", "define fraud", "what does fraud mean")):
        return "Fraud is using deception to gain money or another benefit. Tracera can flag activity to review, but a flag doesn't prove fraud happened."
    if ctx:
        return (
            f"I have the details for {heading}. I can explain its risk signals, show linked accounts, summarise it, or help you decide what to check next."
        )
    return (
        "I can explain Tracera, fraud and anomaly detection, risk scores, account networks, "
        "cases, or security events. For a transaction's actual score or evidence, select it "
        "or include its transaction ID."
    )


def ask_ollama(
    message: str,
    history: list[dict[str, str]],
    context: dict[str, Any] | None,
    comparisons: list[dict[str, Any]] | None = None
) -> str:
    messages: list[dict[str, str]] = [{
        "role": "system",
        "content": SYSTEM_PROMPT + "\nTransaction records supplied with this request (JSON): "
        + safe_context(context, comparisons)
    }]
    for item in history[-10:]:
        role = item.get("role")
        content = item.get("content")
        if role in {"user", "assistant"} and isinstance(content, str):
            messages.append({"role": role, "content": content[:3000]})
    messages.append({"role": "user", "content": message})
    payload = json.dumps({"model": OLLAMA_MODEL, "messages": messages, "stream": False}).encode("utf-8")
    req = urllib.request.Request(OLLAMA_URL, data=payload, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=45) as response:
        result = json.loads(response.read().decode("utf-8"))
    return result.get("message", {}).get("content", "").strip()

@app.get("/api/health")
def health():
    return {"status": "ok", "service": APP_NAME, "provider": CHATBOT_PROVIDER, "model": OLLAMA_MODEL if CHATBOT_PROVIDER == "ollama" else "local-rules"}

@app.post("/api/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    records = _available_records(request.transaction_context, request.comparison_context)
    general_answer = _general_topic_answer(request.message)
    if general_answer:
        return ChatResponse(
            reply=general_answer,
            provider="local-knowledge",
            used_transaction_context=False,
        )
    for requested_id in _requested_ids(request.message):
        if not any((_transaction_id(record) or "").casefold() == requested_id.casefold() for record in records):
            return ChatResponse(
                reply=(
                    f"I don't have transaction data for {requested_id}. Select it in Tracera "
                    "or provide its verified details; I won't infer scores or evidence."
                ),
                provider="safe-context",
                used_transaction_context=False,
            )
    if CHATBOT_PROVIDER == "ollama":
        try:
            reply = ask_ollama(
                request.message,
                request.history,
                request.transaction_context,
                request.comparison_context
            )
            if reply:
                return ChatResponse(reply=reply, provider=f"ollama:{OLLAMA_MODEL}", used_transaction_context=bool(records))
        except (urllib.error.URLError, TimeoutError, ValueError, KeyError):
            pass
    return ChatResponse(
        reply=local_answer(request.message, request.transaction_context, request.comparison_context),
        provider="safe-fallback",
        used_transaction_context=bool(records),
    )
