from app.services.analysis_service import AnalysisService


def test_calculate_metrics():

    service = AnalysisService()

    rows = [
        {
            "row_id": "row_1",
            "cost": 100,
            "clicks": 50,
            "impressions": 1000,
            "conversions": 10
        },
        {
            "row_id": "row_2",
            "cost": 200,
            "clicks": 100,
            "impressions": 2000,
            "conversions": 20
        }
    ]

    result = service.calculate_metrics(rows)

    assert result["total_cost"] == 300
    assert result["total_clicks"] == 150
    assert result["total_impressions"] == 3000
    assert result["total_conversions"] == 30
    assert result["cpa"] == 10
    assert result["source_row_ids"] == ["row_1", "row_2"]


def test_zero_conversions():

    service = AnalysisService()

    rows = [
        {
            "row_id": "row_3",
            "cost": 100,
            "clicks": 50,
            "impressions": 1000,
            "conversions": 0
        }
    ]

    result = service.calculate_metrics(rows)

    assert result["cpa"] is None

def test_compare_periods():

    service = AnalysisService()

    previous_rows = [
        {
            "row_id": "old_1",
            "cost": 300,
            "clicks": 100,
            "impressions": 2000,
            "conversions": 30
        }
    ]

    last_rows = [
        {
            "row_id": "new_1",
            "cost": 600,
            "clicks": 150,
            "impressions": 3000,
            "conversions": 30
        }
    ]

    result = service.compare_periods(
        previous_rows,
        last_rows
    )

    assert result["previous_week"]["cpa"] == 10
    assert result["last_week"]["cpa"] == 20
    assert result["cpa_change_percent"] == 100

def test_breakdown_by_campaign():

    service = AnalysisService()

    rows = [
        {
            "row_id": "row_1",
            "campaign_name": "Search Campaign A",
            "cost": 300,
            "clicks": 100,
            "impressions": 2000,
            "conversions": 30
        },
        {
            "row_id": "row_2",
            "campaign_name": "Search Campaign A",
            "cost": 200,
            "clicks": 50,
            "impressions": 1000,
            "conversions": 20
        },
        {
            "row_id": "row_3",
            "campaign_name": "Search Campaign B",
            "cost": 400,
            "clicks": 100,
            "impressions": 2000,
            "conversions": 20
        }
    ]

    result = service.breakdown_by_campaign(rows)

    assert result["Search Campaign A"]["total_cost"] == 500
    assert result["Search Campaign A"]["total_conversions"] == 50
    assert result["Search Campaign A"]["cpa"] == 10

    assert result["Search Campaign B"]["total_cost"] == 400
    assert result["Search Campaign B"]["total_conversions"] == 20
    assert result["Search Campaign B"]["cpa"] == 20


def test_breakdown_by_keyword():

    service = AnalysisService()

    rows = [
        {
            "row_id": "row_1",
            "campaign_name": "Search A",
            "keyword": "running shoes",
            "cost": 300,
            "clicks": 100,
            "impressions": 2000,
            "conversions": 30
        },
        {
            "row_id": "row_2",
            "campaign_name": "Search A",
            "keyword": "running shoes",
            "cost": 200,
            "clicks": 50,
            "impressions": 1000,
            "conversions": 20
        },
        {
            "row_id": "row_3",
            "campaign_name": "Search B",
            "keyword": "sports shoes",
            "cost": 400,
            "clicks": 100,
            "impressions": 2000,
            "conversions": 20
        }
    ]

    result = service.breakdown_by_keyword(rows)

    assert result["Search A | running shoes"]["total_cost"] == 500
    assert result["Search A | running shoes"]["total_conversions"] == 50
    assert result["Search A | running shoes"]["cpa"] == 10

    assert result["Search B | sports shoes"]["total_cost"] == 400
    assert result["Search B | sports shoes"]["total_conversions"] == 20
    assert result["Search B | sports shoes"]["cpa"] == 20


def test_breakdown_by_device():

    service = AnalysisService()

    rows = [
        {
            "row_id": "row_1",
            "device": "MOBILE",
            "cost": 300,
            "clicks": 100,
            "impressions": 2000,
            "conversions": 30
        },
        {
            "row_id": "row_2",
            "device": "DESKTOP",
            "cost": 400,
            "clicks": 100,
            "impressions": 2000,
            "conversions": 20
        },
        {
            "row_id": "row_3",
            "device": "TABLET",
            "cost": 100,
            "clicks": 50,
            "impressions": 1000,
            "conversions": 20
        }
    ]

    result = service.breakdown_by_device(rows)

    assert result["MOBILE"]["cpa"] == 10
    assert result["DESKTOP"]["cpa"] == 20
    assert result["TABLET"]["cpa"] == 5

