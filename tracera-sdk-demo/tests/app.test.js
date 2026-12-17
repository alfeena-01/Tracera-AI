"use strict";

const assert = require("node:assert/strict");
const test = require("node:test");
const { app } = require("../server");

async function withServer(run) {
  const server = app.listen(0, "127.0.0.1");
  await new Promise((resolve) => server.once("listening", resolve));
  try {
    const address = server.address();
    await run(`http://127.0.0.1:${address.port}`);
  } finally {
    await new Promise((resolve, reject) => {
      server.close((error) => error ? reject(error) : resolve());
    });
  }
}

test("unconfigured status reports a clear connection error", async () => {
  const oldBaseURL = process.env.TRACERA_BASE_URL;
  const oldToken = process.env.TRACERA_ACCESS_TOKEN;
  delete process.env.TRACERA_BASE_URL;
  delete process.env.TRACERA_ACCESS_TOKEN;
  try {
    await withServer(async (baseURL) => {
      const response = await fetch(`${baseURL}/api/status`);
      const body = await response.json();
      assert.equal(response.status, 503);
      assert.equal(body.connected, undefined);
      assert.match(body.error, /not configured/i);
    });
  } finally {
    if (oldBaseURL === undefined) delete process.env.TRACERA_BASE_URL;
    else process.env.TRACERA_BASE_URL = oldBaseURL;
    if (oldToken === undefined) delete process.env.TRACERA_ACCESS_TOKEN;
    else process.env.TRACERA_ACCESS_TOKEN = oldToken;
  }
});

test("unconfigured analysis returns an error and no fabricated result", async () => {
  const oldBaseURL = process.env.TRACERA_BASE_URL;
  const oldToken = process.env.TRACERA_ACCESS_TOKEN;
  delete process.env.TRACERA_BASE_URL;
  delete process.env.TRACERA_ACCESS_TOKEN;
  try {
    await withServer(async (baseURL) => {
      const response = await fetch(`${baseURL}/api/analyze`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          transaction: {
            transactionId: "DEMO-TEST",
            transactionType: "TRANSFER",
            amount: 25,
          },
        }),
      });
      const body = await response.json();
      assert.equal(response.status, 503);
      assert.match(body.error, /not configured/i);
      assert.equal(body.result, undefined);
    });
  } finally {
    if (oldBaseURL === undefined) delete process.env.TRACERA_BASE_URL;
    else process.env.TRACERA_BASE_URL = oldBaseURL;
    if (oldToken === undefined) delete process.env.TRACERA_ACCESS_TOKEN;
    else process.env.TRACERA_ACCESS_TOKEN = oldToken;
  }
});

test("history exposes only selected real backend fields and keeps the token server-side", async () => {
  const oldBaseURL = process.env.TRACERA_BASE_URL;
  const oldToken = process.env.TRACERA_ACCESS_TOKEN;
  const oldFetch = global.fetch;
  process.env.TRACERA_BASE_URL = "http://tracera.local";
  process.env.TRACERA_ACCESS_TOKEN = "server-only-test-token";
  global.fetch = async (url, options) => {
    if (!String(url).startsWith("http://tracera.local/")) {
      return oldFetch(url, options);
    }
    assert.equal(url, "http://tracera.local/api/transactions/live?limit=10");
    assert.equal(options.headers.Authorization, "Bearer server-only-test-token");
    return new Response(JSON.stringify([{
      transaction_id: "SYNTHETIC-001",
      transaction_type: "TRANSFER",
      amount: 25,
      created_at: "2026-01-01T00:00:00Z",
      name_orig: "PRIVATE-ACCOUNT",
      risk_assessment: {
        overall_risk_score: 18.5,
        risk_level: "low",
        fraud_probability: 0.02,
      },
    }]), {
      status: 200,
      headers: { "Content-Type": "application/json" },
    });
  };
  try {
    await withServer(async (baseURL) => {
      const response = await fetch(`${baseURL}/api/history`);
      const body = await response.json();
      assert.equal(response.status, 200);
      assert.deepEqual(body, {
        transactions: [{
          transactionId: "SYNTHETIC-001",
          transactionType: "TRANSFER",
          amount: 25,
          createdAt: "2026-01-01T00:00:00Z",
          riskAssessment: {
            overallRiskScore: 18.5,
            riskLevel: "low",
            fraudProbability: 0.02,
          },
        }],
      });
      assert.equal(JSON.stringify(body).includes("server-only-test-token"), false);
      assert.equal(JSON.stringify(body).includes("PRIVATE-ACCOUNT"), false);
    });
  } finally {
    global.fetch = oldFetch;
    if (oldBaseURL === undefined) delete process.env.TRACERA_BASE_URL;
    else process.env.TRACERA_BASE_URL = oldBaseURL;
    if (oldToken === undefined) delete process.env.TRACERA_ACCESS_TOKEN;
    else process.env.TRACERA_ACCESS_TOKEN = oldToken;
  }
});

