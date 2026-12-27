# Marketing Agent (FastAPI + LangGraph + SQLite)

Multi-tenant marketing analytics assistant with SSE streaming (`/chat`), session history persistence, client-scoped tool execution, and public web search isolation.

## Setup

1. Create and activate the virtual environment:
   - `python -m venv venv`
   - `.\venv\Scripts\Activate.ps1`
2. Install dependencies:
   - `pip install -r requirements.txt`

## Environment Variables

Configure these before running the API (never commit secrets or API keys):

- `FIXTURES_DIR` — Path to client fixture folders (`acme`, `globex`, `initech`); defaults to `./fixtures`.
- `LLM_BASE_URL` — OpenAI-compatible/LiteLLM proxy endpoint (e.g., `[https://litellm.internal.getspike.co/](https://litellm.internal.getspike.co/)`).
- `LLM_API_KEY` — API key for the LLM proxy.
- `LLM_MODEL` — Exact model name to invoke.

## Data Conventions

- Fixture range: `2026-10-12` to `2026-12-06` (inclusive), weeks run Monday–Sunday.
- "Last week": `2026-11-30` to `2026-12-06`; prior week: `2026-11-23` to `2026-11-29`.
- Cross-check note: Google Ads and GA4 are separate systems; separate paid vs. organic traffic before comparing.

## Run Tests

- `python -m pytest -q`

## Run API

- `uvicorn app.main:app --reload --port 8080`
- Endpoint: `POST http://localhost:8080/chat` (SSE stream).

Sample Request:
```json
{"client_id": "acme", "session_id": "s-123", "message": "What happened to cost per conversion last week?"}
```

## PowerShell SQLite Session Check
```powershell
python -c "import sqlite3; c=sqlite3.connect('data/chat_history.db').cursor(); print([r[0] for r in c.execute('SELECT name FROM sqlite_master WHERE type='table')])"
```
