# Production Readiness

## Stack Summary

- **API**: FastAPI + Uvicorn + Pydantic (`src/api.py`)
- **Guardrails & Cache**: `src/guardrails.py` (injection blocking, PII redaction), `src/semantic_cache.py`, `src/router.py`, `src/metrics.py` (Prometheus `/metrics`)
- **Container**: `Dockerfile` + `docker-compose.yml`
- **Tests & CI**: `pytest` + `ruff` via `.github/workflows/ci.yml`

## Implemented

- Zero-dependency production middleware (`src/production_middleware.py`) wired via `install_production_middleware(app, metrics_path="/api/metrics")`:
  - Security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`)
  - `X-Request-ID` propagation and generation
  - Structured JSON request logging (`timestamp`, `level`, `method`, `path`, `status`, `duration_ms`, `request_id`)
  - Rolling latency percentiles (`p50_ms`, `p95_ms`, `p99_ms`, `request_count`, `error_count`) exposed at `GET /api/metrics` (preserving existing Prometheus metrics at `GET /metrics`)
  - Per-IP sliding-window rate limiting (`RATE_LIMIT_MAX`, default `120`/min) returning HTTP `429` + `Retry-After`
  - Response compression via `GZipMiddleware(minimum_size=1024)`
  - Safe global exception handler returning `{error, request_id}`
- Production-readiness test suite in `tests/test_production_readiness.py`.

## Planned for Scale

- Distributed semantic cache and sliding-window rate limiting backed by Redis.
- Per-tenant auth, quota enforcement, and upstream provider circuit breakers/fallbacks.
- OpenTelemetry distributed tracing across gateway and upstream LLM calls.
