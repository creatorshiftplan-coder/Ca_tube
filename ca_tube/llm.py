"""Free-tier LLM chain: Groq -> Gemini -> OpenRouter, first configured
provider that answers wins. All via plain HTTPS, no SDKs.
"""

import json
import re

import requests

from . import config

TIMEOUT = 120


def _openai_compatible(base_url: str, key: str, model: str, system: str, prompt: str) -> str:
    resp = requests.post(
        f"{base_url}/chat/completions",
        headers={"Authorization": f"Bearer {key}"},
        json={
            "model": model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.7,
        },
        timeout=TIMEOUT,
    )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"]


def _groq(system: str, prompt: str) -> str:
    return _openai_compatible(
        "https://api.groq.com/openai/v1",
        config.require("GROQ_API_KEY"),
        config.get("GROQ_MODEL", "llama-3.3-70b-versatile"),
        system,
        prompt,
    )


def _gemini(system: str, prompt: str) -> str:
    model = config.get("GEMINI_MODEL", "gemini-2.0-flash")
    resp = requests.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        params={"key": config.require("GEMINI_API_KEY")},
        json={
            "system_instruction": {"parts": [{"text": system}]},
            "contents": [{"parts": [{"text": prompt}]}],
        },
        timeout=TIMEOUT,
    )
    resp.raise_for_status()
    return resp.json()["candidates"][0]["content"]["parts"][0]["text"]


def _openrouter(system: str, prompt: str) -> str:
    return _openai_compatible(
        "https://openrouter.ai/api/v1",
        config.require("OPENROUTER_API_KEY"),
        config.get("OPENROUTER_MODEL", "meta-llama/llama-3.3-70b-instruct:free"),
        system,
        prompt,
    )


PROVIDERS = [
    ("groq", "GROQ_API_KEY", _groq),
    ("gemini", "GEMINI_API_KEY", _gemini),
    ("openrouter", "OPENROUTER_API_KEY", _openrouter),
]


def complete(system: str, prompt: str) -> str:
    errors = []
    for name, key_var, fn in PROVIDERS:
        if not config.get(key_var):
            continue
        try:
            print(f"[llm] trying {name}")
            return fn(system, prompt)
        except Exception as exc:  # rate limit / outage: fall through the chain
            errors.append(f"{name}: {exc}")
    raise SystemExit(
        "All LLM providers failed or none configured. Set at least one of "
        "GROQ_API_KEY / GEMINI_API_KEY / OPENROUTER_API_KEY in .env.\n"
        + "\n".join(errors)
    )


def complete_json(system: str, prompt: str, retries: int = 2) -> dict:
    """complete() but the reply must parse as a JSON object."""
    last_error = None
    for _ in range(retries + 1):
        raw = complete(system, prompt)
        # strip markdown fences if the model added them
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(0))
            except json.JSONDecodeError as exc:
                last_error = exc
        prompt += "\n\nYour previous reply was not valid JSON. Reply with ONLY a JSON object."
    raise SystemExit(f"LLM never produced valid JSON: {last_error}")
