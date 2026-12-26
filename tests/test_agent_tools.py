from unittest.mock import Mock

from app.agent.agent_tools import AgentTools


def test_report_is_blocked_when_verification_fails(tmp_path):

    # Mock Ads tools
    ads_tools = Mock()

    ads_tools.get_campaign_metrics.return_value = [
        {
            "row_id": "row_001",
            "cost": 100,
            "clicks": 50,
            "impressions": 1000,
            "conversions": 10
        }
    ]

    # Mock analysis service
    analysis_service = Mock()

    analysis_service.calculate_metrics.return_value = {
        "total_cost": 100,
        "total_clicks": 50,
        "total_impressions": 1000,
        "total_conversions": 10,
        "cpa": 10,
        "source_row_ids": ["row_001"]
    }

    analysis_service.verify_metrics.return_value = {
        "verified": False,
        "mismatches": [
            {
                "metric": "cpa",
                "reported_value": 10,
                "verified_value": 20
            }
        ],
        "verified_metrics": {},
        "verification_method": "independent_raw_data_calculation"
    }

    # Mock remaining dependencies
    ga4_tools = Mock()
    report_service = Mock()

    agent = AgentTools(
        ads_tools=ads_tools,
        ga4_tools=ga4_tools,
        analysis_service=analysis_service,
        session_client_id="acme",
        report_service=report_service
    )

    result = agent.generate_weekly_report(
        "2026-11-30",
        "2026-12-06"
    )

    # Report must be blocked
    assert result["status"] == "verification_failed"
    assert result["report_generated"] is False

    # Both periods must be checked
    assert result["current_period_verified"] is False
    assert result["previous_period_verified"] is False

    # Report service must never be called
    report_service.generate_report.assert_not_called()