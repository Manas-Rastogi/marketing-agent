import pytest

from app.services.data_service import DataService


def test_read_acme_data():
    service = DataService()

    data = service.read_json(
        "acme",
        "acme",
        "meta.json"
    )

    assert data["client_id"] == "acme"


def test_block_other_client():
    service = DataService()

    with pytest.raises(PermissionError):
        service.read_json(
            "acme",
            "globex",
            "meta.json"
        )


def test_unknown_client_blocked():
    service = DataService()

    with pytest.raises(PermissionError, match="Access denied"):
        service.read_json(
            "unknown_client",
            "unknown_client",
            "meta.json"
        )


def test_client_path_traversal_blocked():
    service = DataService()

    with pytest.raises(PermissionError, match="Access denied"):
        service.read_json(
            "../acme",
            "../acme",
            "meta.json"
        )


def test_filename_path_traversal_blocked():
    service = DataService()

    with pytest.raises(ValueError, match="Invalid file path"):
        service.read_json(
            "acme",
            "acme",
            "../globex/meta.json"
        )