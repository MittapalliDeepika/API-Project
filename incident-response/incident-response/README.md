# Automated Incident Response API — Training Showcase (Local-First)

This project is a **local-first, runnable demo** of the Azure-native design you shared. It mirrors the architecture but provides **fallbacks** so you can run everything **without Azure accounts**. When you later add real Azure resources, it will seamlessly switch to cloud mode via environment variables.

## What’s inside

- **`fastapi_app/`** — REST API to simulate incidents, list/query, fetch details, trigger remediation, and **semantic-ish** search.
- **`function_app/`** — Azure Functions (Service Bus trigger) implementation with safe fallbacks.
- **`producer/`** — Simple message producer for tests.
- **`docs/`** — KQL samples, architecture overview, and runbook examples.
- **`infra/`** — Bicep placeholders to show how you’d provision resources later.
- **Local storage** — JSON file store used if Cosmos DB env is not set.

> ✅ You can run only the FastAPI app to demo full flow locally. Functions and Service Bus are optional add-ons.

## Quick Start (Local Demo)

### 1) Create and activate a virtual environment
```bash
python -m venv .venv
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
# Or bash/zsh
source .venv/bin/activate
```

### 2) Install API dependencies
```bash
pip install -r fastapi_app/requirements.txt
```

### 3) Run the API
```bash
uvicorn fastapi_app.main:app --reload
```
Open: http://127.0.0.1:8000/docs

### 4) Try it out
- **Simulate an incident**: `POST /simulate` (use the example body in the docs)
- **List incidents**: `GET /incidents`
- **Get one**: `GET /incidents/{id}`
- **Trigger remediation** (simulated): `POST /incidents/{id}/remediate`
- **Semantic search**: `POST /search` with `{ "query": "database timeout" }`

## Switch to Azure mode (later)

Set these env vars (e.g., in `fastapi_app/.env`):
```
COSMOS_URL=...
COSMOS_KEY=...
COSMOS_DB=incidentdb
COSMOS_CONTAINER=incidents
LOGIC_APP_URL=https://... (optional)
```
The API will **auto-detect** and use Cosmos DB & Logic App if provided; otherwise it uses local JSON.

## Repo Layout
```
incident-response/
├─ fastapi_app/
├─ function_app/
├─ producer/
├─ docs/
└─ infra/
```

## License
MIT (for training/demo).
