"use strict";

const samples = {
  transfer: {
    transactionType: "TRANSFER",
    amount: 1250,
    sender: "SYNTHETIC-SENDER-01",
    receiver: "SYNTHETIC-RECIPIENT-08",
    oldBalanceOrg: 5000,
    newBalanceOrig: 3750,
    oldBalanceDest: 800,
    newBalanceDest: 2050,
  },
  payment: {
    transactionType: "PAYMENT",
    amount: 84.5,
    sender: "SYNTHETIC-SENDER-02",
    receiver: "SYNTHETIC-MERCHANT-14",
    oldBalanceOrg: 1200,
    newBalanceOrig: 1115.5,
    oldBalanceDest: 400,
    newBalanceDest: 484.5,
  },
};

const form = document.querySelector("#transaction-form");
const submitButton = document.querySelector("#submit-button");
const formMessage = document.querySelector("#form-message");
const alertsList = document.querySelector("#alerts-list");
const historyList = document.querySelector("#history-list");

function nextTransactionId() {
  return `SYNTHETIC-${Date.now()}`;
}

function setValue(name, value) {
  const field = form.elements.namedItem(name);
  if (field) field.value = value;
}

function formTransaction() {
  const data = new FormData(form);
  const transaction = {
    transactionId: String(data.get("transactionId") || "").trim(),
    transactionType: String(data.get("transactionType") || ""),
    amount: Number(data.get("amount")),
  };
  for (const [field, key] of [
    ["sender", "sender"],
    ["receiver", "receiver"],
  ]) {
    const value = String(data.get(field) || "").trim();
    if (value) transaction[key] = value;
  }
  for (const field of [
    "oldBalanceOrg",
    "newBalanceOrig",
    "oldBalanceDest",
    "newBalanceDest",
  ]) {
    const value = String(data.get(field) || "").trim();
    if (value) transaction[field] = Number(value);
  }
  return transaction;
}

async function fetchJson(url, options) {
  const response = await fetch(url, options);
  const text = await response.text();
  let body;
  if (text) {
    try {
      body = JSON.parse(text);
    } catch {
      throw new Error(`Banking application server returned invalid JSON (HTTP ${response.status}).`);
    }
  }
  if (!response.ok) {
    const error = new Error(body?.error || `Request failed (HTTP ${response.status}).`);
    error.status = response.status;
    error.details = body;
    throw error;
  }
  return body;
}

function setConnection(connected, message, detail) {
  const badge = document.querySelector("#connection-status");
  const metric = document.querySelector("#connection-metric");
  badge.textContent = message;
  badge.className = `connection-status ${connected ? "connected" : "disconnected"}`;
  metric.textContent = connected ? "Connected" : "Unavailable";
  metric.style.color = connected ? "#11836f" : "#c94855";
  document.querySelector("#connection-detail").textContent = detail;
}

async function refreshStatus() {
  try {
    const status = await fetchJson("/api/status");
    setConnection(true, "Tracera connected", `Authenticated as ${status.user.role}`);
  } catch (error) {
    setConnection(false, "Tracera unavailable", error.message);
  }
}

function addTextElement(parent, tag, className, text) {
  const element = document.createElement(tag);
  if (className) element.className = className;
  element.textContent = text;
  parent.append(element);
  return element;
}

function renderAlerts(alerts) {
  alertsList.replaceChildren();
  document.querySelector("#alert-count").textContent = String(alerts.length);
  if (alerts.length === 0) {
    addTextElement(alertsList, "p", "quiet-message", "No open alerts were returned by Tracera.");
    return;
  }

  for (const alert of alerts) {
    const card = document.createElement("article");
    card.className = "alert-card";
    const top = document.createElement("div");
    top.className = "alert-card-top";
    addTextElement(top, "strong", "", alert.title || "Tracera analyst alert");
    addTextElement(top, "span", "alert-pill", alert.severity || "review");
    card.append(top);
    addTextElement(
      card,
      "p",
      "",
      `${alert.transaction_ref || "Transaction"} · ${alert.risk_level || "Risk unavailable"} · ${formatCurrency(alert.amount)}`,
    );
    if (alert.created_at) {
      addTextElement(card, "p", "alert-date", `Created ${new Date(alert.created_at).toLocaleString()}`);
    }
    alertsList.append(card);
  }
}

async function refreshAlerts() {
  try {
    const response = await fetchJson("/api/alerts");
    renderAlerts(response.alerts);
  } catch (error) {
    alertsList.replaceChildren();
    addTextElement(alertsList, "p", "quiet-message error-message", error.message);
    document.querySelector("#alert-count").textContent = "—";
  }
}

function formatCurrency(value) {
  if (!Number.isFinite(Number(value))) return "Amount unavailable";
  return new Intl.NumberFormat(undefined, { style: "currency", currency: "USD" }).format(Number(value));
}

function showAlertLookup(lookup, riskLevel) {
  const container = document.querySelector("#alert-result");
  container.replaceChildren();
  container.hidden = false;
  container.className = "alert-result";

  if (lookup.status === "found") {
    container.classList.add("success");
    addTextElement(container, "strong", "", "Open Tracera analyst alert");
    addTextElement(
      container,
      "span",
      "",
      `${lookup.alert.title} · ${lookup.alert.status} · ${lookup.alert.transaction_ref}`,
    );
  } else if (lookup.status === "not_found") {
    container.classList.add("warning");
    addTextElement(container, "strong", "", "High-risk assessment; alert not confirmed");
    addTextElement(container, "span", "", lookup.message);
  } else if (lookup.status === "unavailable") {
    container.classList.add("warning");
    addTextElement(container, "strong", "", "High-risk assessment; alert lookup unavailable");
    addTextElement(container, "span", "", lookup.message);
  } else {
    container.hidden = true;
  }
}

