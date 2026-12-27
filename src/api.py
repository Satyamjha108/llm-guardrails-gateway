"""OpenAI-compatible /v1/chat/completions gateway with guardrails, caching & Prometheus /metrics."""

from __future__ import annotations

import time
from typing import Any

from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel, Field

from src.guardrails import check_prompt_injection, redact_pii
from src.metrics import GatewayMetrics
from src.production_middleware import install_production_middleware
from src.router import LLMRouter
from src.semantic_cache import SemanticCache

app = FastAPI(
    title="LLM Guardrails Gateway",
    version="0.1.0",
    description="OpenAI-compatible LLM gateway with PII redaction, injection blocking, and semantic cache.",
)
install_production_middleware(app, metrics_path="/api/metrics")

cache = SemanticCache(similarity_threshold=0.92)
metrics = GatewayMetrics()
router = LLMRouter(allow_network=False)


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatCompletionRequest(BaseModel):
    model: str = "qwen2.5-coder:1.5b-base"
    messages: list[ChatMessage] = Field(..., min_length=1)
    temperature: float = 0.2


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/metrics")
def prometheus_metrics() -> Response:
    return Response(content=metrics.to_prometheus(), media_type="text/plain; version=0.0.4")


@app.post("/v1/chat/completions")
def chat_completions(payload: ChatCompletionRequest) -> dict[str, Any]:
    t0 = time.perf_counter()
    metrics.total_requests += 1
    user_prompt = "\n".join(m.content for m in payload.messages if m.role == "user") or payload.messages[-1].content

    inj = check_prompt_injection(user_prompt)
    if inj.blocked:
        metrics.blocked_injections += 1
        metrics.record_latency((time.perf_counter() - t0) * 1000.0)
        raise HTTPException(status_code=400, detail=inj.reason or "Prompt injection detected.")

    redacted = redact_pii(user_prompt)
    if redacted.redacted_types:
        metrics.pii_redactions += 1

    lookup = cache.lookup(redacted.sanitized_text)
    if lookup.hit and lookup.response_text is not None:
        metrics.cache_hits += 1
        metrics.tokens_saved += lookup.tokens_saved
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 3)
        metrics.record_latency(latency_ms)
        return {
            "id": "chatcmpl-cached",
            "object": "chat.completion",
            "model": payload.model,
            "choices": [{"index": 0, "message": {"role": "assistant", "content": lookup.response_text}, "finish_reason": "stop"}],
            "gateway": {
                "cache_hit": True,
                "similarity": lookup.similarity,
                "pii_redacted": redacted.redacted_types,
                "latency_ms": latency_ms,
                "backend": "semantic-cache",
            },
        }

    answer_text, backend = router.complete(redacted.sanitized_text, model=payload.model)
    est_tokens = max(12, len(redacted.sanitized_text.split()) + len(answer_text.split()))
    cache.store(redacted.sanitized_text, answer_text, total_tokens=est_tokens)

    latency_ms = round((time.perf_counter() - t0) * 1000.0, 3)
    metrics.record_latency(latency_ms)
    return {
        "id": "chatcmpl-live",
        "object": "chat.completion",
        "model": payload.model,
        "choices": [{"index": 0, "message": {"role": "assistant", "content": answer_text}, "finish_reason": "stop"}],
        "gateway": {
            "cache_hit": False,
            "similarity": lookup.similarity,
            "pii_redacted": redacted.redacted_types,
            "latency_ms": latency_ms,
            "backend": backend,
        },
    }
