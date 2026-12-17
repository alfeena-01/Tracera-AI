# Tracera AI SDK

An experimental, initial Node.js SDK prototype for sending transactions to the Tracera AI backend and retrieving its saved risk assessments.

Tracera AI is a hackathon financial transaction monitoring and investigation platform. Its backend combines a trained PaySim fraud-classification model with a separate anomaly signal and exposes analyst-oriented REST endpoints. The SDK is a thin integration client: it does not contain or imitate the fraud model.

## Status

This is an alpha prototype, not a production-ready banking integration. It requires a reachable Tracera FastAPI service, an account with an allowed role, and the backend's trained model artifact. Scores are decision-support signals, not proof of fraud or authorization to decline payments or restrict accounts.

## Install

Install the published package:

```sh
npm install @hannajasmine/tracera-ai-sdk@1.0.0-alpha.1
```

The package name in this repository uses the `hannajasmine` npm scope.

## How it connects to the Tracera project

The SDK is an HTTP client for the existing Tracera FastAPI backend. It does not connect to SQLite directly or run a second fraud model. For the local project setup, use the backend origin `http://127.0.0.1:8001`; the SDK adds `/api` and calls the routes already implemented by Tracera.

The request path is:

1. Your server creates a `TraceraAI` client with the backend URL and a Tracera bearer token.
2. Your server calls `analyzeTransaction(transaction)`.
3. The SDK maps its JavaScript fields to the FastAPI request schema and sends `POST /api/transactions/ingest`.
4. Tracera authenticates the user, stores the transaction, runs its existing assessment pipeline, and returns the assessment.

The demo in [`../tracera-sdk-demo/`](../tracera-sdk-demo/) shows this server-side integration. Its browser calls the demo's `POST /api/analyze`; Express calls the SDK. The browser never receives the Tracera token.

| SDK field | Tracera API field |
|---|---|
| `transactionId` | `transaction_id` |
| `transactionType` | `transaction_type` |
| `sender` | `name_orig` |
| `receiver` | `name_dest` |
| `oldBalanceOrg` | `old_balance_org` |
| `newBalanceOrig` | `new_balance_orig` |
| `oldBalanceDest` | `old_balance_dest` |
| `newBalanceDest` | `new_balance_dest` |

`getRiskAssessment(transactionId)` retrieves an existing result from `GET /api/predictions/{transaction_id}`. It does not submit or re-analyze a transaction.

## Configure and authenticate

The backend authenticates with an expiring signed bearer token; it does not implement API keys. Supply an existing token using `accessToken`, or use the SDK's `login` helper to obtain one. Tokens are held in memory by the client instance only.

`baseURL` may be the backend origin (for example `http://127.0.0.1:8001` for the local Tracera setup) or the API root ending in `/api`. The SDK uses the API routes under `/api`.

```js
const TraceraAI = require("@hannajasmine/tracera-ai-sdk");

const tracera = new TraceraAI({
  baseURL: process.env.TRACERA_BASE_URL,
  accessToken: process.env.TRACERA_ACCESS_TOKEN,
  timeoutMs: 10_000,
});
```

Or log in with an analyst/investigator/admin account provisioned by the backend:

```js
const tracera = new TraceraAI({
  baseURL: process.env.TRACERA_BASE_URL,
});

await tracera.login({
  email: process.env.TRACERA_EMAIL,
  password: process.env.TRACERA_PASSWORD,
});
```

Never commit credentials or tokens. Public registration creates analyst accounts on the backend; see the backend API documentation for deployment and account setup.

## Analyze a transaction

The SDK submits to `POST /api/transactions/ingest`. That endpoint persists the event and runs the existing Tracera assessment. `transactionId`, `transactionType` and `amount` are required by the backend contract. Sender/receiver IDs and balance fields are optional at the API boundary, but supplying actual balance context is recommended because balances are model inputs. The SDK does not invent missing values.

