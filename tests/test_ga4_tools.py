import pytest

from app.services.data_service import DataService
from app.tools.ga4_tools import GA4Tools


def test_source_medium_date_filter():

    service = DataService()
    ga4 = GA4Tools(service)

    rows = ga4.get_source_medium_metrics(
        "acme",
        "acme",
        "2026-11-30",
        "2026-12-06"
    )

    assert len(rows) > 0

    for row in rows:
        assert "2026-11-30" <= row["date"] <= "2026-12-06"


def test_landing_page_date_filter():

    service = DataService()
    ga4 = GA4Tools(service)

    rows = ga4.get_landing_page_metrics(
        "acme",
        "acme",
        "2026-11-30",
        "2026-12-06"
    )

    assert len(rows) > 0

    for row in rows:
        assert "2026-11-30" <= row["date"] <= "2026-12-06"


def test_block_other_client():

    service = DataService()
    ga4 = GA4Tools(service)

    with pytest.raises(PermissionError):

        ga4.get_source_medium_metrics(
            "acme",
            "globex",
            "2026-11-30",
            "2026-12-06"
        )