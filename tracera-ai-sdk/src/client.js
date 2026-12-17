"use strict";

const {
  TraceraAPIError,
  TraceraNetworkError,
  TraceraTimeoutError,
  TraceraValidationError,
} = require("./errors");

const DEFAULT_TIMEOUT_MS = 10_000;

function requireText(value, field, maxLength) {
  if (typeof value !== "string" || value.trim().length === 0) {
    throw new TraceraValidationError(`${field} must be a non-empty string.`);
  }
  const cleaned = value.trim();
  if (cleaned.length > maxLength) {
    throw new TraceraValidationError(`${field} must be at most ${maxLength} characters.`);
  }
  return cleaned;
}

function optionalText(value, field, maxLength) {
  if (value === undefined || value === null || value === "") return undefined;
  return requireText(value, field, maxLength);
}

function optionalNumber(value, field, { integer = false } = {}) {
  if (value === undefined || value === null) return undefined;
  if (
    typeof value !== "number" ||
    !Number.isFinite(value) ||
    value < 0 ||
    (integer && !Number.isSafeInteger(value))
  ) {
    const qualifier = integer ? "a non-negative safe integer" : "a finite non-negative number";
    throw new TraceraValidationError(`${field} must be ${qualifier}.`);
  }
  return value;
}

function normalizeTransaction(transaction) {
  if (!transaction || typeof transaction !== "object" || Array.isArray(transaction)) {
    throw new TraceraValidationError("transaction must be an object.");
  }

  const transactionType = transaction.transactionType ?? transaction.type;
  const body = {
    transaction_id: requireText(transaction.transactionId, "transactionId", 128),
    transaction_type: requireText(transactionType, "transactionType", 32).toUpperCase(),
    amount: optionalNumber(transaction.amount, "amount"),
  };
  if (body.amount === undefined) {
    throw new TraceraValidationError("amount is required.");
  }

  const optionalFields = [
    ["step", optionalNumber(transaction.step, "step", { integer: true })],
    ["name_orig", optionalText(transaction.sender, "sender", 128)],
    ["name_dest", optionalText(transaction.receiver, "receiver", 128)],
    ["old_balance_org", optionalNumber(transaction.oldBalanceOrg, "oldBalanceOrg")],
    ["new_balance_orig", optionalNumber(transaction.newBalanceOrig, "newBalanceOrig")],
    ["old_balance_dest", optionalNumber(transaction.oldBalanceDest, "oldBalanceDest")],
    ["new_balance_dest", optionalNumber(transaction.newBalanceDest, "newBalanceDest")],
  ];
  for (const [key, value] of optionalFields) {
    if (value !== undefined) body[key] = value;
  }

  if (transaction.createdAt !== undefined && transaction.createdAt !== null) {
    let createdAt = transaction.createdAt;
    if (createdAt instanceof Date) {
      if (Number.isNaN(createdAt.getTime())) {
        throw new TraceraValidationError("createdAt must be a valid date or ISO-8601 string.");
      }
      createdAt = createdAt.toISOString();
    }
    if (typeof createdAt !== "string" || Number.isNaN(Date.parse(createdAt))) {
      throw new TraceraValidationError("createdAt must be a valid date or ISO-8601 string.");
    }
    body.created_at = createdAt;
  }

  return body;
}

function apiErrorMessage(body, status) {
  const detail = body && body.detail;
  if (typeof detail === "string") return detail;
  if (detail && typeof detail.message === "string") return detail.message;
  return `Tracera API request failed with status ${status}.`;
}

class TraceraAI {
  constructor({ baseURL, accessToken, timeoutMs = DEFAULT_TIMEOUT_MS } = {}) {
    if (typeof baseURL !== "string" || baseURL.trim() === "") {
      throw new TraceraValidationError("baseURL is required.");
    }
    let url;
    try {
      url = new URL(baseURL.trim());
    } catch (cause) {
      throw new TraceraValidationError("baseURL must be a valid absolute URL.", { cause });
    }
    if (!["http:", "https:"].includes(url.protocol) || url.username || url.password) {
      throw new TraceraValidationError("baseURL must use HTTP(S) and must not contain credentials.");
    }
    if (url.search || url.hash) {
      throw new TraceraValidationError("baseURL must not contain a query string or fragment.");
    }
    const pathname = url.pathname.replace(/\/+$/, "");
    if (!/\/api$/i.test(pathname)) url.pathname = `${pathname}/api`;
    else url.pathname = pathname;

    if (!Number.isSafeInteger(timeoutMs) || timeoutMs < 1) {
      throw new TraceraValidationError("timeoutMs must be a positive safe integer.");
    }
    if (accessToken !== undefined && (typeof accessToken !== "string" || !accessToken.trim())) {
      throw new TraceraValidationError("accessToken must be a non-empty string when provided.");
    }

    this.baseURL = url.toString().replace(/\/$/, "");
    this.timeoutMs = timeoutMs;
    this.accessToken = accessToken ? accessToken.trim() : undefined;
  }

  async login({ email, password } = {}) {
    if (typeof password !== "string" || password.length === 0 || password.length > 128) {
      throw new TraceraValidationError("password must be a non-empty string of at most 128 characters.");
    }
    const payload = {
      email: requireText(email, "email", 320),
      password,
    };
    const result = await this._request("/auth/login", {
      method: "POST",
      body: payload,
      authenticate: false,
    });
    if (
      !result ||
      typeof result.access_token !== "string" ||
      result.token_type?.toLowerCase() !== "bearer"
    ) {
      throw new TraceraAPIError("The Tracera login response did not contain a bearer token.");
    }
    this.accessToken = result.access_token;
    return result;
  }

  async analyzeTransaction(transaction) {
    const body = normalizeTransaction(transaction);
    return this._request("/transactions/ingest", { method: "POST", body });
  }

  async getRiskAssessment(transactionId) {
    const id = requireText(transactionId, "transactionId", 128);
    return this._request(`/predictions/${encodeURIComponent(id)}`, { method: "GET" });
  }

  async _request(path, { method, body, authenticate = true }) {
    const headers = { Accept: "application/json" };
    if (body !== undefined) headers["Content-Type"] = "application/json";
    if (authenticate && this.accessToken) {
      headers.Authorization = `Bearer ${this.accessToken}`;
    }

    const controller = new AbortController();
    let timedOut = false;
    const timer = setTimeout(() => {
      timedOut = true;
      controller.abort();
    }, this.timeoutMs);

    try {
      const response = await fetch(`${this.baseURL}${path}`, {
        method,
        headers,
        body: body === undefined ? undefined : JSON.stringify(body),
        signal: controller.signal,
      });
      const responseText = await response.text();
      let result;
      if (responseText) {
        try {
          result = JSON.parse(responseText);
        } catch (cause) {
          throw new TraceraAPIError(
            `Tracera API returned invalid JSON (status ${response.status}).`,
            { status: response.status, cause },
          );
        }
      }
      if (!response.ok) {
        throw new TraceraAPIError(apiErrorMessage(result, response.status), {
          status: response.status,
          details: result?.detail ?? result,
        });
      }
      return result;
    } catch (cause) {
      if (cause instanceof TraceraAPIError) throw cause;
      if (timedOut) {
        throw new TraceraTimeoutError(`Tracera API request timed out after ${this.timeoutMs} ms.`, { cause });
      }
      throw new TraceraNetworkError("Could not reach the Tracera API.", { cause });
    } finally {
      clearTimeout(timer);
    }
  }
}

module.exports = TraceraAI;
