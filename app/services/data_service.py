import json
import os
from pathlib import Path


ALLOWED_CLIENTS = {"acme", "globex", "initech"}


class DataService:

    def __init__(self):
        self.fixtures_dir = Path(
            os.getenv("FIXTURES_DIR", "./fixtures")
        ).resolve()

    def validate_client(self, session_client_id, requested_client_id):

        if (
            session_client_id not in ALLOWED_CLIENTS
            or requested_client_id not in ALLOWED_CLIENTS
        ):
            raise PermissionError("Access denied")

        if session_client_id != requested_client_id:
            raise PermissionError("Access denied")

    def read_json(self, session_client_id, requested_client_id, filename):

        self.validate_client(
            session_client_id,
            requested_client_id
        )

        client_folder = (self.fixtures_dir / session_client_id).resolve()

        if (
            client_folder == self.fixtures_dir
            or not client_folder.is_relative_to(self.fixtures_dir)
        ):
            raise PermissionError("Access denied")

        if (
            not isinstance(filename, str)
            or filename == ""
            or Path(filename).name != filename
        ):
            raise ValueError("Invalid file path")

        file_path = (client_folder / filename).resolve()

        if (
            file_path.parent != client_folder
            or not file_path.is_relative_to(client_folder)
        ):
            raise ValueError("Invalid file path")

        if not file_path.is_file():
            raise FileNotFoundError("File not found")

        with open(file_path, "r", encoding="utf-8") as file:
            return json.load(file)
