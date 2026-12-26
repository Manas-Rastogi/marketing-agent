import pytest
from fastapi.testclient import TestClient

from app.database.session import (
    create_tables,
    create_session,
    validate_session_client
)
from app.main import app
from app.services.data_service import DataService


def test_same_client_can_read_fixture():

    service = DataService()

    data = service.read_json("acme", "acme", "meta.json")

    assert data["client_id"] == "acme"


@pytest.mark.parametrize("other_client", ["globex", "initech"])
def test_cross_client_fixture_read_blocked(other_client):

    service = DataService()

    with pytest.raises(PermissionError, match="Access denied"):
        service.read_json("acme", other_client, "meta.json")


def test_unknown_client_fixture_read_blocked():

    service = DataService()

    with pytest.raises(PermissionError, match="Access denied"):
        service.read_json(
            "unknown_client",
            "unknown_client",
            "meta.json"
        )


def test_client_id_path_traversal_blocked():

    service = DataService()

    with pytest.raises(PermissionError, match="Access denied"):
        service.read_json("../acme", "../acme", "meta.json")


def test_same_client_session_allowed(tmp_path):

    db_path = tmp_path / "chat_history.db"
    create_tables(db_path)

    session_id = create_session("acme", db_path)

    assert validate_session_client(session_id, "acme", db_path) is True


@pytest.mark.parametrize("other_client", ["globex", "initech"])
def test_cross_client_session_blocked(tmp_path, other_client):

    db_path = tmp_path / "chat_history.db"
    create_tables(db_path)

    session_id = create_session("acme", db_path)

    with pytest.raises(PermissionError, match="Access denied"):
        validate_session_client(session_id, other_client, db_path)


def test_chat_rejects_unknown_client(tmp_path, monkeypatch):

    db_path = tmp_path / "chat_history.db"
    monkeypatch.setattr("app.database.session.DB_PATH", db_path)
    create_tables(db_path)

    with TestClient(app) as client:
        response = client.post(
            "/chat",
            json={
                "client_id": "unknown_client",
                "message": "Show performance"
            }
        )

    assert response.status_code == 403
    assert response.json()["detail"] == "Access denied"


def test_chat_rejects_path_traversal_client(tmp_path, monkeypatch):

    db_path = tmp_path / "chat_history.db"
    monkeypatch.setattr("app.database.session.DB_PATH", db_path)
    create_tables(db_path)

    with TestClient(app) as client:
        response = client.post(
            "/chat",
            json={
                "client_id": "../acme",
                "message": "Show performance"
            }
        )

    assert response.status_code == 403
    assert response.json()["detail"] == "Access denied"


@pytest.mark.parametrize("other_client", ["globex", "initech"])
def test_chat_rejects_cross_client_session(
    tmp_path,
    monkeypatch,
    other_client
):

    db_path = tmp_path / "chat_history.db"
    monkeypatch.setattr("app.database.session.DB_PATH", db_path)
    create_tables(db_path)

    session_id = create_session("acme", db_path)

    with TestClient(app) as client:
        response = client.post(
            "/chat",
            json={
                "client_id": other_client,
                "session_id": session_id,
                "message": "Show performance"
            }
        )

    assert response.status_code == 403
    assert response.json()["detail"] == "Access denied"
