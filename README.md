# Tracera AI — Financial Fraud & Transaction Anomaly Intelligence

Tracera AI is an educational investigation workspace for transaction behavior analysis, fraud-pattern screening, anomaly detection, risk scoring, account-network exploration, explainable investigations, alerts, reports and a contextual assistant. It is a rebrand and enhancement of the supplied integrated codebase—not a copy of the competitor's EcoVision project.

## Quick start (Windows)
1. Install Python 3.11+, Node.js 20+, and Git (optional).
2. In the repository root, create a local authentication signing key once: `if (-not (Test-Path .env)) { python -c "import secrets; print('SECRET_KEY=' + secrets.token_urlsafe(48))" | Set-Content -Encoding ascii .env }`.
3. Open this folder in VS Code.
4. Backend terminal: `cd backend`, `python -m venv .venv`, `.\.venv\Scripts\Activate.ps1`, `pip install -r requirements.txt`, then `python -m uvicorn app.main:app --reload`.
5. Frontend terminal: `cd frontend`, `npm install`, `npm run dev`.
6. Visit the Vite URL (normally http://localhost:5173). Backend API docs: http://127.0.0.1:8000/docs.

New registration supports analyst or investigator. Use synthetic or authorised data only. The model is a prototype and not a banking decision engine. Configure secrets in an environment file before use beyond local demo.

## Included capabilities
Transaction monitoring/import, risk analysis, explainable risk investigations, anomaly signals, graph/network exploration, alerts, cases, reports, contextual chatbot, authentication and persisted profiles.
