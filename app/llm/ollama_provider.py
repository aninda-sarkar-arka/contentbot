from __future__ import annotations

import httpx

import app.config as config
from app.llm.provider import LLMError, LLMProvider, extract_json

_BASE_URL = "http://localhost:11434"


class OllamaProvider(LLMProvider):
    def _call(self, system: str, prompt: str) -> dict:
        try:
            r = httpx.post(
                f"{_BASE_URL}/api/generate",
                json={
                    "model": config.LLM_MODEL,
                    "system": system,
                    "prompt": prompt,
                    "stream": False,
                    "format": "json",
                },
                timeout=120.0,
            )
            r.raise_for_status()
        except httpx.RequestError as e:
            raise LLMError(f"Ollama request failed: {e}") from e
        except httpx.HTTPStatusError as e:
            raise LLMError(f"Ollama HTTP {e.response.status_code}") from e
        raw = r.json().get("response", "")
        return extract_json(raw)
