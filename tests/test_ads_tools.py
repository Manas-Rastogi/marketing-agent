import pytest

from app.services.data_service import DataService
from app.tools.ads_tools import AdsTools


def test_campaign_metrics_date_filter():

    service = DataService()
    ads = AdsTools(service)

    rows = ads.get_campaign_metrics(
        "acme",
        "acme",
        "2026-11-30",
        "2026-12-06"
    )

    assert len(rows) > 0

    for row in rows:
        assert "2026-11-30" <= row["date"] <= "2026-12-06"


def test_keyword_metrics_date_filter():

    service = DataService()
    ads = AdsTools(service)

    rows = ads.get_keyword_metrics(
        "acme",
        "acme",
        "2026-11-30",
        "2026-12-06"
    )

    assert len(rows) > 0

    for row in rows:
        assert "2026-11-30" <= row["date"] <= "2026-12-06"


def test_change_history_date_filter():

    service = DataService()
    ads = AdsTools(service)

    rows = ads.get_change_history(
        "acme",
        "acme",
        "2026-11-30",
        "2026-12-06"
    )

    for row in rows:
        assert "2026-11-30" <= row["timestamp_utc"][:10] <= "2026-12-06"


def test_block_other_client():

    service = DataService()
    ads = AdsTools(service)

    with pytest.raises(PermissionError):

        ads.get_campaign_metrics(
            "acme",
            "globex",
            "2026-11-30",
            "2026-12-06"
        )