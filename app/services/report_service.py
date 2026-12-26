import json
import re
from pathlib import Path
from datetime import datetime, timezone


class ReportService:

    def __init__(self, reports_dir="./reports"):
        self.reports_dir = Path(reports_dir).resolve()
        self.reports_dir.mkdir(parents=True, exist_ok=True)

    # --------------------------------------------------
    # FORMATTING HELPERS
    # --------------------------------------------------

    def _format_number(self, value):

        if isinstance(value, bool):
            return str(value)

        if isinstance(value, int):
            return f"{value:,}"

        if isinstance(value, float):
            return f"{value:,.2f}"

        return str(value)

    def _format_value(self, value):

        if isinstance(value, dict):

            lines = []

            for key, item in value.items():

                formatted_key = str(key).replace("_", " ").title()

                if isinstance(item, (dict, list)):
                    lines.append(f"**{formatted_key}:**")
                    lines.append(self._format_value(item))

                else:
                    lines.append(
                        f"- **{formatted_key}:** "
                        f"{self._format_number(item)}"
                    )

            return "\n".join(lines)

        if isinstance(value, list):

            lines = []

            for item in value:
                lines.append(f"- {self._format_value(item)}")

            return "\n".join(lines)

        return self._format_number(value)

    def _get_number(self, data, *keys):

        if not isinstance(data, dict):
            return None

        for key in keys:

            value = data.get(key)

            if (
                value is not None
                and isinstance(value, (int, float))
                and not isinstance(value, bool)
            ):
                return float(value)

        return None

    def _get_nested(self, data, *keys):

        current = data

        for key in keys:

            if not isinstance(current, dict):
                return {}

            current = current.get(key, {})

        return current if isinstance(current, dict) else {}

    # --------------------------------------------------
    # PERIOD EXTRACTION
    # --------------------------------------------------

    def _get_period(self, data, *keys):

        if not isinstance(data, dict):
            return {}

        for key in keys:

            value = data.get(key)

            if isinstance(value, dict):
                return value

        return {}

    # --------------------------------------------------
    # GENERIC COMPARISON EXTRACTION
    # --------------------------------------------------

    def _extract_comparison_items(self, data):

        results = []

        def walk(value, name=""):

            if isinstance(value, dict):

                previous = self._get_period(
                    value,
                    "previous_week",
                    "previous_period"
                )

                last = self._get_period(
                    value,
                    "last_week",
                    "current_week",
                    "current_period"
                )

                if previous and last:

                    previous_cpa = self._get_number(
                        previous,
                        "cpa",
                        "cost_per_conversion"
                    )

                    last_cpa = self._get_number(
                        last,
                        "cpa",
                        "cost_per_conversion"
                    )

                    item_name = (
                        value.get("campaign_name")
                        or value.get("keyword")
                        or value.get("keyword_text")
                        or value.get("device")
                        or value.get("name")
                        or value.get("entity_name")
                        or name
                    )

                    if (
                        previous_cpa is not None
                        and last_cpa is not None
                    ):

                        results.append({
                            "name": str(item_name),
                            "previous_cpa": previous_cpa,
                            "last_cpa": last_cpa
                        })

                for key, item in value.items():

                    if isinstance(item, (dict, list)):
                        walk(item, str(key))

            elif isinstance(value, list):

                for index, item in enumerate(value):
                    walk(item, f"Item {index + 1}")

        walk(data)

        unique = {}

        for item in results:

            key = (
                item["name"],
                item["previous_cpa"],
                item["last_cpa"]
            )

            unique[key] = item

        return list(unique.values())

    # --------------------------------------------------
    # SEARCH-ONLY METRICS
    # --------------------------------------------------

    def _calculate_search_metrics(self, campaign_comparison):

        result = {
            "previous_cost": 0.0,
            "last_cost": 0.0,
            "previous_conversions": 0.0,
            "last_conversions": 0.0,
            "previous_cpa": None,
            "last_cpa": None,
            "cpa_change_percent": None
        }

        def walk(value, parent_name=""):

            if isinstance(value, dict):

                campaign_name = (
                    value.get("campaign_name")
                    or value.get("name")
                    or value.get("campaign")
                    or parent_name
                )

                campaign_name = str(
                    campaign_name
                ).strip().lower()

                previous = self._get_period(
                    value,
                    "previous_week",
                    "previous_period"
                )

                last = self._get_period(
                    value,
                    "last_week",
                    "current_week",
                    "current_period"
                )

                if (
                    campaign_name.startswith("search")
                    and previous
                    and last
                ):

                    previous_cost = self._get_number(
                        previous,
                        "cost",
                        "total_cost"
                    )

                    last_cost = self._get_number(
                        last,
                        "cost",
                        "total_cost"
                    )

                    previous_conversions = self._get_number(
                        previous,
                        "conversions",
                        "total_conversions"
                    )

                    last_conversions = self._get_number(
                        last,
                        "conversions",
                        "total_conversions"
                    )

                    result["previous_cost"] += (
                        previous_cost or 0
                    )

                    result["last_cost"] += (
                        last_cost or 0
                    )

                    result["previous_conversions"] += (
                        previous_conversions or 0
                    )

                    result["last_conversions"] += (
                        last_conversions or 0
                    )

                    return

                for key, item in value.items():

                    if isinstance(item, (dict, list)):
                        walk(item, str(key))

            elif isinstance(value, list):

                for item in value:
                    walk(item, parent_name)

        campaign_data = campaign_comparison

        if isinstance(campaign_comparison, dict):

            nested = campaign_comparison.get(
                "campaign_comparison"
            )

            if isinstance(nested, (dict, list)):
                campaign_data = nested

        walk(campaign_data)

        if result["previous_conversions"] > 0:

            result["previous_cpa"] = (
                result["previous_cost"]
                / result["previous_conversions"]
            )

        if result["last_conversions"] > 0:

            result["last_cpa"] = (
                result["last_cost"]
                / result["last_conversions"]
            )

        if (
            result["previous_cpa"] is not None
            and result["last_cpa"] is not None
            and result["previous_cpa"] > 0
        ):

            result["cpa_change_percent"] = (
                (
                    result["last_cpa"]
                    - result["previous_cpa"]
                )
                / result["previous_cpa"]
            ) * 100

        return result

    # --------------------------------------------------
    # PERFORMANCE SUMMARY
    # --------------------------------------------------

    def _build_performance_summary(
        self, campaign_comparison, search_metrics
    ):

        account = self._get_nested(
            campaign_comparison,
            "account_comparison"
        )

        previous = self._get_period(
            account,
            "previous_week",
            "previous_period"
        )

        last = self._get_period(
            account,
            "last_week",
            "current_week",
            "current_period"
        )

        previous_cost = self._get_number(
            previous, "cost", "total_cost"
        )

        last_cost = self._get_number(
            last, "cost", "total_cost"
        )

        previous_clicks = self._get_number(
            previous, "clicks", "total_clicks"
        )

        last_clicks = self._get_number(
            last, "clicks", "total_clicks"
        )

        previous_impressions = self._get_number(
            previous, "impressions", "total_impressions"
        )

        last_impressions = self._get_number(
            last, "impressions", "total_impressions"
        )

        previous_conversions = self._get_number(
            previous, "conversions", "total_conversions"
        )

        last_conversions = self._get_number(
            last, "conversions", "total_conversions"
        )

        previous_cpa = self._get_number(
            previous, "cpa"
        )

        last_cpa = self._get_number(
            last, "cpa"
        )

        if previous_cpa is None and previous_cost is not None:

            if previous_conversions and previous_conversions > 0:
                previous_cpa = previous_cost / previous_conversions

        if last_cpa is None and last_cost is not None:

            if last_conversions and last_conversions > 0:
                last_cpa = last_cost / last_conversions

        cpa_change = None

        if (
            previous_cpa is not None
            and last_cpa is not None
            and previous_cpa > 0
        ):

            cpa_change = (
                (last_cpa - previous_cpa)
                / previous_cpa
            ) * 100

        lines = [
            "## Performance Summary",
            "",
            "### Account-wide Performance",
            "",
            "| Metric | Previous Week | Last Week |",
            "|---|---:|---:|"
        ]

        metrics = [
            ("Cost", previous_cost, last_cost),
            ("Clicks", previous_clicks, last_clicks),
            ("Impressions", previous_impressions, last_impressions),
            ("Conversions", previous_conversions, last_conversions),
            ("CPA", previous_cpa, last_cpa)
        ]

        for label, old, new in metrics:

            lines.append(
                f"| {label} | "
                f"{self._format_number(old) if old is not None else 'N/A'} | "
                f"{self._format_number(new) if new is not None else 'N/A'} |"
            )

        lines.extend([
            "",
            "### Search-only Performance",
            "",
            "| Metric | Previous Week | Last Week |",
            "|---|---:|---:|"
        ])

        search_rows = [
            (
                "Search Cost",
                search_metrics["previous_cost"],
                search_metrics["last_cost"]
            ),
            (
                "Search Conversions",
                search_metrics["previous_conversions"],
                search_metrics["last_conversions"]
            ),
            (
                "Search CPA",
                search_metrics["previous_cpa"],
                search_metrics["last_cpa"]
            )
        ]

        for label, old, new in search_rows:

            lines.append(
                f"| {label} | "
                f"{self._format_number(old) if old is not None else 'N/A'} | "
                f"{self._format_number(new) if new is not None else 'N/A'} |"
            )

        lines.extend([
            "",
            "### CPA Change",
            ""
        ])

        if cpa_change is not None:

            lines.append(
                f"- Account-wide CPA change: **{cpa_change:+.2f}%**"
            )

        else:

            lines.append(
                "- Account-wide CPA change: N/A"
            )

        if search_metrics["cpa_change_percent"] is not None:

            lines.append(
                "- Search-only CPA change: "
                f"**{search_metrics['cpa_change_percent']:+.2f}%**"
            )

        else:

            lines.append(
                "- Search-only CPA change: N/A"
            )

        return "\n".join(lines)

    # --------------------------------------------------
    # COST RECONCILIATION
    # --------------------------------------------------

    def _build_reconciliation(self, findings):

        verification = findings.get(
            "current_period_verification", {}
        )

        campaign_comparison = findings.get(
            "campaign_comparison", {}
        )

        account = self._get_nested(
            campaign_comparison,
            "account_comparison"
        )

        account_delta = self._get_number(
            campaign_comparison,
            "account_cost_change",
            "cost_change",
            "cost_delta"
        )

        if account_delta is None:

            account_delta = self._get_number(
                account,
                "account_cost_change",
                "cost_change",
                "cost_delta"
            )

        campaign_delta = self._get_number(
            campaign_comparison,
            "campaign_cost_change_total",
            "campaign_cost_change",
            "campaign_cost_delta"
        )

        difference = self._get_number(
            campaign_comparison,
            "reconciliation_difference"
        )

        if difference is None:

            difference = self._get_number(
                account,
                "reconciliation_difference"
            )

        reconciliation_verified = (
            campaign_comparison.get(
                "reconciliation_verified"
            )
        )

        if reconciliation_verified is None:

            reconciliation_verified = account.get(
                "reconciliation_verified"
            )

        if (
            difference is None
            and account_delta is not None
            and campaign_delta is not None
        ):

            difference = account_delta - campaign_delta

        lines = [
            "## Cost Reconciliation",
            ""
        ]

        if account_delta is not None:

            lines.append(
                f"- Account cost change: "
                f"**${self._format_number(account_delta)}**"
            )

        if campaign_delta is not None:

            lines.append(
                f"- Campaign cost change: "
                f"**${self._format_number(campaign_delta)}**"
            )

        if difference is not None:

            lines.append(
                f"- Difference: "
                f"**${self._format_number(difference)}**"
            )

            if reconciliation_verified is not None:

                status = (
                    "Verified"
                    if reconciliation_verified is True
                    else "Mismatch"
                )

            else:

                status = (
                    "Verified"
                    if abs(difference) < 0.01
                    else "Mismatch"
                )

            lines.append(
                f"- Reconciliation status: **{status}**"
            )

        else:

            lines.append(
                "- Campaign/account cost reconciliation: "
                "Insufficient comparison data."
            )

        verified = verification.get("verified")

        if verified is not None:

            lines.append(
                f"- Raw-data verification: **{verified}**"
            )

        mismatches = verification.get("mismatches")

        if mismatches:

            lines.append("")
            lines.append("### Verification Mismatches")
            lines.append(self._format_value(mismatches))

        return "\n".join(lines)

    # --------------------------------------------------
    # GA4 GOOGLE / CPC CONVERSION EXTRACTION
    # --------------------------------------------------

    def _find_google_cpc_conversions(self, data):

        matches = []

        def walk(value):

            if isinstance(value, dict):

                source = str(
                    value.get("session_source")
                    or value.get("source")
                    or ""
                ).strip().lower()

                medium = str(
                    value.get("session_medium")
                    or value.get("medium")
                    or ""
                ).strip().lower()

                label = str(
                    value.get("source_medium")
                    or value.get("source / medium")
                    or ""
                ).strip().lower()

                is_google_cpc = (
                    source == "google" and medium == "cpc"
                ) or label in (
                    "google / cpc",
                    "google/cpc",
                    "google|cpc"
                )

                if is_google_cpc:

                    conversions = self._get_number(
                        value,
                        "key_event_conversions",
                        "conversions",
                        "total_conversions",
                        "key_events",
                        "total_key_events",
                        "conversion_count"
                    )

                    if conversions is not None:
                        matches.append(conversions)

                for item in value.values():

                    if isinstance(item, (dict, list)):
                        walk(item)

            elif isinstance(value, list):

                for item in value:
                    walk(item)

        walk(data)

        if not matches:
            return None

        return sum(matches)

    # --------------------------------------------------
    # CHANGE HISTORY EXTRACTION
    # --------------------------------------------------

    def _extract_change_events(self, data):

        events = []

        def walk(value, parent_entity=None):

            if isinstance(value, dict):

                current_entity = (
                    value.get("campaign_name")
                    or value.get("entity_name")
                    or value.get("campaign")
                    or value.get("entity")
                    or parent_entity
                )

                event_id = value.get("change_event_id")

                if event_id:

                    events.append({
                        "id": str(event_id),

                        "entity": (
                            current_entity or "Account"
                        ),

                        "change_type": (
                            value.get("change_type")
                            or value.get("field")
                            or value.get("change")
                            or "Account change"
                        ),

                        "old_value": value.get("old_value"),

                        "new_value": value.get("new_value"),

                        "timestamp": value.get("timestamp")
                    })

                for key, item in value.items():

                    if isinstance(item, (dict, list)):

                        inherited_entity = current_entity

                        if (
                            inherited_entity is None
                            and isinstance(key, str)
                            and key.lower().startswith("search")
                        ):
                            inherited_entity = key

                        walk(item, inherited_entity)

            elif isinstance(value, list):

                for item in value:
                    walk(item, parent_entity)

        walk(data)

        unique = {}

        for event in events:
            unique[event["id"]] = event

        return list(unique.values())

    # --------------------------------------------------
    # CLIENT RECOMMENDATIONS
    # --------------------------------------------------

    def _build_client_recommendations(
        self, findings, search_metrics
    ):

        recommendations = []

        campaign_data = findings.get(
            "campaign_comparison", {}
        )

        campaign_items = self._extract_comparison_items(
            campaign_data
        )

        campaign_items.sort(
            key=lambda item: (
                item["last_cpa"] - item["previous_cpa"]
            ),
            reverse=True
        )

        for item in campaign_items:

            if (
                item["previous_cpa"] > 0
                and item["last_cpa"] > item["previous_cpa"]
            ):

                change = (
                    (
                        item["last_cpa"]
                        - item["previous_cpa"]
                    )
                    / item["previous_cpa"]
                ) * 100

                recommendations.append(
                    f"**Review {item['name']}:** CPA increased "
                    f"from {item['previous_cpa']:.2f} to "
                    f"{item['last_cpa']:.2f} "
                    f"(+{change:.2f}%). Investigate search terms, "
                    "bidding and conversion performance before "
                    "making budget changes."
                )

                break

        search_change = search_metrics.get(
            "cpa_change_percent"
        )

        if search_change is not None and search_change > 0:

            recommendations.append(
                f"**Review Search performance:** Search-only CPA "
                f"increased by {search_change:.2f}%. Prioritize "
                "campaigns with the largest deterioration."
            )

        # Keyword recommendations

        keyword_data = findings.get(
            "keyword_comparison", {}
        )

        keyword_items = self._extract_comparison_items(
            keyword_data
        )

        deteriorated_keywords = []

        for item in keyword_items:

            if (
                item["previous_cpa"] > 0
                and item["last_cpa"] > item["previous_cpa"]
            ):

                change = (
                    (
                        item["last_cpa"]
                        - item["previous_cpa"]
                    )
                    / item["previous_cpa"]
                ) * 100

                deteriorated_keywords.append({
                    "name": item["name"],
                    "change": change,
                    "previous": item["previous_cpa"],
                    "last": item["last_cpa"]
                })

        deteriorated_keywords.sort(
            key=lambda item: item["change"],
            reverse=True
        )

        if deteriorated_keywords:

            details = []

            for item in deteriorated_keywords[:5]:

                details.append(
                    f"{item['name']} "
                    f"({item['previous']:.2f} to "
                    f"{item['last']:.2f}, "
                    f"+{item['change']:.2f}%)"
                )

            recommendations.append(
                "**Investigate deteriorating keywords:** "
                + "; ".join(details)
                + ". Review search intent, search terms and "
                "conversion volume before changing bids."
            )

        elif keyword_data:

            recommendations.append(
                "**Keyword monitoring:** No increasing keyword CPA "
                "could be identified from the available comparison data."
            )

        # Device recommendations

        device_data = findings.get(
            "device_comparison", {}
        )

        device_items = self._extract_comparison_items(
            device_data
        )

        deteriorated_devices = []

        for item in device_items:

            if (
                item["previous_cpa"] > 0
                and item["last_cpa"] > item["previous_cpa"]
            ):

                change = (
                    (
                        item["last_cpa"]
                        - item["previous_cpa"]
                    )
                    / item["previous_cpa"]
                ) * 100

                deteriorated_devices.append({
                    "name": item["name"],
                    "change": change,
                    "previous": item["previous_cpa"],
                    "last": item["last_cpa"]
                })

        deteriorated_devices.sort(
            key=lambda item: item["change"],
            reverse=True
        )

        if deteriorated_devices:

            details = []

            for item in deteriorated_devices:

                details.append(
                    f"{item['name']} "
                    f"({item['previous']:.2f} to "
                    f"{item['last']:.2f}, "
                    f"+{item['change']:.2f}%)"
                )

            recommendations.append(
                "**Investigate device performance:** "
                + "; ".join(details)
                + ". Review device-level conversion rates and "
                "landing-page experience before adjusting bids."
            )

        elif device_data:

            recommendations.append(
                "**Device monitoring:** No increasing device CPA "
                "could be identified from the available comparison data."
            )

        # GA4 comparison

        ga4_data = findings.get(
            "ga4_analysis", {}
        )

        ga4_conversions = self._find_google_cpc_conversions(
            ga4_data
        )

        campaign_analysis = findings.get(
            "campaign_analysis", {}
        )

        account_metrics = campaign_analysis.get(
            "overall_metrics", {}
        )

        ads_conversions = self._get_number(
            account_metrics,
            "total_conversions",
            "conversions"
        )

        if (
            ga4_conversions is not None
            and ads_conversions is not None
        ):

            gap = ads_conversions - ga4_conversions

            recommendations.append(
                "**Validate conversion measurement:** Google Ads "
                f"reports {ads_conversions:.2f} conversions, while "
                f"GA4 Google/CPC reports {ga4_conversions:.2f}. "
                f"The difference is {gap:.2f}. Review attribution "
                "settings, conversion definitions, consent and "
                "reporting date ranges. This difference alone does "
                "not establish a tracking error."
            )

        elif ga4_data:

            recommendations.append(
                "**Validate GA4 conversion measurement:** The "
                "Google Ads and GA4 Google/CPC conversion figures "
                "could not be compared automatically. Confirm that "
                "both reports use compatible conversion definitions "
                "and reporting periods."
            )

        # Change history

        change_data = findings.get(
            "change_history", {}
        )

        events = self._extract_change_events(
            change_data
        )

        if events:

            details = []

            for event in events[:5]:

                description = (
                    f"{event['id']}: {event['entity']} - "
                    f"{event['change_type']}"
                )

                if event["old_value"] is not None:

                    description += (
                        f" ({event['old_value']} -> "
                        f"{event['new_value']})"
                    )

                details.append(description)

            recommendations.append(
                "**Review account change history:** "
                + "; ".join(details)
                + ". Compare these events with the performance "
                "timeline. Their timing does not prove causation."
            )

        elif change_data:

            recommendations.append(
                "**Review account change history:** No specific "
                "change event IDs were identified in the available data."
            )

        # Monitoring

        recommendations.append(
            "**Monitor the next reporting period:** Track "
            "account-wide CPA, Search CPA, campaign spend and "
            "conversions weekly. Evaluate approved changes using "
            "the next comparable reporting period."
        )

        lines = [
            "## Client Recommendations",
            ""
        ]

        for index, recommendation in enumerate(
            recommendations, start=1
        ):

            lines.append(
                f"{index}. {recommendation}"
            )

            lines.append("")

        return "\n".join(lines)

    # --------------------------------------------------
    # SOURCE IDS
    # --------------------------------------------------

    def _build_source_references(self, source_ids):

        if not source_ids:

            return (
                "## Source References\n\n"
                "No source row IDs or change event IDs were provided."
            )

        lines = [
            "## Source References",
            ""
        ]

        for source_id in sorted(set(source_ids)):
            lines.append(f"- `{source_id}`")

        return "\n".join(lines)

    # --------------------------------------------------
    # FINDINGS PREPARATION
    # --------------------------------------------------

    def _prepare_findings(
        self, findings, search_metrics, source_ids
    ):

        sections = []

        sections.append(
            self._build_performance_summary(
                findings.get("campaign_comparison", {}),
                search_metrics
            )
        )

        sections.append(
            self._build_reconciliation(findings)
        )

        sections.append(
            self._build_client_recommendations(
                findings,
                search_metrics
            )
        )

        excluded_keys = {
            "campaign_comparison",
            "campaign_analysis"
        }

        display_names = {
            "current_period_verification":
                "Current Period Verification",

            "previous_period_verification":
                "Previous Period Verification",

            "keyword_analysis":
                "Keyword Analysis",

            "keyword_comparison":
                "Keyword Comparison",

            "device_analysis":
                "Device Analysis",

            "device_comparison":
                "Device Comparison",

            "change_history":
                "Google Ads Change History",

            "ga4_analysis":
                "GA4 Source / Medium Analysis",

            "landing_page_analysis":
                "GA4 Landing Page Analysis"
        }

        for key, value in findings.items():

            if key in excluded_keys:
                continue

            title = display_names.get(
                key,
                key.replace("_", " ").title()
            )

            sections.append(
                f"## {title}\n\n"
                f"{self._format_value(value)}"
            )

        campaign_comparison = findings.get(
            "campaign_comparison"
        )

        if campaign_comparison:

            sections.append(
                "## Detailed Campaign Comparison\n\n"
                + self._format_value(campaign_comparison)
            )

        sections.append(
            self._build_source_references(source_ids)
        )

        return "\n\n".join(sections)

    # --------------------------------------------------
    # REPORT GENERATION
    # --------------------------------------------------

    def generate_report(
        self,
        client_id,
        start_date,
        end_date,
        summary,
        findings,
        source_ids
    ):

        if not re.fullmatch(
            r"[a-zA-Z0-9_-]+",
            str(client_id)
        ):

            return {
                "status": "error",
                "message": "Invalid client ID."
            }

        try:

            parsed_start = datetime.strptime(
                start_date, "%Y-%m-%d"
            )

            parsed_end = datetime.strptime(
                end_date, "%Y-%m-%d"
            )

            if parsed_start > parsed_end:

                return {
                    "status": "error",
                    "message": "Start date cannot be after end date."
                }

        except (ValueError, TypeError):

            return {
                "status": "error",
                "message": "Dates must use YYYY-MM-DD format."
            }

        if isinstance(findings, str):

            try:
                findings = json.loads(findings)

            except json.JSONDecodeError:

                return {
                    "status": "error",
                    "message": "Findings must contain valid JSON."
                }

        if not isinstance(findings, dict):

            return {
                "status": "error",
                "message": "Findings must be a dictionary."
            }

        if not isinstance(source_ids, list):
            source_ids = []

        search_metrics = self._calculate_search_metrics(
            findings.get("campaign_comparison", {})
        )

        findings_content = self._prepare_findings(
            findings,
            search_metrics,
            source_ids
        )

        generated_at = datetime.now(
            timezone.utc
        ).strftime("%Y-%m-%d %H:%M:%S UTC")

        report_content = f"""# Weekly Google Ads Performance Report

**Client:** {client_id}

**Reporting Period:** {start_date} to {end_date}

**Generated At:** {generated_at}

---

## Executive Summary

{summary}

---

{findings_content}

---

## Data Limitations

- Google Ads and GA4 conversion totals may differ because of attribution models, conversion definitions, consent and reporting date ranges.
- A change event occurring during the reporting period does not independently prove that it caused a performance change.
- Recommendations are based on the available fixture data and should be validated before account changes are made.

---

*End of Report*
"""

        filename = (
            f"{client_id}_{start_date}_to_{end_date}.md"
        )

        report_path = (
            self.reports_dir / filename
        ).resolve()

        if self.reports_dir not in report_path.parents:

            return {
                "status": "error",
                "message": "Invalid report path."
            }

        try:

            report_path.write_text(
                report_content,
                encoding="utf-8"
            )

            return {
                "status": "success",
                "client_id": client_id,
                "start_date": start_date,
                "end_date": end_date,
                "path": str(report_path),
                "message": "Weekly report generated successfully."
            }

        except OSError as error:

            return {
                "status": "error",
                "message": f"Report generation failed: {error}"
            }