from __future__ import annotations

import json
import re
from abc import ABC, abstractmethod

import app.config as config


class LLMError(Exception):
    pass


class LLMProvider(ABC):
    MAX_RETRIES = 2

    @abstractmethod
    def _call(self, system: str, prompt: str) -> dict:
        """Single model call. Returns parsed dict. Raises ValueError on bad output."""

    def generate(self, system: str, prompt: str) -> dict:
        last_err: Exception | None = None
        for _ in range(self.MAX_RETRIES):
            try:
                return self._call(system, prompt)
            except (ValueError, KeyError, json.JSONDecodeError, TypeError) as e:
                last_err = e
        raise LLMError(
            f"Model returned unusable output after {self.MAX_RETRIES} attempts: {last_err}"
        )


def extract_json(text: str) -> dict:
    """Parse JSON from model output, tolerating leading/trailing prose."""
    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    m = re.search(r"\{.*\}", text, re.DOTALL)
    if m:
        try:
            return json.loads(m.group())
        except json.JSONDecodeError:
            pass
    raise ValueError(f"No valid JSON found in output: {text[:200]!r}")


def get_provider() -> LLMProvider:
    provider = config.LLM_PROVIDER
    if provider == "fake":
        from app.llm.fake import FakeProvider
        return FakeProvider()
    if provider == "ollama":
        from app.llm.ollama_provider import OllamaProvider
        return OllamaProvider()
    raise LLMError(f"Unknown LLM_PROVIDER: {provider!r}")
