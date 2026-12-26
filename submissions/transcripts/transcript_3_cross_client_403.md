# Transcript 3: Cross-Client 403 Refusal
- Session client: `acme`
- Attempt: Cross-tenant (`globex` / `initech`) or path-traversal tool/API access
- Expected outcome: HTTP `403` / deterministic client-scoping refusal with zero cross-client fixture leakage.
