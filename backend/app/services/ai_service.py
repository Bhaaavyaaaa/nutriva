"""
AI service (spec §4, §9, §34) - the ONLY place Gemini is called.

Hard rule: AI never decides safety or numbers. It only turns already-structured,
already-validated data into friendlier language. Every function has a
deterministic fallback and returns that when:
  - no GEMINI_API_KEY is configured, or
  - the API call fails / times out / returns unusable output.

So the app is fully functional with AI switched off. `ai_enabled` reflects
whether a key is present; individual calls still fall back on any error.
"""

from __future__ import annotations

import json

import httpx

from app.core.config import get_settings

settings = get_settings()

_ENDPOINT = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    "{model}:generateContent"
)
_TIMEOUT = 12.0


def ai_enabled() -> bool:
    return settings.ai_enabled


def _generate(prompt: str) -> str | None:
    """Low-level single-shot call. Returns text, or None on any problem."""
    if not settings.ai_enabled:
        return None
    url = _ENDPOINT.format(model=settings.gemini_model)
    try:
        resp = httpx.post(
            url,
            params={"key": settings.gemini_api_key},
            json={"contents": [{"parts": [{"text": prompt}]}]},
            timeout=_TIMEOUT,
        )
        if resp.status_code != 200:
            return None
        data = resp.json()
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        return text.strip() or None
    except Exception:
        return None


def explain(prompt: str, fallback: str) -> tuple[str, bool]:
    """Return (text, ai_generated). Falls back to `fallback` on any failure."""
    out = _generate(prompt)
    if out:
        return out, True
    return fallback, False


# --- Specific helpers ------------------------------------------------------- #
def summarize_report(findings: list[dict], fallback: str) -> tuple[str, bool]:
    if not findings:
        return fallback, False
    lines = "\n".join(
        f"- {f['label']}: {f['value']} {f['unit']} (status: {f['status']})"
        for f in findings
    )
    prompt = (
        "You are a cautious nutrition assistant for an academic prototype. "
        "Given these already-extracted lab findings, write 2-3 short sentences "
        "in plain language about what they may mean for someone's DIET only. "
        "Do NOT diagnose, do NOT mention medication, and add no disclaimers.\n\n"
        f"{lines}"
    )
    return explain(prompt, fallback)


def explain_recommendations(context: str, fallback: str) -> tuple[str, bool]:
    prompt = (
        "You are NUTRIVA, a calm nutrition assistant. In 1-2 short sentences, "
        "explain to the user why today's food suggestions fit them. Be concrete "
        "and warm, not salesy. Context:\n" + context
    )
    return explain(prompt, fallback)