def test_analyze_change_history():

    service = AnalysisService()

    rows = [
        {
            "change_event_id": "event_2",
            "timestamp_utc": "2026-12-01T10:00:00Z",
            "user_email": "manager@example.com",
            "resource_type": "CAMPAIGN",
            "resource_name": "Search Campaign A",
            "change_type": "BUDGET_CHANGE",
            "old_value": "100",
            "new_value": "200"
        },
        {
            "change_event_id": "event_1",
            "timestamp_utc": "2026-12-01T08:00:00Z",
            "user_email": "admin@example.com",
            "resource_type": "CAMPAIGN",
            "resource_name": "Search Campaign B",
            "change_type": "BID_CHANGE",
            "old_value": "10",
            "new_value": "15"
        }
    ]

    result = service.analyze_change_history(rows)

    assert len(result) == 2

    assert result[0]["change_event_id"] == "event_1"
    assert result[1]["change_event_id"] == "event_2"

    assert result[0]["change_type"] == "BID_CHANGE"
    assert result[1]["change_type"] == "BUDGET_CHANGE"

    assert result[0]["old_value"] == "10"
    assert result[0]["new_value"] == "15"


def test_analyze_ga4_source_medium():

    service = AnalysisService()

    rows = [
        {
            "row_id": "ga4_001",
            "session_source": "google",
            "session_medium": "cpc",
            "sessions": 100,
            "total_users": 80,
            "engaged_sessions": 60,
            "key_event_conversions": 10,
            "purchase_revenue": 500
        },
        {
            "row_id": "ga4_002",
            "session_source": "google",
            "session_medium": "cpc",
            "sessions": 50,
            "total_users": 40,
            "engaged_sessions": 30,
            "key_event_conversions": 5,
            "purchase_revenue": 200
        }
    ]

    result = service.analyze_ga4_source_medium(rows)

    google_cpc = result["google / cpc"]

    assert google_cpc["sessions"] == 150
    assert google_cpc["total_users"] == 120
    assert google_cpc["engaged_sessions"] == 90
    assert google_cpc["key_event_conversions"] == 15
    assert google_cpc["purchase_revenue"] == 700

    assert google_cpc["source_row_ids"] == [
        "ga4_001",
        "ga4_002"
    ]


def test_analyze_ga4_landing_pages():

    service = AnalysisService()

    rows = [
        {
            "row_id": "lp_001",
            "session_source": "google",
            "session_medium": "cpc",
            "landing_page": "/home",
            "sessions": 100,
            "total_users": 80,
            "engaged_sessions": 60,
            "key_event_conversions": 10,
            "purchase_revenue": 500
        },
        {
            "row_id": "lp_002",
            "session_source": "google",
            "session_medium": "cpc",
            "landing_page": "/home",
            "sessions": 50,
            "total_users": 40,
            "engaged_sessions": 30,
            "key_event_conversions": 5,
            "purchase_revenue": 200
        }
    ]

    result = service.analyze_ga4_landing_pages(rows)

    home_page = result["google / cpc | /home"]

    assert home_page["sessions"] == 150
    assert home_page["total_users"] == 120
    assert home_page["engaged_sessions"] == 90
    assert home_page["key_event_conversions"] == 15
    assert home_page["purchase_revenue"] == 700

    assert home_page["source_row_ids"] == ["lp_001", "lp_002"]



def test_compare_ads_ga4_conversions():

    service = AnalysisService()

    ads_rows = [
        {
            "row_id": "ads_001",
            "conversions": 10
        },
        {
            "row_id": "ads_002",
            "conversions": 20
        }
    ]

    ga4_rows = [
        {
            "row_id": "ga4_001",
            "session_medium": "cpc",
            "key_event_conversions": 15
        },
        {
            "row_id": "ga4_002",
            "session_medium": "organic",
            "key_event_conversions": 8
        },
        {
            "row_id": "ga4_003",
            "session_medium": "ppc",
            "key_event_conversions": 5
        }
    ]

    result = service.compare_ads_ga4_conversions(
        ads_rows,
        ga4_rows
    )

    assert result["ads_conversions"] == 30
    assert result["ga4_conversions"] == 15
    assert result["difference"] == 15

    assert result["source_ads_row_ids"] == [
        "ads_001",
        "ads_002"
    ]

    assert result["source_ga4_row_ids"] == [
        "ga4_001"
    ]

