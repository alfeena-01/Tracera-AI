"use strict";

require("dotenv").config();

const express = require("express");
const path = require("node:path");
const TraceraAI = require("@hannajasmine/tracera-ai-sdk");

const app = express();
const port = Number(process.env.PORT || 3000);

app.use(express.json({ limit: "24kb" }));
app.use(express.static(path.join(__dirname, "public")));

class DemoError extends Error {
  constructor(message, status = 502) {
    super(message);
    this.status = status;
  }
}

function createTraceraContext() {
  const { TRACERA_BASE_URL: baseURL, TRACERA_ACCESS_TOKEN: accessToken } = process.env;
  if (!baseURL || !accessToken) {
    throw new DemoError(
      "Tracera is not configured. Set TRACERA_BASE_URL and TRACERA_ACCESS_TOKEN in the local .env file.",
      503,
    );
  }

  const client = new TraceraAI({ baseURL, accessToken, timeoutMs: 10_000 });
  return { client, accessToken, apiBaseURL: client.baseURL };
}

function detailMessage(body, status) {
  if (typeof body?.detail === "string") return body.detail;
  if (typeof body?.detail?.message === "string") return body.detail.message;
  return `Tracera API request failed with status ${status}.`;
}

async function requestBackend(context, route) {
  let response;
  try {
    response = await fetch(`${context.apiBaseURL}${route}`, {
      headers: {
        Accept: "application/json",
        Authorization: `Bearer ${context.accessToken}`,
      },
    });
  } catch (cause) {
    throw new DemoError(`Could not connect to the Tracera backend: ${cause.message}`, 502);
  }

  const responseText = await response.text();
  let body;
  if (responseText) {
    try {
      body = JSON.parse(responseText);
    } catch (cause) {
      throw new DemoError(`Tracera returned invalid JSON: ${cause.message}`, 502);
    }
  }
  if (!response.ok) {
    throw new DemoError(detailMessage(body, response.status), response.status);
  }
  return body;
}

function sendError(res, error) {
  const isValidationError = error instanceof TraceraAI.TraceraValidationError;
  const status = isValidationError
    ? 400
    : Number.isInteger(error.status) && error.status >= 400 && error.status <= 599
      ? error.status
      : 502;
  const response = { error: error.message || "Tracera request failed." };
  const details = error.details;
  if (
    status === 503 &&
    details &&
    typeof details === "object" &&
    details.stored === true &&
    typeof details.transaction_id === "string"
  ) {
    response.transactionStored = true;
    response.transactionId = details.transaction_id;
  }
  res.status(status).json(response);
}

app.get("/api/status", async (_req, res) => {
  try {
    const context = createTraceraContext();
    const user = await requestBackend(context, "/auth/me");
    res.json({ connected: true, user: { role: user.role } });
  } catch (error) {
    sendError(res, error);
  }
});

app.get("/api/history", async (_req, res) => {
  try {
    const context = createTraceraContext();
    const transactions = await requestBackend(context, "/transactions/live?limit=10");
    if (!Array.isArray(transactions)) {
      throw new DemoError("Tracera returned an unexpected transaction history response.", 502);
    }

    res.json({
      transactions: transactions.map((transaction) => {
        const risk = transaction.risk_assessment;
        return {
          transactionId: transaction.transaction_id,
          transactionType: transaction.transaction_type,
          amount: transaction.amount,
          createdAt: transaction.created_at,
          riskAssessment: risk
            ? {
                overallRiskScore: risk.overall_risk_score,
                riskLevel: risk.risk_level,
                fraudProbability: risk.fraud_probability,
              }
            : null,
        };
      }),
    });
  } catch (error) {
    sendError(res, error);
  }
});

app.get("/api/alerts", async (_req, res) => {
  try {
    const context = createTraceraContext();
    const alerts = await requestBackend(context, "/alerts/?status=open&limit=20");
    if (!Array.isArray(alerts)) {
      throw new DemoError("Tracera returned an unexpected alerts response.", 502);
    }
    res.json({ alerts });
  } catch (error) {
    sendError(res, error);
  }
});

app.post("/api/analyze", async (req, res) => {
  try {
    const context = createTraceraContext();
    const result = await context.client.analyzeTransaction(req.body?.transaction);
    const riskAssessment = result?.risk_assessment;
    if (!riskAssessment || typeof riskAssessment !== "object") {
      throw new DemoError("The Tracera response did not include a risk assessment.", 502);
    }

    let alertLookup = { status: "not_applicable" };
    if (riskAssessment.risk_level === "high") {
      try {
        const alerts = await requestBackend(context, "/alerts/?status=open&limit=100");
        if (!Array.isArray(alerts)) {
          throw new DemoError("Tracera returned an unexpected alerts response.", 502);
        }
        const alert = alerts.find(
          (item) => item.transaction_ref === result.transaction_id,
        );
        alertLookup = alert
          ? { status: "found", alert }
          : {
              status: "not_found",
              message: "No matching open alert was returned by Tracera.",
            };
      } catch (error) {
        alertLookup = { status: "unavailable", message: error.message };
      }
    }

    res.json({ result, alertLookup });
  } catch (error) {
    sendError(res, error);
  }
});

if (require.main === module) {
  app.listen(port, "127.0.0.1", () => {
    console.log(`Northstar banking workspace listening at http://127.0.0.1:${port}`);
  });
}

module.exports = { app };
