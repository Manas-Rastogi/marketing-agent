# Architecture Overview

## API & Security Layer
- app/main.py mounts the FastAPI router from app/api/chat.py.
- POST /chat validates client_id against ALLOWED_CLIENTS, verifies session ownership, persists turns in SQLite, and streams SSE.

## Agent & Graph Engine
- app/agent/graph.py runs the single-loop LiteLLM streaming generator inside a LangGraph StateGraph wrapper.

## Tools & Isolation
- app/agent/agent_tools.py binds AdsTools, GA4Tools, AnalysisService, ReportService, and compare_ads_ga4_conversions to session_client_id.
- app/tools/web_search.py stays isolated from private client fixtures.

## Persistence
- app/database/session.py manages SQLite sessions and chat history with db_path overrides for tests.
