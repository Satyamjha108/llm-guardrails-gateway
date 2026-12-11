# LLM Guardrails Gateway

An **OpenAI-compatible AI API Gateway** (`/v1/chat/completions`) engineered for production LLM reliability: **Prompt Injection Defense** (HTTP 400), **PII Redaction** (Email, Phone, Aadhaar, PAN, SSN), **Semantic Vector Caching** (`similarity >= 0.92`), **Ollama Routing + Automatic Fallback**, and **Prometheus `/metrics`**.

---

## Request Lifecycle

```mermaid
flowchart LR
    C[Client POST /v1/chat/completions] --> I{Injection Check}
    I -- Malicious --> B[HTTP 400 Blocked]
    I -- Clean --> P[PII Redactor]
    P --> S{Semantic Cache >= 0.92}
    S -- Hit --> H[Return Cached Response]
    S -- Miss --> R[Ollama / Fallback Router]
    R --> W[Store in Cache + Metrics]
    W --> O[OpenAI-Compatible JSON]
```

---

## Quickstart

```bash
make setup
make test
make benchmark
make run
```

---

## Benchmark Results (`benchmarks/bench_gateway.py` · 50 Prompts)

Evaluated locally across **15** semantic paraphrases, **10** PII-containing prompts, **10** prompt injections, and **15** unique prompts (`benchmarks/results.json`):

| Metric | Measured Result |
| :--- | :---: |
| **Total Prompts Evaluated** | 50 |
| **Cache Hit Latency (15/15 Paraphrases)** | 0.938 ms |
| **Uncached Gateway Latency** | 1.760 ms |
| **PII Redaction Recall** | 100.0% |
| **Prompt Injection Block Rate** | 100.0% |
| **Gateway Overhead (P50 / P95)** | 0.048 ms / 0.061 ms |

---

## Project Structure

```text
├── .github/workflows/ci.yml
├── benchmarks/
│   ├── bench_gateway.py
│   └── results.json
├── docs/
│   └── architecture.md
├── src/
│   ├── api.py                 # /v1/chat/completions, /metrics, /health
│   ├── guardrails.py          # PII redactor, injection filter, JSON validator
│   ├── metrics.py             # Prometheus exposition & latency percentiles
│   ├── router.py              # Ollama router + deterministic fallback
│   └── semantic_cache.py      # LRU cosine-similarity cache (>= 0.92)
├── tests/
│   └── test_gateway.py
├── Dockerfile
├── Makefile
├── docker-compose.yml
├── LICENSE
├── pyproject.toml
└── requirements.txt
```

---

Crafted by **Satyam Kumar** ([@Satyamjha108](https://github.com/Satyamjha108)) · Released under the MIT License.
