"""LLM Router with local Ollama + automatic fallback."""

from __future__ import annotations

import os

import httpx


class LLMRouter:
    """Routes sanitized prompts to local Ollama with automatic offline fallback."""

    def __init__(
        self,
        ollama_base_url: str | None = None,
        default_model: str | None = None,
        allow_network: bool = True,
    ) -> None:
        self.ollama_base_url = (ollama_base_url or os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")).rstrip("/")
        self.default_model = default_model or os.getenv("OLLAMA_MODEL", "qwen2.5-coder:1.5b-base")
        self.allow_network = allow_network

    def complete(self, sanitized_prompt: str, model: str | None = None) -> tuple[str, str]:
        target_model = model or self.default_model
        if self.allow_network:
            try:
                resp = httpx.post(
                    f"{self.ollama_base_url}/api/generate",
                    json={"model": target_model, "prompt": sanitized_prompt, "stream": False},
                    timeout=5.0,
                )
                resp.raise_for_status()
                text = str(resp.json().get("response", "")).strip()
                if text:
                    return text, f"ollama:{target_model}"
            except httpx.HTTPError:
                pass

        return (
            f"[fallback-model] Processed sanitized prompt: {sanitized_prompt[:140]}",
            "fallback:deterministic",
        )
