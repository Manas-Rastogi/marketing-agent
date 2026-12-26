import json
from typing import Optional

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app.agent.agent_tools import AgentTools
from app.agent.graph import stream_agent_response
from app.agent.tool_executor import ToolExecutor
from app.database.session import (
    create_session,
    create_tables,
    get_chat_history,
    save_message,
    validate_session_client,
)
from app.services.analysis_service import AnalysisService
from app.services.data_service import ALLOWED_CLIENTS, DataService
from app.services.report_service import ReportService
from app.tools.ads_tools import AdsTools
from app.tools.ga4_tools import GA4Tools

router = APIRouter()


class ChatRequest(BaseModel):
    client_id: str
    message: str
    session_id: Optional[str] = None


@router.post("/chat")
def chat_endpoint(request: ChatRequest):
    create_tables()

    client_id = (request.client_id or "").strip()
    if client_id not in ALLOWED_CLIENTS:
        raise HTTPException(status_code=403, detail="Access denied")

    try:
        if request.session_id:
            validate_session_client(request.session_id, client_id)
            session_id = request.session_id
        else:
            session_id = create_session(client_id)
    except PermissionError:
        raise HTTPException(status_code=403, detail="Access denied")

    history = get_chat_history(session_id)
    save_message(session_id, "user", request.message)

    messages = [
        {"role": msg["role"], "content": msg["content"]}
        for msg in history
    ]
    messages.append({"role": "user", "content": request.message})

    data_service = DataService()
    ads_tools = AdsTools(data_service)
    ga4_tools = GA4Tools(data_service)
    analysis_service = AnalysisService()
    report_service = ReportService()
    agent_tools = AgentTools(
        ads_tools,
        ga4_tools,
        analysis_service,
        client_id,
        report_service,
    )
    tool_executor = ToolExecutor(agent_tools)

    def event_stream():
        assistant_chunks: list[str] = []
        try:
            for event in stream_agent_response(messages, tool_executor):
                if "content" in event and event["content"]:
                    assistant_chunks.append(event["content"])
                yield f"data: {json.dumps(event)}\n\n"

            full_reply = "".join(assistant_chunks)
            if full_reply:
                save_message(session_id, "assistant", full_reply)

            yield f"data: {json.dumps({'done': True, 'session_id': session_id})}\n\n"
        except Exception as exc:
            yield f"event: error\ndata: {json.dumps({'error': str(exc)})}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        },
    )

