import math


class AnalysisService:

    def calculate_metrics(self, rows):

        total_cost = 0
        total_clicks = 0
        total_impressions = 0
        total_conversions = 0

        row_ids = []

        for row in rows:
            total_cost += row["cost"]
            total_clicks += row["clicks"]
            total_impressions += row["impressions"]
            total_conversions += row["conversions"]

            row_ids.append(row["row_id"])

        cpa = (
            total_cost / total_conversions
            if total_conversions > 0 else None
        )

        return {
            "total_cost": round(total_cost, 2),
            "total_clicks": total_clicks,
            "total_impressions": total_impressions,
            "total_conversions": total_conversions,
            "cpa": round(cpa, 2) if cpa is not None else None,
            "source_row_ids": row_ids
        }

    # Independent calculation directly from raw fixture rows.
    def _calculate_raw_metrics_independently(self, raw_rows):

        total_cost = sum(
            float(row["cost"]) for row in raw_rows
        )

        total_clicks = sum(
            int(row["clicks"]) for row in raw_rows
        )

        total_impressions = sum(
            int(row["impressions"]) for row in raw_rows
        )

        # Preserve decimal conversions.
        total_conversions = sum(
            float(row["conversions"]) for row in raw_rows
        )

        cpa = (
            total_cost / total_conversions
            if total_conversions > 0 else None
        )

        return {
            "total_cost": round(total_cost, 2),
            "total_clicks": total_clicks,
            "total_impressions": total_impressions,
            "total_conversions": total_conversions,
            "cpa": round(cpa, 2) if cpa is not None else None,
            "source_row_ids": [
                row["row_id"] for row in raw_rows
            ]
        }

    # Verify calculated metrics against independent raw calculations.
    def verify_metrics(self, raw_rows, calculated_metrics):

        raw_metrics = self._calculate_raw_metrics_independently(
            raw_rows
        )

        mismatches = []

        metrics_to_check = [
            "total_cost",
            "total_clicks",
            "total_impressions",
            "total_conversions",
            "cpa",
            "source_row_ids"
        ]

        for metric in metrics_to_check:

            reported = calculated_metrics.get(metric)
            verified = raw_metrics[metric]

            if (
                isinstance(reported, (int, float))
                and isinstance(verified, (int, float))
            ):

                is_matching = math.isclose(
                    reported,
                    verified,
                    rel_tol=1e-9,
                    abs_tol=1e-9
                )

            else:

                is_matching = reported == verified

            if not is_matching:

                mismatches.append({
                    "metric": metric,
                    "reported_value": reported,
                    "verified_value": verified
                })

        return {
            "verified": len(mismatches) == 0,
            "mismatches": mismatches,
            "verified_metrics": raw_metrics,
            "verification_method": "independent_raw_data_calculation"
        }

    def compare_periods(self, previous_rows, last_rows):

        previous = self.calculate_metrics(previous_rows)
        last = self.calculate_metrics(last_rows)

        previous_cpa = previous["cpa"]
        last_cpa = last["cpa"]

        if previous_cpa is None or previous_cpa == 0 or last_cpa is None:

            return {
                "previous_week": previous,
                "last_week": last,
                "cpa_change": None,
                "cpa_change_percent": None,
                "drivers": None,
                "explanation": (
                    "CPA change cannot be determined because "
                    "valid conversions are unavailable."
                )
            }

        cpa_change = last_cpa - previous_cpa

        cpa_change_percent = round(
            (cpa_change / previous_cpa) * 100, 2
        )

        previous_cost = previous["total_cost"]
        last_cost = last["total_cost"]

        previous_conversions = previous["total_conversions"]
        last_conversions = last["total_conversions"]

        if previous_conversions <= 0 or last_conversions <= 0:

            drivers = None

        else:

            spend_contribution = (
                (last_cost - previous_cost) / previous_conversions
            )

            conversion_contribution = last_cost * (
                (1 / last_conversions) -
                (1 / previous_conversions)
            )

            rounded_spend = round(spend_contribution, 2)
            rounded_conversion = round(conversion_contribution, 2)

            unexplained = round(
                cpa_change - rounded_spend - rounded_conversion, 2
            )

            drivers = {
                "spend_contribution": rounded_spend,
                "conversion_contribution": rounded_conversion,
                "unexplained_remainder": unexplained
            }

        return {
            "previous_week": previous,
            "last_week": last,
            "cpa_change": round(cpa_change, 2),
            "cpa_change_percent": cpa_change_percent,
            "drivers": drivers
        }

    def breakdown_by_campaign(self, rows):

        campaigns = {}

        for row in rows:

            campaign_name = row["campaign_name"]

            if campaign_name not in campaigns:
                campaigns[campaign_name] = []

            campaigns[campaign_name].append(row)

        result = {}

        for campaign_name, campaign_rows in campaigns.items():

            result[campaign_name] = self.calculate_metrics(
                campaign_rows
            )

        return result

    def compare_campaigns(self, previous_rows, last_rows):

        previous_campaigns = self.breakdown_by_campaign(previous_rows)
        last_campaigns = self.breakdown_by_campaign(last_rows)

        all_campaigns = set(previous_campaigns) | set(last_campaigns)

        result = {}

        for campaign_name in sorted(all_campaigns):

            previous = previous_campaigns.get(campaign_name)
            last = last_campaigns.get(campaign_name)

            result[campaign_name] = self._compare_group(
                previous, last, "Campaign"
            )

        return result

    def breakdown_by_keyword(self, rows):

        keywords = {}

        for row in rows:

            keyword_name = (
                row["campaign_name"] + " | " + row["keyword"]
            )

            if keyword_name not in keywords:
                keywords[keyword_name] = []

            keywords[keyword_name].append(row)

        result = {}

        for keyword_name, keyword_rows in keywords.items():

            result[keyword_name] = self.calculate_metrics(
                keyword_rows
            )

        return result

    def compare_keywords(self, previous_rows, last_rows):

        previous_keywords = self.breakdown_by_keyword(previous_rows)
        last_keywords = self.breakdown_by_keyword(last_rows)

        all_keywords = set(previous_keywords) | set(last_keywords)

        result = {}

        for keyword_name in sorted(all_keywords):

            previous = previous_keywords.get(keyword_name)
            last = last_keywords.get(keyword_name)

            result[keyword_name] = self._compare_group(
                previous, last, "Keyword"
            )

        return result

    def breakdown_by_device(self, rows):

        devices = {}

        for row in rows:

            device_name = row["device"]

            if device_name not in devices:
                devices[device_name] = []

            devices[device_name].append(row)

        result = {}

        for device_name, device_rows in devices.items():

            result[device_name] = self.calculate_metrics(
                device_rows
            )

        return result

    def compare_devices(self, previous_rows, last_rows):

        previous_devices = self.breakdown_by_device(previous_rows)
        last_devices = self.breakdown_by_device(last_rows)

        all_devices = set(previous_devices) | set(last_devices)

        result = {}

        for device_name in sorted(all_devices):

            previous = previous_devices.get(device_name)
            last = last_devices.get(device_name)

            result[device_name] = self._compare_group(
                previous, last, "Device"
            )

        return result

    def _compare_group(self, previous, last, group_name):

        if previous is None or last is None:

            return {
                "previous_week": previous,
                "last_week": last,
                "status": f"{group_name} missing in one period"
            }

        previous_cpa = previous["cpa"]
        last_cpa = last["cpa"]

        if previous_cpa is None or last_cpa is None:

            return {
                "previous_week": previous,
                "last_week": last,
                "cpa_change": None,
                "cpa_change_percent": None,
                "status": "CPA cannot be determined"
            }

        cpa_change = round(last_cpa - previous_cpa, 2)

        if previous_cpa != 0:
            cpa_change_percent = round(
                (cpa_change / previous_cpa) * 100, 2
            )
        else:
            cpa_change_percent = None

        return {
            "previous_week": previous,
            "last_week": last,
            "cpa_change": cpa_change,
            "cpa_change_percent": cpa_change_percent
        }

    def analyze_change_history(self, rows):

        changes = []

        for row in rows:

            changes.append({
                "change_event_id": row["change_event_id"],
                "timestamp_utc": row["timestamp_utc"],
                "user_email": row["user_email"],
                "resource_type": row["resource_type"],
                "resource_name": row["resource_name"],
                "change_type": row["change_type"],
                "old_value": row["old_value"],
                "new_value": row["new_value"]
            })

        changes.sort(
            key=lambda row: row["timestamp_utc"]
        )

        return changes

    def analyze_ga4_source_medium(self, rows):

        sources = {}

        for row in rows:

            source = row["session_source"]
            medium = row["session_medium"]

            source_medium = source + " / " + medium

            if source_medium not in sources:

                sources[source_medium] = {
                    "sessions": 0,
                    "total_users": 0,
                    "engaged_sessions": 0,
                    "key_event_conversions": 0,
                    "purchase_revenue": 0,
                    "source_row_ids": []
                }

            sources[source_medium]["sessions"] += row["sessions"]
            sources[source_medium]["total_users"] += row["total_users"]
            sources[source_medium]["engaged_sessions"] += row["engaged_sessions"]

            sources[source_medium]["key_event_conversions"] += (
                row["key_event_conversions"]
            )

            sources[source_medium]["purchase_revenue"] += (
                row["purchase_revenue"]
            )

            sources[source_medium]["source_row_ids"].append(
                row["row_id"]
            )

        return sources

    def analyze_ga4_landing_pages(self, rows):

        landing_pages = {}

        for row in rows:

            page = row["landing_page"]
            source = row["session_source"]
            medium = row["session_medium"]

            key = source + " / " + medium + " | " + page

            if key not in landing_pages:

                landing_pages[key] = {
                    "sessions": 0,
                    "total_users": 0,
                    "engaged_sessions": 0,
                    "key_event_conversions": 0,
                    "purchase_revenue": 0,
                    "source_row_ids": []
                }

            landing_pages[key]["sessions"] += row["sessions"]
            landing_pages[key]["total_users"] += row["total_users"]
            landing_pages[key]["engaged_sessions"] += row["engaged_sessions"]

            landing_pages[key]["key_event_conversions"] += (
                row["key_event_conversions"]
            )

            landing_pages[key]["purchase_revenue"] += (
                row["purchase_revenue"]
            )

            landing_pages[key]["source_row_ids"].append(
                row["row_id"]
            )

        return landing_pages

    def compare_ads_ga4_conversions(self, ads_rows, ga4_rows):

        # Google Ads conversions.
        ads_conversions = sum(
            row["conversions"] for row in ads_rows
        )

        # Only CPC traffic is included.
        paid_ga4_rows = [
            row for row in ga4_rows
            if row.get("session_medium") == "cpc"
        ]

        # GA4 paid conversions.
        ga4_conversions = sum(
            row["key_event_conversions"]
            for row in paid_ga4_rows
        )

        difference = ads_conversions - ga4_conversions

        return {
            "ads_conversions": ads_conversions,
            "ga4_conversions": ga4_conversions,
            "difference": difference,
            "source_ads_row_ids": [
                row["row_id"] for row in ads_rows
            ],
            "source_ga4_row_ids": [
                row["row_id"] for row in paid_ga4_rows
            ],
            "filter_applied": "session_medium = cpc",
            "note": (
                "Google Ads and GA4 conversions may differ because "
                "of different attribution and measurement methods."
            )
        }