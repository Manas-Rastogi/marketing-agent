# Marketing Agent — Technical Write-Up

## Architecture
FastAPI SSE `/chat` endpoint on port `8080` backed by LangGraph and SQLite session persistence, reading client fixtures from `FIXTURES_DIR` (default `./fixtures`, covering `2026-10-12` to `2026-12-06`).

## Tools & Rationale
Campaign comparison/analysis, keyword metrics, change history, GA4 source/medium & landing-page readers, and Ads-vs-GA4 cross-check tools keep fixture reads centralized and swap-ready.

## Anti-Hallucination & Reconciliation
All figures come from tool/code outputs with `row_id` and `change_event_id` citations, additive CPA decomposition (`spend + conversion + remainder = total`), and `supported` / `ruled out` / `cannot be determined` labels. Note: in `acme` CPA audit (`response13`), rounded per-campaign totals sum to `+$1.49` vs. `+$1.50` net (`$0.01` rounding), and GA4 `"google / cpc"` returned `0.0` conversions.

## Restrictions (Code vs. Prompt)
- Enforced in code: client-ID scoping on every tool call (`403` on cross-client/path-traversal attempts), fixture-root resolution, and deterministic verification checks.
- Enforced in prompt: honesty caveats, paid vs. organic framing, and source-citation formatting.

## Human-in-the-Loop & Next Steps
Bid/budget edits, live API writes, and client report sign-off remain human-only. Next steps: add automated rounding/sum assertions and GA4 property-mapping validation.