```js
const result = await tracera.analyzeTransaction({
  transactionId: "TXN001",
  transactionType: "TRANSFER",
  amount: 50_000,
  sender: "USER001",
  receiver: "USER002",
  oldBalanceOrg: 60_000,
  newBalanceOrig: 10_000,
  oldBalanceDest: 1_000,
  newBalanceDest: 51_000,
});

console.log(result.analysis_status);
console.log(result.risk_assessment.overall_risk_score); // 0–100
console.log(result.risk_assessment.fraud_probability); // 0–1
console.log(result.risk_assessment.risk_level); // low, medium, high
console.log(result.risk_assessment.recommended_action);
```

The response is the backend's original JSON, including `inserted`, `duplicate`, `analysis_status`, and `risk_assessment`. A duplicate transaction ID is not inserted again; the existing assessment is returned. A high-risk result can create an analyst alert on the backend. Do not treat `model_classification` or `risk_level` as a confirmed fraud finding or automate customer-impacting actions from them.

## Retrieve an assessment

```js
const assessment = await tracera.getRiskAssessment("TXN001");
console.log(assessment.overall_risk_score);
```

This calls `GET /api/predictions/{transaction_id}` and retrieves a previously saved assessment. It does not initiate a new analysis.

## API communication and access

| SDK method | Backend route | Purpose |
|---|---|---|
| `login({ email, password })` | `POST /api/auth/login` | Get a bearer token |
| `analyzeTransaction(transaction)` | `POST /api/transactions/ingest` | Persist and assess an external transaction |
| `getRiskAssessment(transactionId)` | `GET /api/predictions/{transaction_id}` | Retrieve a saved assessment |

Protected transaction operations require an active backend user with an appropriate role. A backend API key option is intentionally not exposed because the existing backend does not support API-key authentication.

## Errors and timeouts

Requests have a configurable timeout (`timeoutMs`, 10 seconds by default) and use the Node.js built-in `fetch` (Node.js 18+). Errors are surfaced as:

- `TraceraValidationError` for invalid SDK configuration or transaction input.
- `TraceraAPIError` for non-success HTTP responses; includes `status` and backend `details`.
- `TraceraTimeoutError` when the request exceeds the configured timeout.
- `TraceraNetworkError` when the backend cannot be reached.

```js
const {
  TraceraAPIError,
  TraceraTimeoutError,
} = require("@hannajasmine/tracera-ai-sdk");

try {
  await tracera.analyzeTransaction(transaction);
} catch (error) {
  if (error instanceof TraceraAPIError && error.status === 401) {
    console.error("Check the Tracera bearer token.");
  } else if (error instanceof TraceraTimeoutError) {
    console.error("The Tracera API timed out.");
  } else {
    throw error;
  }
}
```

## Architecture

This package is a small CommonJS HTTP client. It validates and maps SDK transaction fields to the existing FastAPI schema, sends authenticated JSON requests, applies an abort-based timeout, and returns backend response bodies without fabricating or re-scoring results. The fraud model and data remain on the Tracera backend.

## Known limitations

- The backend currently authenticates with user bearer tokens, not API keys or service credentials.
- Transaction ingestion requires a transaction type in addition to the abbreviated fields in the initial integration idea.
- Balances and transaction step are optional to the API but are valuable model inputs; omitted model fields are treated as zero by the backend.
- Risk analysis returns HTTP 503 if the model artifact is missing or incompatible. Anomaly analysis may report insufficient history.
- SDK calls persist transaction records on the configured backend. Do not send sensitive production data to an unreviewed deployment.
- The project has no production certification, rate limiting, MFA, token revocation, audit-grade logging, or completed security review.
- This prototype has no streaming, batch-ingestion helper, webhook, retry policy, or browser support.

## Development

```sh
npm test
npm pack --dry-run
npm pack
```

Tests use Node's built-in test runner and stub HTTP responses; they do not represent a production model evaluation. `examples/basic-usage.js` expects `TRACERA_BASE_URL` and `TRACERA_ACCESS_TOKEN` in the environment.

## License

The SDK files are released under the MIT License. This license applies to `tracera-ai-sdk/`; it does not relicense other files in the Tracera AI repository.

## Project

Source: [github.com/alfeena-01/Tracera-AI](https://github.com/alfeena-01/Tracera-AI)
