import json
from datetime import date

from app.tools.web_search import web_search


DATE_RANGE_TOOLS = {
    "get_campaign_analysis",
    "get_campaign_verification",
    "get_campaign_comparison",
    "get_keyword_analysis",
    "get_keyword_comparison",
    "get_device_analysis",
    "get_device_comparison",
    "get_change_history",
    "get_ga4_analysis",
    "get_landing_page_analysis",
    "compare_ads_ga4_conversions",
    "generate_weekly_report"
}


class ToolExecutor:

    def __init__(self, agent_tools):
        self.agent_tools = agent_tools

        self.available_tools = {
            "get_campaign_analysis": agent_tools.get_campaign_analysis,
            "get_campaign_verification": agent_tools.get_campaign_verification,
            "get_campaign_comparison": agent_tools.get_campaign_comparison,
            "get_keyword_analysis": agent_tools.get_keyword_analysis,
            "get_keyword_comparison": agent_tools.get_keyword_comparison,
            "get_device_analysis": agent_tools.get_device_analysis,
            "get_device_comparison": agent_tools.get_device_comparison,
            "get_change_history": agent_tools.get_change_history,
            "get_ga4_analysis": agent_tools.get_ga4_analysis,
            "get_landing_page_analysis": agent_tools.get_landing_page_analysis,
            "compare_ads_ga4_conversions": (
                agent_tools.compare_ads_ga4_conversions
            ),
            "generate_weekly_report": agent_tools.generate_weekly_report,
            "web_search": web_search
        }

    def execute(self, tool_name, arguments):

        if tool_name not in self.available_tools:
            raise ValueError("Tool not available")

        if isinstance(arguments, str):
            try:
                arguments = json.loads(arguments)
            except json.JSONDecodeError:
                raise ValueError("Invalid JSON arguments")

        if not isinstance(arguments, dict):
            raise ValueError("Invalid tool arguments")

        if tool_name in DATE_RANGE_TOOLS:
            start_date, end_date = self._validate_date_range(arguments)

            return self.available_tools[tool_name](
                start_date,
                end_date
            )

        if tool_name == "web_search":
            query, max_results = self._validate_web_search(arguments)

            return self.available_tools[tool_name](
                query,
                max_results
            )

        raise ValueError("Tool not available")

    def _validate_date_range(self, arguments):

        if set(arguments.keys()) != {"start_date", "end_date"}:
            raise ValueError("Invalid date arguments")

        start_date = arguments["start_date"]
        end_date = arguments["end_date"]

        if not isinstance(start_date, str) or not isinstance(end_date, str):
            raise ValueError("Dates must be strings")

        try:
            start = date.fromisoformat(start_date)
            end = date.fromisoformat(end_date)
        except ValueError:
            raise ValueError("Invalid date format. Use YYYY-MM-DD")

        if start > end:
            raise ValueError("Start date cannot be after end date")

        return start_date, end_date

    def _validate_web_search(self, arguments):

        if not set(arguments.keys()).issubset({"query", "max_results"}):
            raise ValueError("Invalid search arguments")

        query = arguments.get("query")

        if not isinstance(query, str) or not query.strip():
            raise ValueError("Invalid search query")

        max_results = arguments.get("max_results", 5)

        if isinstance(max_results, bool) or not isinstance(max_results, int):
            raise ValueError("Invalid max_results")

        if max_results < 1 or max_results > 10:
            raise ValueError("Invalid max_results")

        return query.strip(), max_results
