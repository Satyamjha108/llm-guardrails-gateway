# Security Policy

## Reporting a Vulnerability

Please report security vulnerabilities in **LLM Guardrails Gateway** privately through GitHub Security Advisories rather than opening a public issue. Include reproduction steps, affected guardrail rules or endpoints, and impact details.

## Implemented Controls

- **Prompt-Injection Defense**: `src/guardrails.py:check_prompt_injection` blocks known jailbreak/override attempts with HTTP `400`.
- **PII Redaction**: `src/guardrails.py:redact_pii` redacts emails, PAN, Aadhaar, and phone numbers prior to caching and upstream routing.
- **HTTP Security Headers**: `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, and `Permissions-Policy: camera=(), microphone=(), geolocation=()`.
- **Request Tracing**: `X-Request-ID` propagation and generation across responses and structured JSON logs.
- **Rate Limiting**: Per-IP sliding-window throttling configurable via `RATE_LIMIT_MAX` (default `120` requests/minute) returning HTTP `429` with `Retry-After`.
- **Safe Error Handling**: Unhandled exceptions return sanitized JSON (`{"error", "request_id"}`) without leaking stack traces.

## Out of Scope / Recommended for Production

- Add API key/JWT authentication, per-tenant token budgets, and TLS termination behind an ingress gateway.
- Pair regex-based guardrails with classifier/ML-based prompt-injection detection for adversarial robustness.
- Use Redis-backed rate limiting and semantic cache with TTL eviction for multi-replica deployments.
