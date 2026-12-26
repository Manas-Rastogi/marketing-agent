class GA4Tools:

    def __init__(self, data_service):
        self.data_service = data_service

    def get_source_medium_metrics(
        self,
        session_client_id,
        requested_client_id,
        start_date,
        end_date
    ):
        data = self.data_service.read_json(
            session_client_id,
            requested_client_id,
            "ga4_source_medium.json"
        )

        rows = data["rows"]

        filtered_rows = [
            row for row in rows
            if start_date <= row["date"] <= end_date
        ]

        return filtered_rows

    def get_landing_page_metrics(
        self,
        session_client_id,
        requested_client_id,
        start_date,
        end_date
    ):
        data = self.data_service.read_json(
            session_client_id,
            requested_client_id,
            "ga4_landing_page.json"
        )

        rows = data["rows"]

        filtered_rows = [
            row for row in rows
            if start_date <= row["date"] <= end_date
        ]

        return filtered_rows