def test_compare_keywords():

    service = AnalysisService()

    previous_rows = [
        {
            "row_id": "old_1",
            "campaign_name": "Search A",
            "keyword": "running shoes",
            "cost": 300,
            "clicks": 100,
            "impressions": 2000,
            "conversions": 30
        }
    ]

    last_rows = [
        {
            "row_id": "new_1",
            "campaign_name": "Search A",
            "keyword": "running shoes",
            "cost": 600,
            "clicks": 150,
            "impressions": 3000,
            "conversions": 30
        }
    ]

    result = service.compare_keywords(
        previous_rows,
        last_rows
    )

    keyword = result["Search A | running shoes"]

    assert keyword["previous_week"]["cpa"] == 10
    assert keyword["last_week"]["cpa"] == 20

    assert keyword["cpa_change"] == 10
    assert keyword["cpa_change_percent"] == 100

    assert keyword["previous_week"]["source_row_ids"] == ["old_1"]
    assert keyword["last_week"]["source_row_ids"] == ["new_1"]



def test_compare_devices():
    service = AnalysisService()

    previous_rows = [
        {
            "row_id": "old_1",
            "device": "MOBILE",
            "cost": 300,
            "clicks": 100,
            "impressions": 2000,
            "conversions": 30
        },
        {
            "row_id": "old_2",
            "device": "DESKTOP",
            "cost": 400,
            "clicks": 100,
            "impressions": 2000,
            "conversions": 20
        }
    ]

    last_rows = [
        {
            "row_id": "new_1",
            "device": "MOBILE",
            "cost": 600,
            "clicks": 150,
            "impressions": 3000,
            "conversions": 30
        },
        {
            "row_id": "new_2",
            "device": "DESKTOP",
            "cost": 300,
            "clicks": 100,
            "impressions": 2000,
            "conversions": 30
        }
    ]

    result = service.compare_devices(previous_rows, last_rows)

    assert result["MOBILE"]["previous_week"]["cpa"] == 10
    assert result["MOBILE"]["last_week"]["cpa"] == 20
    assert result["MOBILE"]["cpa_change"] == 10
    assert result["MOBILE"]["cpa_change_percent"] == 100

    assert result["DESKTOP"]["previous_week"]["cpa"] == 20
    assert result["DESKTOP"]["last_week"]["cpa"] == 10
    assert result["DESKTOP"]["cpa_change"] == -10
    assert result["DESKTOP"]["cpa_change_percent"] == -50


def test_verify_metrics():

    service = AnalysisService()

    rows = [
        {
            "row_id": "row-1",
            "cost": 100,
            "clicks": 50,
            "impressions": 1000,
            "conversions": 10
        },
        {
            "row_id": "row-2",
            "cost": 200,
            "clicks": 100,
            "impressions": 2000,
            "conversions": 20
        }
    ]

    calculated = service.calculate_metrics(rows)

    result = service.verify_metrics(rows, calculated)

    assert result["verified"] is True
    assert result["mismatches"] == []
    assert result["verified_metrics"]["total_cost"] == 300
    assert result["verified_metrics"]["cpa"] == 10

def test_verify_metrics_catches_incorrect_value():

    service = AnalysisService()

    rows = [
        {
            "row_id": "row-1",
            "cost": 100,
            "clicks": 50,
            "impressions": 1000,
            "conversions": 10
        },
        {
            "row_id": "row-2",
            "cost": 200,
            "clicks": 100,
            "impressions": 2000,
            "conversions": 20
        }
    ]

    # Calculate correct metrics
    calculated = service.calculate_metrics(rows)

    # Intentionally introduce an incorrect CPA
    calculated["cpa"] = 25

    # Verify against raw fixture data
    result = service.verify_metrics(rows, calculated)

    assert result["verified"] is False

    assert len(result["mismatches"]) == 1

    assert result["mismatches"][0]["metric"] == "cpa"

    assert result["mismatches"][0]["reported_value"] == 25

    assert result["mismatches"][0]["verified_value"] == 10
    

def test_verification_preserves_decimal_conversions():

    service = AnalysisService()

    rows = [
        {
            "row_id": "row-1",
            "cost": 100,
            "clicks": 50,
            "impressions": 1000,
            "conversions": 10.7
        },
        {
            "row_id": "row-2",
            "cost": 200,
            "clicks": 100,
            "impressions": 2000,
            "conversions": 20.5
        }
    ]

    calculated = service.calculate_metrics(rows)

    result = service.verify_metrics(rows, calculated)

    assert result["verified"] is True
    assert result["verified_metrics"]["total_conversions"] == 31.2
    assert result["verified_metrics"]["cpa"] == 9.62