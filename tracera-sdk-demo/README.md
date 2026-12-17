# Northstar Banking | Tracera Integration

A local Express banking-workspace prototype showing how a third-party application can install and call the published Tracera AI SDK. The browser talks only to the Express server; the server keeps the Tracera bearer token private and sends transactions through the SDK.

> This is an integration prototype, not a production banking or payment application. Submitting a transaction persists it on the configured Tracera backend. Use only a development backend and synthetic/sample data.

## What the application provides

- Installs and imports `@hannajasmine/tracera-ai-sdk@1.0.0-alpha.1`.
- Shows editable sample transfer and payment inputs.
- On explicit submission, sends the transaction through `TraceraAI.analyzeTransaction()`.
- Displays the risk score, fraud probability, classification, risk level, explanation, and recommended action returned by Tracera.
- Shows actual open alert records from the documented `GET /api/alerts/` endpoint. The published SDK does not expose an alerts method, so the Express server calls that documented endpoint directly using the same bearer token.
- Reports connection, authentication, validation, and backend errors without creating placeholder results.

There are no preset AI scores. Sample transaction inputs are only sample inputs; the result depends on the connected backend model and its stored data.

## Architecture

For an analysis request, the browser sends transaction fields to the local Express route `POST /api/analyze`. The Express server calls `TraceraAI.analyzeTransaction()` from the published SDK, which sends the authenticated request to Tracera's existing `POST /api/transactions/ingest` API. Tracera stores the transaction, runs its existing assessment, and returns the result through the SDK to the demo. This does not add a separate model or database.

```mermaid
flowchart LR
  U["Banking user"]
  UI["Dashboard<br/>HTML, CSS, browser JS"]
  APP["Express server<br/>localhost only"]
  SDK["Published Node SDK<br/>@hannajasmine/tracera-ai-sdk"]
  API["Tracera FastAPI<br/>/api"]
  MODEL["Trained fraud model<br/>+ risk assessment"]
  DB[("Tracera database")]
  ALERT["Documented alerts API<br/>GET /api/alerts/"]

  U --> UI
  UI -->|"POST /api/analyze"| APP
  APP -->|"analyzeTransaction"| SDK
  SDK -->|"Bearer token · POST /transactions/ingest"| API
  API --> MODEL
  MODEL --> DB
  API -->|"risk assessment response"| SDK
  SDK --> APP
  APP -->|"GET /alerts/ with Bearer token<br/>(SDK has no alerts method)"| ALERT
  ALERT --> DB
  APP --> UI
```

## Requirements

- Node.js 18 or later.
- A reachable Tracera backend with its trained model artifact available.
- A valid Tracera bearer access token for a role allowed to ingest transactions (analyst or admin).

The backend uses bearer-token authentication, not API keys. The token stays in the Express server's environment and is never sent to browser JavaScript.

## Install

From this directory:

```sh
npm install @hannajasmine/tracera-ai-sdk
npm install express dotenv
```

The local application's npm package name is `tracera-sdk-demo`; it is private and is not the SDK package.

## Configure

Copy the safe example environment file and edit the local copy:

```powershell
Copy-Item .env.example .env
```

Set `TRACERA_BASE_URL` to the backend origin (`http://127.0.0.1:8001` for the supplied local startup command) and `TRACERA_ACCESS_TOKEN` to a valid bearer token. The SDK appends `/api` to the origin. The API guide has examples on port `8000`; use the port your backend is actually listening on. Do not commit `.env`. The included `.gitignore` excludes it.

Obtain a token from the backend's public login route, `POST /api/auth/login`, using an account provisioned for Tracera. The response includes `access_token`; set that value as `TRACERA_ACCESS_TOKEN`. The backend expects it on protected requests as `Authorization: Bearer <access_token>`. The application never sends the token to browser code. Transaction ingestion requires an analyst or admin role.

The backend also requires a private `SECRET_KEY` of at least 32 characters to sign access tokens. It reads this setting from the Tracera project-root `.env` when the backend starts. Keep that file local and restart the backend after changing the key. The repository ignores `.env` files.

