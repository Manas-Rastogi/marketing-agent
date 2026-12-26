import pytest
from app.database.session import (
    create_tables,
    create_session,
    get_session,
    save_message,
    get_chat_history,
    validate_session_client
)


@pytest.fixture
def db_path(tmp_path):

    path = tmp_path / "chat_history.db"

    create_tables(path)

    return path


def test_create_session(db_path):

    session_id = create_session("acme", db_path)

    assert session_id is not None

    session = get_session(session_id, db_path)

    assert session["client_id"] == "acme"


def test_get_session_not_found(db_path):

    session = get_session("invalid-session-id", db_path)

    assert session is None


def test_save_message(db_path):

    session_id = create_session("acme", db_path)

    save_message(session_id, "user", "Hello", db_path)

    assert get_session(session_id, db_path) is not None


def test_get_chat_history(db_path):

    session_id = create_session("acme", db_path)

    save_message(session_id, "user", "Hello", db_path)

    save_message(session_id, "assistant", "Hi! How can I help?", db_path)

    save_message(session_id, "user", "Check my campaign", db_path)

    history = get_chat_history(session_id, db_path)

    assert len(history) == 3

    assert history[0]["role"] == "user"
    assert history[0]["content"] == "Hello"

    assert history[1]["role"] == "assistant"
    assert history[1]["content"] == "Hi! How can I help?"

    assert history[2]["content"] == "Check my campaign"


def test_save_message_invalid_session(db_path):

    with pytest.raises(ValueError, match="Session does not exist"):

        save_message(
            "invalid-session-id",
            "user",
            "Hello",
            db_path
        )

def test_save_message_invalid_role(db_path):

    session_id = create_session("acme", db_path)

    with pytest.raises(ValueError, match="Invalid message role"):

        save_message(
            session_id,
            "admin",
            "Hello",
            db_path
        )

def test_same_client_allowed(db_path):

    session_id = create_session("acme", db_path)

    result = validate_session_client(session_id, "acme", db_path)

    assert result is True


def test_different_client_blocked(db_path):

    session_id = create_session("acme", db_path)

    with pytest.raises(PermissionError, match="Access denied"):

        validate_session_client(session_id, "globex", db_path)


def test_unknown_client_rejected(db_path):

    with pytest.raises(PermissionError, match="Access denied"):

        create_session("unknown_client", db_path)


def test_path_traversal_client_rejected(db_path):

    with pytest.raises(PermissionError, match="Access denied"):

        create_session("../acme", db_path)
