# Marketing Agent (FastAPI + LangGraph + SQLite)

Multi-tenant marketing analytics assistant with SSE streaming (/chat), session history persistence, client-scoped tool execution, and public web search isolation.

## Setup

python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt

## Run Tests

python -m pytest -q

## Run API

uvicorn app.main:app --reload