Alternatively, set these variables in the terminal without creating a `.env` file:

```powershell
$env:TRACERA_BASE_URL = "http://127.0.0.1:8001"
$env:TRACERA_ACCESS_TOKEN = "<your-development-bearer-token>"
```

## Run

```sh
npm start
```

Open [http://127.0.0.1:3000](http://127.0.0.1:3000). The page checks authenticated connectivity using `GET /api/auth/me`, loads recent transactions from `GET /api/transactions/live`, and loads alerts from `GET /api/alerts/`. The SDK handles transaction ingestion and saved risk retrieval; the Express server uses the documented transaction-history and alert routes because the published SDK does not expose list methods. If the backend is unreachable, the token is invalid, or the environment is incomplete, the dashboard displays an error; it does not display fake scores.

Choose a sample transaction, review its fields, then explicitly select **Send for analysis**. The app uses the SDK's `analyzeTransaction()` method, which posts to `POST /api/transactions/ingest`. The backend stores the transaction and returns the actual assessment. Reusing an ID can return an existing assessment because backend ingestion is idempotent; the sample buttons generate a new ID. The SDK's `getRiskAssessment()` method retrieves a saved score from `GET /api/predictions/{transaction_id}`.

### Results and alerts

The dashboard displays the backend's `overall_risk_score` (0–100), `fraud_probability` (0–1, shown as a percentage), `model_classification`, `risk_level`, explanation, and recommended action.

The history panel displays the latest transactions returned by Tracera, including amount and any saved assessment. Records without an assessment are shown as pending; the application does not invent a score.

For a `high` risk assessment, the backend's ingestion route creates an open analyst alert. The SDK response itself does not contain an alert record. The Express application therefore requests the documented `/api/alerts/` route and matches a returned record by `transaction_ref`. If the lookup fails or finds no matching record, the dashboard says so; it does not claim an alert was received.

## Verify the application

```sh
npm test
```

These tests verify the local Express app reports missing Tracera configuration and does not fabricate an analysis result. They do not prove a live backend integration. A successful integration check requires submitting a sample to a reachable backend and seeing its actual response.

## Troubleshooting

- **HTTP 401:** The bearer token may be expired or invalid. Log in again and update the server-side `TRACERA_ACCESS_TOKEN`.
- **Login returns HTTP 503 mentioning `SECRET_KEY`:** Set a random backend signing key in the project-root `.env`, then restart FastAPI. Do not put that key in browser code or source control.
- **Analysis returns HTTP 503:** Tracera may not have a usable fraud-model artifact. When the backend reports `stored: true`, the transaction was saved but has no assessment; the dashboard reports this without inventing a score.
- **Dashboard reports a connection failure:** Confirm `TRACERA_BASE_URL` matches the backend's listening port and that the backend health endpoint responds.

## Capabilities and limitations

**Available in this prototype**

- Server-side installation/import of the published SDK.
- Authenticated transaction ingestion and risk-result display, when a backend is configured.
- Read-only recent transaction history through the backend's documented `GET /api/transactions/live` route.
- Read-only display of actual open alert records through the documented backend API.
- Clear connection and backend error reporting.

**Not implemented or not claimed**

- No integration with a real bank, payment processor, card network, or production transaction stream.
- No payment authorization, blocking, account actions, webhooks, streaming, or SDK alert-management method.
- No fake or hard-coded fraud predictions. Example transaction data has no expected classification.
- The backend score is a human-review signal, not proof of fraud. Model availability and anomaly-history requirements remain backend-dependent.
- The sample uses a local development bearer token and is not hardened for deployment, multi-user access, rate limiting, or production secrets management.

## Files

```text
tracera-sdk-demo/
├── public/
│   ├── app.js
│   ├── index.html
│   └── styles.css
├── tests/
│   └── app.test.js
├── .env.example
├── .gitignore
├── package.json
├── package-lock.json   # generated by npm install
├── README.md
└── server.js
```
