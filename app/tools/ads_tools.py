class AdsTools:

    def __init__(self, data_service):
        self.data_service = data_service

    def get_campaign_metrics(
        self,
        session_client_id,
        requested_client_id,
        start_date,
        end_date
    ):
        data = self.data_service.read_json(
            session_client_id,
            requested_client_id,
            "ads_campaign_daily.json"
        )

        rows = data["rows"]

        filtered_rows = [
            row for row in rows
            if start_date <= row["date"] <= end_date
        ]

        return filtered_rows

    def get_keyword_metrics(
        self,
        session_client_id,
        requested_client_id,
        start_date,
        end_date
    ):
        data = self.data_service.read_json(
            session_client_id,
            requested_client_id,
            "ads_keyword_daily.json"
        )

        rows = data["rows"]

        filtered_rows = [
            row for row in rows
            if start_date <= row["date"] <= end_date
        ]

        return filtered_rows

    def get_change_history(
        self,
        session_client_id,
        requested_client_id,
        start_date,
        end_date
    ):
        data = self.data_service.read_json(
            session_client_id,
            requested_client_id,
            "ads_change_history.json"
        )

        rows = data["rows"]

        filtered_rows = [
            row for row in rows
            if start_date <= row["timestamp_utc"][:10] <= end_date
        ]

        return filtered_rows