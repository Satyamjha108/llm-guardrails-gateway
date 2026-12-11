# LLM Guardrails Gateway Architecture

1. **Prompt Injection Defense (`src/guardrails.py`):** Blocks jailbreaks and system-prompt extraction with HTTP `400`.
2. **PII Redaction (`src/guardrails.py`):** Sanitizes Email, PAN, Aadhaar, SSN, and Phone numbers before LLM routing.
3. **Semantic Cache (`src/semantic_cache.py`):** Returns cached completions when cosine similarity `>= 0.92`.
4. **Router & Prometheus (`src/router.py`, `src/metrics.py`):** Routes cache misses to local Ollama with fallback and exports `/metrics`.
