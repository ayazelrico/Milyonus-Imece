"""Optional OpenAI-compatible voice for Kervan.

Set both environment variables to enrich a local answer. Any failure, missing
key, or timeout leaves the local council untouched.

``MILYONUS_KERVAN_LLM_URL``  — chat completions URL
``MILYONUS_KERVAN_LLM_KEY``  — bearer token (never logged)
``MILYONUS_KERVAN_LLM_MODEL`` — model id (default ``openrouter/auto``)
"""

from __future__ import annotations

import os
from typing import Any

_UNSET = (
    "MILYONUS_KERVAN_LLM_URL and MILYONUS_KERVAN_LLM_KEY are unset; the local council answered."
)


def optional_voice(prompt: str, *, timeout_s: float = 8.0) -> dict[str, Any]:
    """Return ``{used, text, reason}``. Never raises; never includes the key."""
    url = os.environ.get("MILYONUS_KERVAN_LLM_URL", "").strip()
    key = os.environ.get("MILYONUS_KERVAN_LLM_KEY", "").strip()
    model = (
        os.environ.get("MILYONUS_KERVAN_LLM_MODEL", "openrouter/auto").strip() or "openrouter/auto"
    )
    if not url or not key:
        return {"used": False, "text": "", "reason": _UNSET}
    payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are a brief extra voice in a Turkish village council called Kervan. "
                    "Answer in at most 60 words. Do not claim to have tools or live data."
                ),
            },
            {"role": "user", "content": prompt[:4000]},
        ],
        "max_tokens": 160,
        "temperature": 0.4,
    }
    try:
        import httpx

        response = httpx.post(
            url,
            json=payload,
            headers={"Authorization": f"Bearer {key}"},
            timeout=timeout_s,
        )
        response.raise_for_status()
        data = response.json()
        text = str(data["choices"][0]["message"]["content"]).strip()
    except Exception:
        return {
            "used": False,
            "text": "",
            "reason": "The optional voice did not answer; the local council stands.",
        }
    if not text:
        return {"used": False, "text": "", "reason": "The optional voice returned an empty line."}
    return {"used": True, "text": text[:1200], "reason": ""}
