# Tracera Integrated Modules

## Main application
`backend/app/main.py` remains the single FastAPI entry point and the existing React dashboard remains the main frontend.
The existing Tracera chatbot is already present in `frontend/src/components/TraceraChatbot.jsx` and its main API is
`POST /api/chat` (with transaction context lookup in the Tracera database).

## SafePay1
SafePay1 backend source is preserved under `backend/extensions/safepay1_source/` so its fraud, emergency,
history, language, voice and transaction-ML work is retained without replacing the original Tracera API.
These files are kept namespaced because they were written as a second standalone FastAPI app and use overlapping
`app.*` module paths. They are not silently mounted as duplicate live endpoints. The main Tracera platform
already provides transaction ingestion, ML risk analysis, alerts, investigation and reporting. Review/adapt
individual SafePay1 features before exposing them in the main API.

The 470 MB SafePay1 raw CSV was not duplicated. The original Tracera project already contains its PaySim
dataset and supports uploading a CSV through Transaction Monitoring.

## Chatbot
The supplied chatbot's backend source and `.env.example` are retained under
`backend/extensions/chatbot_reference/` for reference. Do not start it as a second server on port 8000.
Use the main Tracera `/api/chat` endpoint and the existing React chatbot component to avoid duplicate chat services.
Ollama is optional; configure `CHATBOT_PROVIDER=ollama` and install/run the model only if desired.

## Important integration notes
- Existing original SafePay files are the base and were not intentionally replaced by SafePay1.
- Generated `__pycache__`, Python bytecode, virtual environments and `node_modules` were excluded; reinstall dependencies locally.
- Do not use the demo rule-based scores as proof of fraud or as an automatic account-blocking decision.
- Run the backend tests and manually test `/health`, login, dashboard, and `/api/chat`.
