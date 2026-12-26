from typing import Any
from urllib.parse import quote_plus

import httpx


def web_search(query: str, max_results: int = 5) -> list[dict[str, Any]]:
    """Search the public web via DuckDuckGo Instant Answer API.

    Results are strictly public web context and must be kept separate
    from private client Google Ads / GA4 fixture data.
    """
    if not isinstance(query, str) or not query.strip():
        return []

    limit = max(1, min(int(max_results), 10))
    url = f"https://api.duckduckgo.com/?q={quote_plus(query.strip())}&format=json&no_html=1&skip_disambig=1"

    try:
        with httpx.Client(timeout=8.0) as client:
            resp = client.get(url)
            resp.raise_for_status()
            data = resp.json()
    except Exception as exc:
        return [
            {
                "title": "Public web search unavailable",
                "url": "",
                "snippet": f"Search failed: {exc}",
                "source": "public_web",
            }
        ]

    results: list[dict[str, Any]] = []

    if data.get("AbstractText"):
        results.append(
            {
                "title": data.get("Heading") or query.strip(),
                "url": data.get("AbstractURL") or "",
                "snippet": data["AbstractText"],
                "source": "public_web",
            }
        )

    for topic in data.get("RelatedTopics", []):
        if len(results) >= limit:
            break
        if isinstance(topic, dict) and topic.get("Text"):
            results.append(
                {
                    "title": topic["Text"].split(" - ")[0][:100],
                    "url": topic.get("FirstURL") or "",
                    "snippet": topic["Text"],
                    "source": "public_web",
                }
            )
        elif isinstance(topic, dict) and isinstance(topic.get("Topics"), list):
            for sub in topic["Topics"]:
                if len(results) >= limit:
                    break
                if isinstance(sub, dict) and sub.get("Text"):
                    results.append(
                        {
                            "title": sub["Text"].split(" - ")[0][:100],
                            "url": sub.get("FirstURL") or "",
                            "snippet": sub["Text"],
                            "source": "public_web",
                        }
                    )

    return results[:limit]