test("history forwards backend authentication errors", async () => {
  const oldBaseURL = process.env.TRACERA_BASE_URL;
  const oldToken = process.env.TRACERA_ACCESS_TOKEN;
  const oldFetch = global.fetch;
  process.env.TRACERA_BASE_URL = "http://tracera.local";
  process.env.TRACERA_ACCESS_TOKEN = "expired-test-token";
  global.fetch = async (url, options) => {
    if (!String(url).startsWith("http://tracera.local/")) {
      return oldFetch(url, options);
    }
    return new Response(
      JSON.stringify({ detail: "Authentication required or session expired." }),
      { status: 401, headers: { "Content-Type": "application/json" } },
    );
  };
  try {
    await withServer(async (baseURL) => {
      const response = await fetch(`${baseURL}/api/history`);
      const body = await response.json();
      assert.equal(response.status, 401);
      assert.equal(body.error, "Authentication required or session expired.");
    });
  } finally {
    global.fetch = oldFetch;
    if (oldBaseURL === undefined) delete process.env.TRACERA_BASE_URL;
    else process.env.TRACERA_BASE_URL = oldBaseURL;
    if (oldToken === undefined) delete process.env.TRACERA_ACCESS_TOKEN;
    else process.env.TRACERA_ACCESS_TOKEN = oldToken;
  }
});

test("model-unavailable responses preserve stored transaction status without a risk result", async () => {
  const oldBaseURL = process.env.TRACERA_BASE_URL;
  const oldToken = process.env.TRACERA_ACCESS_TOKEN;
  const oldFetch = global.fetch;
  process.env.TRACERA_BASE_URL = "http://tracera.local";
  process.env.TRACERA_ACCESS_TOKEN = "server-only-test-token";
  global.fetch = async (url, options) => {
    if (!String(url).startsWith("http://tracera.local/")) {
      return oldFetch(url, options);
    }
    assert.equal(url, "http://tracera.local/api/transactions/ingest");
    assert.equal(options.headers.Authorization, "Bearer server-only-test-token");
    return new Response(JSON.stringify({
      detail: {
        message: "Fraud model is unavailable.",
        transaction_id: "SYNTHETIC-STORED-001",
        stored: true,
      },
    }), {
      status: 503,
      headers: { "Content-Type": "application/json" },
    });
  };
  try {
    await withServer(async (baseURL) => {
      const response = await fetch(`${baseURL}/api/analyze`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          transaction: {
            transactionId: "SYNTHETIC-STORED-001",
            transactionType: "TRANSFER",
            amount: 25,
          },
        }),
      });
      const body = await response.json();
      assert.equal(response.status, 503);
      assert.equal(body.error, "Fraud model is unavailable.");
      assert.equal(body.transactionStored, true);
      assert.equal(body.transactionId, "SYNTHETIC-STORED-001");
      assert.equal(body.riskAssessment, undefined);
      assert.equal(body.result, undefined);
    });
  } finally {
    global.fetch = oldFetch;
    if (oldBaseURL === undefined) delete process.env.TRACERA_BASE_URL;
    else process.env.TRACERA_BASE_URL = oldBaseURL;
    if (oldToken === undefined) delete process.env.TRACERA_ACCESS_TOKEN;
    else process.env.TRACERA_ACCESS_TOKEN = oldToken;
  }
});