function renderAssessment(response) {
  const result = response.result;
  const risk = result.risk_assessment;
  const score = Number(risk.overall_risk_score);
  const probability = Number(risk.fraud_probability);
  if (!Number.isFinite(score) || !Number.isFinite(probability)) {
    throw new Error("Tracera returned an assessment without a valid risk score.");
  }

  document.querySelector("#empty-result").hidden = true;
  document.querySelector("#result-content").hidden = false;
  document.querySelector("#analysis-badge").textContent = risk.risk_level || "Assessed";
  document.querySelector("#analysis-badge").className = `status-badge ${risk.risk_level || "neutral"}`;
  document.querySelector("#risk-score").textContent = `${score.toFixed(1)} / 100`;
  document.querySelector("#fraud-probability").textContent = `${(probability * 100).toFixed(2)}%`;
  document.querySelector("#model-classification").textContent = risk.model_classification || "Unavailable";
  document.querySelector("#result-transaction-id").textContent = result.transaction_id || "Unavailable";
  document.querySelector("#risk-level").textContent = risk.risk_level || "Unavailable";
  document.querySelector("#analysis-status").textContent = result.analysis_status || "Unavailable";
  document.querySelector("#recommended-action").textContent = risk.recommended_action || "Unavailable";
  document.querySelector("#risk-explanation").textContent = risk.explanation || "No explanation returned.";
  document.querySelector("#latest-transaction").textContent = result.transaction_id || "—";
  showAlertLookup(response.alertLookup || { status: "not_applicable" }, risk.risk_level);
}

function renderTransactions(transactions) {
  historyList.replaceChildren();
  if (transactions.length === 0) {
    addTextElement(historyList, "p", "quiet-message", "No recent transactions were returned by Tracera.");
    return;
  }

  for (const transaction of transactions) {
    const row = document.createElement("div");
    row.className = "history-item";
    addTextElement(
      row,
      "span",
      "",
      `${transaction.transactionId} · ${formatCurrency(transaction.amount)}`,
    );
    const risk = transaction.riskAssessment;
    const score = Number(risk?.overallRiskScore);
    const level = typeof risk?.riskLevel === "string" ? risk.riskLevel : "";
    const assessment = Number.isFinite(score) && level
      ? `${level.charAt(0).toUpperCase()}${level.slice(1)} · ${score.toFixed(1)}`
      : "Assessment pending";
    addTextElement(row, "strong", "", assessment);
    historyList.append(row);
  }
}

async function refreshHistory() {
  try {
    const response = await fetchJson("/api/history");
    if (!Array.isArray(response.transactions)) {
      throw new Error("Tracera returned an unexpected transaction history response.");
    }
    renderTransactions(response.transactions);
  } catch (error) {
    historyList.replaceChildren();
    addTextElement(historyList, "p", "quiet-message error-message", error.message);
  }
}

for (const button of document.querySelectorAll("[data-sample]")) {
  button.addEventListener("click", () => {
    const sample = samples[button.dataset.sample];
    if (!sample) return;
    for (const [key, value] of Object.entries(sample)) setValue(key, value);
    setValue("transactionId", nextTransactionId());
    formMessage.textContent = "Sample fields loaded. They will be assessed only after you submit.";
    formMessage.style.color = "#61728b";
  });
}

form.elements.namedItem("transactionId").value = nextTransactionId();
form.addEventListener("submit", async (event) => {
  event.preventDefault();
  formMessage.textContent = "";
  formMessage.style.color = "";
  submitButton.disabled = true;
  submitButton.querySelector("span").textContent = "Waiting for Tracera…";
  document.querySelector("#analysis-badge").textContent = "Request in progress";
  document.querySelector("#analysis-badge").className = "status-badge neutral";
  document.querySelector("#result-content").hidden = true;
  document.querySelector("#empty-result").hidden = false;
  document.querySelector("#empty-result strong").textContent = "Analysis in progress";
  document.querySelector("#empty-result p").textContent = "Waiting for an assessment from Tracera.";

  try {
    const response = await fetchJson("/api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ transaction: formTransaction() }),
    });
    renderAssessment(response);
    formMessage.textContent = response.result.duplicate
      ? "Tracera returned the existing assessment for this transaction ID."
      : "Assessment received from the Tracera backend.";
    formMessage.style.color = "#17806d";
    await Promise.all([refreshAlerts(), refreshHistory()]);
  } catch (error) {
    const message = error.details?.transactionStored
      ? `Tracera stored ${error.details.transactionId}, but analysis is unavailable: ${error.message}`
      : error.message;
    formMessage.textContent = message;
    formMessage.style.color = "#c94855";
    document.querySelector("#analysis-badge").textContent = "No assessment received";
    document.querySelector("#analysis-badge").className = "status-badge neutral";
    document.querySelector("#empty-result strong").textContent = "No assessment received";
    document.querySelector("#empty-result p").textContent = message;
    await refreshHistory();
  } finally {
    submitButton.disabled = false;
    submitButton.querySelector("span").textContent = "Send for analysis";
  }
});

document.querySelector("#refresh-alerts").addEventListener("click", refreshAlerts);
refreshStatus();
refreshAlerts();
refreshHistory();
