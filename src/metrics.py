"""Prometheus-compatible observability metrics."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class GatewayMetrics:
    total_requests: int = 0
    cache_hits: int = 0
    blocked_injections: int = 0
    pii_redactions: int = 0
    tokens_saved: int = 0
    latencies_ms: list[float] = field(default_factory=list)

    def record_latency(self, ms: float) -> None:
        self.latencies_ms.append(ms)
        if len(self.latencies_ms) > 5000:
            self.latencies_ms = self.latencies_ms[-5000:]

    def percentile(self, p: float) -> float:
        if not self.latencies_ms:
            return 0.0
        ordered = sorted(self.latencies_ms)
        idx = min(len(ordered) - 1, max(0, int((p / 100.0) * len(ordered))))
        return round(ordered[idx], 3)

    @property
    def cache_hit_rate(self) -> float:
        return round(self.cache_hits / self.total_requests, 4) if self.total_requests else 0.0

    def to_prometheus(self) -> str:
        return (
            "# HELP gateway_requests_total Total chat completion requests\n"
            "# TYPE gateway_requests_total counter\n"
            f"gateway_requests_total {self.total_requests}\n"
            "# HELP gateway_cache_hits_total Semantic cache hits\n"
            "# TYPE gateway_cache_hits_total counter\n"
            f"gateway_cache_hits_total {self.cache_hits}\n"
            "# HELP gateway_cache_hit_rate Semantic cache hit ratio\n"
            "# TYPE gateway_cache_hit_rate gauge\n"
            f"gateway_cache_hit_rate {self.cache_hit_rate}\n"
            "# HELP gateway_blocked_injections_total Blocked prompt injection attempts\n"
            "# TYPE gateway_blocked_injections_total counter\n"
            f"gateway_blocked_injections_total {self.blocked_injections}\n"
            "# HELP gateway_pii_redactions_total Prompts with PII redacted\n"
            "# TYPE gateway_pii_redactions_total counter\n"
            f"gateway_pii_redactions_total {self.pii_redactions}\n"
            "# HELP gateway_tokens_saved_total Tokens saved via semantic cache\n"
            "# TYPE gateway_tokens_saved_total counter\n"
            f"gateway_tokens_saved_total {self.tokens_saved}\n"
            "# HELP gateway_latency_p50_ms P50 gateway latency in ms\n"
            "# TYPE gateway_latency_p50_ms gauge\n"
            f"gateway_latency_p50_ms {self.percentile(50)}\n"
            "# HELP gateway_latency_p95_ms P95 gateway latency in ms\n"
            "# TYPE gateway_latency_p95_ms gauge\n"
            f"gateway_latency_p95_ms {self.percentile(95)}\n"
        )
