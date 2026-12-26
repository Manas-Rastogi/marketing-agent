import sqlite3
import uuid
from pathlib import Path

from app.services.data_service import ALLOWED_CLIENTS


# Project root directory
BASE_DIR = Path(__file__).resolve().parents[2]

# Database file location
DB_DIR = BASE_DIR / "data"
DB_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH = DB_DIR / "chat_history.db"


def _resolve_db_path(db_path=None):

    path = Path(db_path) if db_path is not None else DB_PATH

    path.parent.mkdir(parents=True, exist_ok=True)

    return path


def get_db_connection(db_path=None):

    connection = sqlite3.connect(_resolve_db_path(db_path))

    connection.row_factory = sqlite3.Row

    return connection


def create_tables(db_path=None):

    connection = get_db_connection(db_path)

    cursor = connection.cursor()

    # Store conversation sessions
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            session_id TEXT PRIMARY KEY,
            client_id TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Store conversation messages
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (session_id) REFERENCES sessions(session_id)
        )
    """)

    connection.commit()

    connection.close()


def create_session(client_id, db_path=None):

    if client_id not in ALLOWED_CLIENTS:
        raise PermissionError("Access denied")

    session_id = str(uuid.uuid4())

    connection = get_db_connection(db_path)

    connection.execute(
        """
        INSERT INTO sessions (session_id, client_id)
        VALUES (?, ?)
        """,
        (session_id, client_id)
    )

    connection.commit()
    connection.close()

    return session_id


def get_session(session_id, db_path=None):

    connection = get_db_connection(db_path)

    cursor = connection.execute(
        """
        SELECT session_id, client_id, created_at
        FROM sessions
        WHERE session_id = ?
        """,
        (session_id,)
    )

    session = cursor.fetchone()

    connection.close()

    return dict(session) if session else None


def save_message(session_id, role, content, db_path=None):

    if role not in ["user", "assistant"]:
        raise ValueError("Invalid message role")

    session = get_session(session_id, db_path)

    if session is None:
        raise ValueError("Session does not exist")

    connection = get_db_connection(db_path)

    connection.execute(
        """
        INSERT INTO messages (session_id, role, content)
        VALUES (?, ?, ?)
        """,
        (session_id, role, content)
    )

    connection.commit()
    connection.close()


def get_chat_history(session_id, db_path=None):

    connection = get_db_connection(db_path)

    cursor = connection.execute(
        """
        SELECT role, content
        FROM messages
        WHERE session_id = ?
        ORDER BY id ASC
        """,
        (session_id,)
    )

    messages = cursor.fetchall()

    connection.close()

    return [dict(message) for message in messages]


def validate_session_client(session_id, requested_client_id, db_path=None):

    session = get_session(session_id, db_path)

    if session is None:
        raise ValueError("Session does not exist")

    if (
        requested_client_id not in ALLOWED_CLIENTS
        or session["client_id"] not in ALLOWED_CLIENTS
        or session["client_id"] != requested_client_id
    ):
        raise PermissionError("Access denied")

    return True


create_tables()


if __name__ == "__main__":
    create_tables()
    print("Database and tables created successfully!")
