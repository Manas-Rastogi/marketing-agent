from datetime import date, timedelta
import json


class AgentTools:

    def __init__(
        self,
        ads_tools,
        ga4_tools,
        analysis_service,
        session_client_id,
        report_service
    ):
        self.ads_tools = ads_tools
        self.ga4_tools = ga4_tools
        self.analysis_service = analysis_service
        self.session_client_id = session_client_id
        self.report_service = report_service

    def get_campaign_analysis(self, start_date, end_date):

        rows = self.ads_tools.get_campaign_metrics(
            self.session_client_id,
            self.session_client_id,
            start_date,
            end_date
        )

        overall_metrics = self.analysis_service.calculate_metrics(rows)

        campaign_breakdown = self.analysis_service.breakdown_by_campaign(
            rows
        )

        verification = self.analysis_service.verify_metrics(
            rows,
            overall_metrics
        )

        return {
            "overall_metrics": overall_metrics,
            "campaign_breakdown": campaign_breakdown,
            "verification": verification
        }

    def get_campaign_verification(self, start_date, end_date):

        rows = self.ads_tools.get_campaign_metrics(
            self.session_client_id,
            self.session_client_id,
            start_date,
            end_date
        )

        calculated_metrics = self.analysis_service.calculate_metrics(rows)

        verification = self.analysis_service.verify_metrics(
            rows,
            calculated_metrics
        )

        return {
            "client_id": self.session_client_id,
            "date_range": {
                "start_date": start_date,
                "end_date": end_date
            },
            "verification": verification
        }

    def get_keyword_analysis(self, start_date, end_date):

        rows = self.ads_tools.get_keyword_metrics(
            self.session_client_id,
            self.session_client_id,
            start_date,
            end_date
        )

        return self.analysis_service.breakdown_by_keyword(rows)

    def get_device_analysis(self, start_date, end_date):

        rows = self.ads_tools.get_campaign_metrics(
            self.session_client_id,
            self.session_client_id,
            start_date,
            end_date
        )

        return self.analysis_service.breakdown_by_device(rows)

    def get_change_history(self, start_date, end_date):

        rows = self.ads_tools.get_change_history(
            self.session_client_id,
            self.session_client_id,
            start_date,
            end_date
        )

        return self.analysis_service.analyze_change_history(rows)

    def get_ga4_analysis(self, start_date, end_date):

        rows = self.ga4_tools.get_source_medium_metrics(
            self.session_client_id,
            self.session_client_id,
            start_date,
            end_date
        )

        return self.analysis_service.analyze_ga4_source_medium(rows)

    def get_landing_page_analysis(self, start_date, end_date):

        rows = self.ga4_tools.get_landing_page_metrics(
            self.session_client_id,
            self.session_client_id,
            start_date,
            end_date
        )

        return self.analysis_service.analyze_ga4_landing_pages(rows)

    def get_campaign_comparison(self, start_date, end_date):

        start = date.fromisoformat(start_date)
        end = date.fromisoformat(end_date)

        if start > end:
            raise ValueError("Start date cannot be after end date")

        period_length = (end - start).days + 1

        previous_start = start - timedelta(days=period_length)
        previous_end = start - timedelta(days=1)

        previous_rows = self.ads_tools.get_campaign_metrics(
            self.session_client_id,
            self.session_client_id,
            previous_start.isoformat(),
            previous_end.isoformat()
        )

        last_rows = self.ads_tools.get_campaign_metrics(
            self.session_client_id,
            self.session_client_id,
            start_date,
            end_date
        )

        # Account-level comparison
        account_comparison = self.analysis_service.compare_periods(
            previous_rows,
            last_rows
        )

        # Campaign-level comparison
        campaign_comparison = self.analysis_service.compare_campaigns(
            previous_rows,
            last_rows
        )

        # Calculate raw account-level cost changes
        previous_total_cost = sum(
            float(row["cost"]) for row in previous_rows
        )

        last_total_cost = sum(
            float(row["cost"]) for row in last_rows
        )

        account_cost_change = round(
            last_total_cost - previous_total_cost, 2
        )

        # Calculate raw campaign-level cost changes
        previous_campaign_costs = {}
        last_campaign_costs = {}

        for row in previous_rows:

            name = row["campaign_name"]

            previous_campaign_costs[name] = (
                previous_campaign_costs.get(name, 0)
                + float(row["cost"])
            )

        for row in last_rows:

            name = row["campaign_name"]

            last_campaign_costs[name] = (
                last_campaign_costs.get(name, 0)
                + float(row["cost"])
            )

        all_campaigns = (
            set(previous_campaign_costs)
            | set(last_campaign_costs)
        )

        campaign_cost_changes = {}

        for name in sorted(all_campaigns):

            previous_cost = previous_campaign_costs.get(name, 0)
            last_cost = last_campaign_costs.get(name, 0)

            campaign_cost_changes[name] = round(
                last_cost - previous_cost, 2
            )

        campaign_cost_change_total = round(
            sum(campaign_cost_changes.values()), 2
        )

        reconciliation_difference = round(
            account_cost_change - campaign_cost_change_total, 2
        )

        return {
            "account_comparison": account_comparison,
            "campaign_comparison": campaign_comparison,
            "campaign_cost_changes": campaign_cost_changes,
            "campaign_cost_change_total": campaign_cost_change_total,
            "account_cost_change": account_cost_change,
            "reconciliation_difference": reconciliation_difference,
            "reconciliation_verified": (
                abs(reconciliation_difference) < 0.01
            )
        }

    def get_keyword_comparison(self, start_date, end_date):

        start = date.fromisoformat(start_date)
        end = date.fromisoformat(end_date)

        if start > end:
            raise ValueError("Start date cannot be after end date")

        period_length = (end - start).days + 1

        previous_start = start - timedelta(days=period_length)
        previous_end = start - timedelta(days=1)

        previous_rows = self.ads_tools.get_keyword_metrics(
            self.session_client_id,
            self.session_client_id,
            previous_start.isoformat(),
            previous_end.isoformat()
        )

        last_rows = self.ads_tools.get_keyword_metrics(
            self.session_client_id,
            self.session_client_id,
            start_date,
            end_date
        )

        return self.analysis_service.compare_keywords(
            previous_rows,
            last_rows
        )

    def get_device_comparison(self, start_date, end_date):

        start = date.fromisoformat(start_date)
        end = date.fromisoformat(end_date)

        if start > end:
            raise ValueError("Start date cannot be after end date")

        period_length = (end - start).days + 1

        previous_start = start - timedelta(days=period_length)
        previous_end = start - timedelta(days=1)

        previous_rows = self.ads_tools.get_campaign_metrics(
            self.session_client_id,
            self.session_client_id,
            previous_start.isoformat(),
            previous_end.isoformat()
        )

        last_rows = self.ads_tools.get_campaign_metrics(
            self.session_client_id,
            self.session_client_id,
            start_date,
            end_date
        )

        return self.analysis_service.compare_devices(
            previous_rows,
            last_rows
        )

    # Independently verify campaign metrics for a period.
    def _verify_campaign_period(self, start_date, end_date):

        rows = self.ads_tools.get_campaign_metrics(
            self.session_client_id,
            self.session_client_id,
            start_date,
            end_date
        )

        calculated_metrics = self.analysis_service.calculate_metrics(
            rows
        )

        verification = self.analysis_service.verify_metrics(
            rows,
            calculated_metrics
        )

        return {
            "date_range": {
                "start_date": start_date,
                "end_date": end_date
            },
            "verification": verification
        }

    def generate_weekly_report(self, start_date, end_date):

        start = date.fromisoformat(start_date)
        end = date.fromisoformat(end_date)

        if start > end:
            raise ValueError("Start date cannot be after end date")

        # Calculate the immediately preceding equal-length period.
        period_length = (end - start).days + 1

        previous_start = start - timedelta(days=period_length)
        previous_end = start - timedelta(days=1)

        previous_start_str = previous_start.isoformat()
        previous_end_str = previous_end.isoformat()

        # Verify current reporting period.
        current_verification = self._verify_campaign_period(
            start_date,
            end_date
        )

        # Verify previous comparison period.
        previous_verification = self._verify_campaign_period(
            previous_start_str,
            previous_end_str
        )

        current_verified = (
            current_verification["verification"]["verified"]
        )

        previous_verified = (
            previous_verification["verification"]["verified"]
        )

        # Do not generate a report if either verification fails.
        if not current_verified or not previous_verified:

            return {
                "status": "verification_failed",
                "report_generated": False,
                "current_period_verified": current_verified,
                "previous_period_verified": previous_verified,
                "current_period_mismatches": (
                    current_verification["verification"]["mismatches"]
                ),
                "previous_period_mismatches": (
                    previous_verification["verification"]["mismatches"]
                ),
                "message": (
                    "Report generation blocked because "
                    "metric verification failed."
                )
            }

        # Collect analysis results after verification succeeds.
        findings = {

            "current_period_verification": current_verification,

            "previous_period_verification": previous_verification,

            "campaign_analysis": self.get_campaign_analysis(
                start_date,
                end_date
            ),

            "campaign_comparison": self.get_campaign_comparison(
                start_date,
                end_date
            ),

            "keyword_analysis": self.get_keyword_analysis(
                start_date,
                end_date
            ),

            "keyword_comparison": self.get_keyword_comparison(
                start_date,
                end_date
            ),

            "device_analysis": self.get_device_analysis(
                start_date,
                end_date
            ),

            "device_comparison": self.get_device_comparison(
                start_date,
                end_date
            ),

            "change_history": self.get_change_history(
                start_date,
                end_date
            ),

            "ga4_analysis": self.get_ga4_analysis(
                start_date,
                end_date
            ),

            "landing_page_analysis": self.get_landing_page_analysis(
                start_date,
                end_date
            )
        }

        # Collect source IDs recursively.
        source_ids = set()

        def collect_source_ids(value):

            if isinstance(value, dict):

                for key, item in value.items():

                    if key in ("row_id", "change_event_id"):
                        source_ids.add(str(item))
                    else:
                        collect_source_ids(item)

            elif isinstance(value, list):

                for item in value:
                    collect_source_ids(item)

        collect_source_ids(findings)

        summary = (
            f"Performance analysis for client "
            f"{self.session_client_id} from {start_date} "
            f"to {end_date}. Both the current reporting period "
            f"and the previous comparison period passed "
            f"independent campaign metric verification. "
            f"Campaign, keyword, device, change-history and "
            f"GA4 analysis are included in this report."
        )

        # Generate report only after successful verification.
        report = self.report_service.generate_report(
            client_id=self.session_client_id,
            start_date=start_date,
            end_date=end_date,
            summary=summary,
            findings=json.dumps(
                findings,
                indent=2,
                default=str
            ),
            source_ids=sorted(source_ids)
        )

        return report

    def compare_ads_ga4_conversions(self, start_date, end_date):
        ads_rows = self.ads_tools.get_campaign_metrics(
            self.session_client_id,
            self.session_client_id,
            start_date,
            end_date,
        )
        ga4_rows = self.ga4_tools.get_source_medium_metrics(
            self.session_client_id,
            self.session_client_id,
            start_date,
            end_date,
        )
        ads_conversions = sum(
            float(r.get("conversions", 0) or 0) for r in (ads_rows or [])
        )
        ga4_cpc_conversions = sum(
            float(r.get("conversions", r.get("key_events", 0)) or 0)
            for r in (ga4_rows or [])
            if "cpc" in str(r.get("medium", r.get("session_medium", ""))).lower()
        )
        return {
            "client_id": self.session_client_id,
            "start_date": start_date,
            "end_date": end_date,
            "google_ads_conversions": ads_conversions,
            "ga4_cpc_conversions": ga4_cpc_conversions,
            "delta": ads_conversions - ga4_cpc_conversions,
        }
