import json
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from app.agent.tool_executor import ToolExecutor
from app.database.session import (
    create_session as real_create_session,
    create_tables,
    get_chat_history,
    save_message as real_save_message,
    validate_session_client as real_validate_session_client,
)
from app.main import app


def _make_stream_chunk(content=None, tool_calls=None):
    delta = MagicMock()
    delta.content = content
    delta.tool_calls = tool_calls
    choice = MagicMock()
    choice.delta = delta
    chunk = MagicMock()
    chunk.choices = [choice]
    return chunk


def test_tool_executor_dispatches_date_range_and_web_search():
    agent_tools = MagicMock()
    agent_tools.get_campaign_analysis.return_value = {"status": "ok"}

    executor = ToolExecutor(agent_tools)

    res = executor.execute(
        "get_campaign_analysis",
        {"start_date": "2026-10-12", "end_date": "2026-10-18"},
    )
    assert res == {"status": "ok"}
    agent_tools.get_campaign_analysis.assert_called_once_with(
        "2026-10-12", "2026-10-18"
    )

    mock_ws = MagicMock(
        return_value=[
            {"title": "Example", "url": "https://example.com", "snippet": "Test"}
        ]
    )
    executor.available_tools["web_search"] = mock_ws
    ws_res = executor.execute(
        "web_search",
        {"query": "google ads cpa benchmarks", "max_results": 3},
    )
    assert len(ws_res) == 1
    assert ws_res[0]["title"] == "Example"
    mock_ws.assert_called_once_with("google ads cpa benchmarks", 3)


def test_tool_executor_rejects_invalid_web_search_args():
    executor = ToolExecutor(MagicMock())
    with pytest.raises(ValueError):
        executor.execute("web_search", {"query": "   "})
    with pytest.raises(ValueError):
        executor.execute("web_search", {"query": "ads", "max_results": 50})
    with pytest.raises(ValueError):
        executor.execute(
            "web_search",
            {"start_date": "2026-10-12", "end_date": "2026-10-18"},
        )


def test_chat_streaming_and_followup_persistence(tmp_path):
    db_file = str(tmp_path / "test_chat.db")
    create_tables(db_path=db_file)

    client = TestClient(app)

    fake_stream_1 = [
        _make_stream_chunk(content="Hello "),
        _make_stream_chunk(content="from Acme!"),
    ]
    fake_stream_2 = [
        _make_stream_chunk(content="Follow-up reply."),
    ]

    with (
        patch("app.api.chat.create_tables", lambda: create_tables(db_path=db_file)),
        patch(
            "app.api.chat.create_session",
            lambda client_id: real_create_session(client_id, db_path=db_file),
        ),
        patch(
            "app.api.chat.validate_session_client",
            lambda session_id, client_id: real_validate_session_client(
                session_id, client_id, db_path=db_file
            ),
        ),
        patch(
            "app.api.chat.save_message",
            lambda session_id, role, content: real_save_message(
                session_id, role, content, db_path=db_file
            ),
        ),
        patch(
            "app.api.chat.get_chat_history",
            lambda session_id: get_chat_history(session_id, db_path=db_file),
        ),
        patch(
            "app.agent.graph.completion",
            side_effect=[iter(fake_stream_1), iter(fake_stream_2)],
        ),
    ):
        r1 = client.post("/chat", json={"client_id": "acme", "message": "Hi"})
        assert r1.status_code == 200
        assert "text/event-stream" in r1.headers.get("content-type", "")
        assert "Hello " in r1.text
        assert "from Acme!" in r1.text

        session_id = None
        for line in r1.text.splitlines():
            if line.startswith("data: "):
                payload = json.loads(line[len("data: "):])
                if payload.get("done"):
                    session_id = payload.get("session_id")
        assert session_id is not None

        r2 = client.post(
            "/chat",
            json={
                "client_id": "acme",
                "session_id": session_id,
                "message": "Next question",
            },
        )
        assert r2.status_code == 200
        assert "Follow-up reply." in r2.text

    msgs = get_chat_history(session_id, db_path=db_file)
    assert [m["role"] for m in msgs] == ["user", "assistant", "user", "assistant"]
    assert msgs[1]["content"] == "Hello from Acme!"


def test_chat_rejects_unknown_client():
    client = TestClient(app)
    r = client.post("/chat", json={"client_id": "not_allowed", "message": "Hi"})
    assert r.status_code == 403
