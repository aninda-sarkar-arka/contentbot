"""Check whether the configured LLM provider is ready to use.

Usage:
    python -m app.llm.doctor
"""
from __future__ import annotations

import httpx

import app.config as config

_OLLAMA_BASE = "http://localhost:11434"


def check() -> dict:
    """Return {ok, provider, model, details}."""
    provider = config.LLM_PROVIDER
    model = config.LLM_MODEL

    if provider == "fake":
        return {
            "ok": True,
            "provider": "fake",
            "model": "-",
            "details": (
                "Fake provider is active - no model calls will be made. "
                "Set CB_LLM_PROVIDER=ollama to enable real enrichment."
            ),
        }

    if provider == "ollama":
        try:
            r = httpx.get(f"{_OLLAMA_BASE}/api/tags", timeout=5.0)
            r.raise_for_status()
            installed = [m["name"] for m in r.json().get("models", [])]
        except httpx.ConnectError:
            return {
                "ok": False,
                "provider": "ollama",
                "model": model,
                "details": (
                    f"Ollama is not running. "
                    f"Download it from https://ollama.com, start it, then run:\n"
                    f"  ollama pull {model}"
                ),
            }
        except Exception as e:
            return {"ok": False, "provider": "ollama", "model": model, "details": str(e)}

        base = model.split(":")[0]
        if any(m.startswith(base) for m in installed):
            return {
                "ok": True,
                "provider": "ollama",
                "model": model,
                "details": f"Ollama running. Model {model!r} is installed and ready.",
            }
        return {
            "ok": False,
            "provider": "ollama",
            "model": model,
            "details": (
                f"Ollama is running but model {model!r} is not installed.\n"
                f"Run:  ollama pull {model}\n"
                f"Installed models: {', '.join(installed) or 'none'}"
            ),
        }

    return {
        "ok": False,
        "provider": provider,
        "model": model,
        "details": f"Unknown provider {provider!r}. Set CB_LLM_PROVIDER to 'ollama' or 'fake'.",
    }


if __name__ == "__main__":
    result = check()
    tag = "OK  " if result["ok"] else "FAIL"
    print(f"[{tag}] provider={result['provider']}  model={result['model']}")
    print(f"      {result['details']}")
