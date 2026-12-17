"use strict";

const assert = require("node:assert/strict");
const test = require("node:test");
const TraceraAI = require("../src");

function jsonResponse(status, body) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

test("CommonJS import exports the client and typed errors", () => {
  assert.equal(typeof TraceraAI, "function");
  assert.equal(typeof TraceraAI.TraceraAPIError, "function");
  const client = new TraceraAI({ baseURL: "https://tracera.example" });
  assert.equal(client.baseURL, "https://tracera.example/api");
});

test("analyzeTransaction validates required values before sending", async () => {
  const client = new TraceraAI({ baseURL: "http://localhost:8000", accessToken: "test-token" });
  await assert.rejects(
    client.analyzeTransaction({ transactionId: "TXN001", amount: 10 }),
    { name: "TraceraValidationError", message: /transactionType/ },
  );
  await assert.rejects(
    client.analyzeTransaction({
      transactionId: "TXN001",
      transactionType: "TRANSFER",
      amount: Number.NaN,
    }),
    { name: "TraceraValidationError" },
  );
});

test("analyzeTransaction maps SDK fields to the real API and returns its assessment", async (t) => {
  const previousFetch = global.fetch;
  t.after(() => { global.fetch = previousFetch; });
  let request;
  const responseBody = {
    transaction_id: "TXN001",
    inserted: true,
    analysis_status: "complete",
    risk_assessment: { overall_risk_score: 82.4, risk_level: "high" },
  };
  global.fetch = async (url, options) => {
    request = { url, options };
    return jsonResponse(200, responseBody);
  };

  const client = new TraceraAI({ baseURL: "http://localhost:8000/api/", accessToken: "token" });
  const result = await client.analyzeTransaction({
    transactionId: "TXN001",
    transactionType: "transfer",
    amount: 50_000,
    sender: "USER001",
    receiver: "USER002",
    oldBalanceOrg: 60_000,
    newBalanceOrig: 10_000,
  });

  assert.equal(request.url, "http://localhost:8000/api/transactions/ingest");
  assert.equal(request.options.headers.Authorization, "Bearer token");
  assert.deepEqual(JSON.parse(request.options.body), {
    transaction_id: "TXN001",
    transaction_type: "TRANSFER",
    amount: 50_000,
    name_orig: "USER001",
    name_dest: "USER002",
    old_balance_org: 60_000,
    new_balance_orig: 10_000,
  });
  assert.deepEqual(result, responseBody);
});

test("login obtains a backend bearer token and prediction retrieval uses it", async (t) => {
  const previousFetch = global.fetch;
  t.after(() => { global.fetch = previousFetch; });
  const calls = [];
  global.fetch = async (url, options) => {
    calls.push({ url, options });
    return calls.length === 1
      ? jsonResponse(200, { access_token: "issued-token", token_type: "bearer", user: { role: "analyst" } })
      : jsonResponse(200, { transaction_id: "TXN001", risk_level: "low" });
  };

  const client = new TraceraAI({ baseURL: "http://localhost:8000" });
  await client.login({ email: "analyst@example.com", password: "example-password" });
  const result = await client.getRiskAssessment("TXN001");

  assert.equal(calls[0].url, "http://localhost:8000/api/auth/login");
  assert.equal(calls[1].url, "http://localhost:8000/api/predictions/TXN001");
  assert.equal(calls[1].options.headers.Authorization, "Bearer issued-token");
  assert.equal(result.risk_level, "low");
});

test("HTTP errors preserve status and backend detail", async (t) => {
  const previousFetch = global.fetch;
  t.after(() => { global.fetch = previousFetch; });
  global.fetch = async () => jsonResponse(401, { detail: "Authentication required." });

  const client = new TraceraAI({ baseURL: "http://localhost:8000" });
  await assert.rejects(client.getRiskAssessment("TXN001"), (error) => {
    assert.equal(error.name, "TraceraAPIError");
    assert.equal(error.status, 401);
    assert.equal(error.message, "Authentication required.");
    return true;
  });
});

test("request timeout raises a distinct error", async (t) => {
  const previousFetch = global.fetch;
  t.after(() => { global.fetch = previousFetch; });
  global.fetch = (_url, { signal }) => new Promise((_resolve, reject) => {
    signal.addEventListener("abort", () => {
      const error = new Error("Aborted");
      error.name = "AbortError";
      reject(error);
    });
  });

  const client = new TraceraAI({ baseURL: "http://localhost:8000", timeoutMs: 5 });
  await assert.rejects(client.getRiskAssessment("TXN001"), {
    name: "TraceraTimeoutError",
    message: /timed out/,
  });
});

test("request timeout includes reading the response body", async (t) => {
  const previousFetch = global.fetch;
  t.after(() => { global.fetch = previousFetch; });
  global.fetch = async (_url, { signal }) => ({
    ok: true,
    status: 200,
    text: () => new Promise((_resolve, reject) => {
      signal.addEventListener("abort", () => reject(new Error("Body read aborted")));
    }),
  });

  const client = new TraceraAI({ baseURL: "http://localhost:8000", timeoutMs: 5 });
  await assert.rejects(client.getRiskAssessment("TXN001"), {
    name: "TraceraTimeoutError",
    message: /timed out/,
  });
});

test("network failures use a typed error", async (t) => {
  const previousFetch = global.fetch;
  t.after(() => { global.fetch = previousFetch; });
  global.fetch = async () => { throw new TypeError("fetch failed"); };

  const client = new TraceraAI({ baseURL: "http://localhost:8000" });
  await assert.rejects(client.getRiskAssessment("TXN001"), {
    name: "TraceraNetworkError",
    message: /Could not reach/,
  });
});

test("invalid base URLs and transaction IDs are rejected", async () => {
  assert.throws(() => new TraceraAI({ baseURL: "/api" }), { name: "TraceraValidationError" });
  const client = new TraceraAI({ baseURL: "http://localhost:8000" });
  await assert.rejects(client.getRiskAssessment(" "), { name: "TraceraValidationError" });
});
