#!/usr/bin/env python3
"""Call free AI APIs with automatic failover.

Tries each provider in order, skips the ones you have no key for, and moves on
when a provider answers 429 (rate limited), 5xx, or times out. A provider that
fails is put on a short cooldown so the next call skips it.

    pip install openai
    export GROQ_API_KEY=... GEMINI_API_KEY=... OPENROUTER_API_KEY=...
    python examples/python/failover.py "Write a haiku about rate limits"

Edit PROVIDERS to change the order or add any provider from providers/README.md.
"""
import os
import sys
import time

from openai import OpenAI, APIStatusError, APIConnectionError, APITimeoutError

# (name, base_url, env var with the key, model id). Keyless providers use env var None.
PROVIDERS = [
    ("Groq", "https://api.groq.com/openai/v1", "GROQ_API_KEY", "openai/gpt-oss-120b"),
    ("Google AI Studio", "https://generativelanguage.googleapis.com/v1beta/openai", "GEMINI_API_KEY", "gemini-3.8-flash"),
    ("OpenRouter", "https://openrouter.ai/api/v1", "OPENROUTER_API_KEY", "google/gemma-4-31b-it:free"),
    ("NVIDIA NIM", "https://integrate.api.nvidia.com/v1", "NVIDIA_API_KEY", "z-ai/glm-5.3-flash"),
    ("Z.AI", "https://api.z.ai/api/paas/v4", "ZAI_API_KEY", "glm-4.7-flash"),
    ("BlockRun (no key)", "https://blockrun.ai/api/v1", None, "nvidia/nemotron-3.5-lightning"),
]

COOLDOWN_SECONDS = 60
_cooling: dict[str, float] = {}


def chat(messages, timeout=60):
    """Return (provider_name, reply_text) from the first provider that answers."""
    errors = []
    for name, base_url, key_env, model in PROVIDERS:
        if key_env and not os.environ.get(key_env):
            continue
        if _cooling.get(name, 0) > time.time():
            continue
        client = OpenAI(base_url=base_url, api_key=os.environ.get(key_env, "none") if key_env else "none",
                        timeout=timeout, max_retries=0)
        try:
            r = client.chat.completions.create(model=model, messages=messages)
            return name, r.choices[0].message.content
        except APIStatusError as e:
            errors.append(f"{name}: HTTP {e.status_code}")
            if e.status_code == 429 or e.status_code >= 500:
                retry_after = e.response.headers.get("retry-after")
                _cooling[name] = time.time() + (float(retry_after) if retry_after and retry_after.isdigit() else COOLDOWN_SECONDS)
                continue
            if e.status_code in (401, 403, 404):  # bad key or model gone: skip this provider
                continue
            raise
        except (APIConnectionError, APITimeoutError) as e:
            errors.append(f"{name}: {type(e).__name__}")
            _cooling[name] = time.time() + COOLDOWN_SECONDS
    raise RuntimeError("Every provider failed or was skipped: " + "; ".join(errors or ["no API keys set"]))


if __name__ == "__main__":
    prompt = " ".join(sys.argv[1:]) or "Say hello in five words."
    provider, text = chat([{"role": "user", "content": prompt}])
    print(f"[{provider}]\n{text}")



Darxvyde8bohoy


mi07707


1

"Kris" "zero evidence" ({[finish bubbles and quahtaphi upgrades ]}) "purple" "
