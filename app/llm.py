"""Optional AI understanding for BolKamai.

Without any key the app uses the offline rule parser in parser.py (no network, no secrets).
With a key, a rider can say ANYTHING, in English, Hindi, Telugu or a mix (Hinglish, Tenglish),
and the model works out what was meant:

  * GEMINI_API_KEY (Google AI Studio)  -> audio in, structured JSON out (best path), also text.
  * ANTHROPIC_API_KEY                  -> text only.

The key lives in the server environment only. It is never sent to the browser and never logged.
Every failure raises LLMError with a short, safe message so the caller can fall back or tell the rider.
"""
from __future__ import annotations

import base64
import json
import os
import re
import threading
from typing import Any

import httpx

from .parser import clean_items

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
# Model ids change often. GEMINI_MODEL wins; otherwise try these in order and remember the first that works.
DEFAULT_GEMINI_MODELS = ["gemini-3.5-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite", "gemini-2.5-flash"]
MAX_AUDIO_BYTES = 1_500_000  # about 45 s of 16 kHz mono 16-bit WAV

SYSTEM = """You are the ear of BolKamai, an earnings tracker for Indian delivery riders (Swiggy, Zomato, Blinkit, Zepto, Rapido, Uber, Ola, Porter, Amazon, Flipkart).
The rider speaks naturally in English, Hindi, Telugu, or a mix of them (Hinglish, Tenglish), in any script. There is NO fixed phrasing: understand the meaning, however it is said.
Reply with ONE JSON object and nothing else:
{"transcript": string, "language": "en"|"hi"|"te"|"mixed", "items": [ ... ]}
transcript: exactly what was said, written in the script the rider would naturally use (Devanagari for Hindi, Telugu script for Telugu, Roman for English/Hinglish). Empty string if there is no speech.
language: the main language ("hi" for Hinglish, "te" for Telugu-heavy speech, "mixed" if truly evenly mixed).
Each item: {"type": "earning"|"incentive"|"tip"|"expense"|"fine"|"wait"|"start_shift"|"end_shift"|"set_target"|"payout_check"|"query",
 "amount": number|null, "category": "fuel"|"food"|"repair"|"parking"|"phone"|"other"|null, "platform": string|null,
 "minutes": number|null, "at": "HH:MM"|null, "note": string|null, "alt_amounts": [number]|null}
Rules:
- Amounts are rupees as plain numbers. Understand spoken numbers in every language: "paanch sau"=500, "dedh sau"=150, "dhai sau"=250, "sava sau"=125, "saade teen sau"=350, "do hazaar"=2000, "ek lakh"=100000, "ఐదు వందలు"=500, "నూట యాభై"=150, "రెండు వేలు"=2000, "बारह सौ"=1200.
- earning = money for deliveries/trips/orders. incentive = bonus, surge, peak-hour, target reward. tip = tip/baksheesh from a customer. fine = challan/penalty/deduction.
- expense = money the rider spent: fuel (petrol, diesel, CNG, EV charge), food (chai, meals), repair (puncture, service, spare parts), parking (parking, toll), phone (recharge, data), other.
- wait = time waiting at a restaurant/customer. Put the duration in "minutes" (convert hours to minutes).
- start_shift / end_shift: if a clock time is said, give 24-hour "at" (e.g. 9 AM -> "09:00"). Otherwise null.
- set_target: the rider sets a daily earning goal. payout_check: the rider says what the platform paid into the bank, with the platform if said.
- A question or request for information (for example "aaj kitna kamaya", "how much did I spend on petrol this week", "ఈరోజు ఎంత వచ్చింది") is ONE item with type "query" and "note" = the question rewritten in simple English that includes the period (today / yesterday / week) and the topic words (earn, spent, petrol, wait, per hour, platform, target).
- One spoken sentence may hold several items. Keep every number the rider said and never invent a number or an item.
- If a number is hard to hear (for example 40 versus 140), put your best guess in "amount" and the other possibilities in "alt_amounts". Otherwise "alt_amounts" is null.
- If the audio is silent, noise only, or you cannot understand it, return {"transcript":"","language":"mixed","items":[]}."""


class LLMError(Exception):
    """kind: key | quota | model | network | timeout | output | too_big. message is safe to show to the rider."""

    def __init__(self, kind: str, message: str):
        super().__init__(message)
        self.kind = kind
        self.message = message


# ----------------------------------------------------------------------------
# configuration (read from the environment on every call so tests and restarts behave)
# ----------------------------------------------------------------------------
def _clean_key(v: str | None) -> str:
    return (v or "").strip().strip("'\"").strip()


def gemini_key() -> str:
    return _clean_key(os.environ.get("GEMINI_API_KEY")) or _clean_key(os.environ.get("GOOGLE_API_KEY"))


def anthropic_key() -> str:
    return _clean_key(os.environ.get("ANTHROPIC_API_KEY"))


def provider() -> str | None:
    if gemini_key():
        return "gemini"
    if anthropic_key():
        return "claude"
    return None


def enabled() -> bool:
    return provider() is not None


def audio_enabled() -> bool:
    return provider() == "gemini"


def _model_chain() -> list[str]:
    forced = _clean_key(os.environ.get("GEMINI_MODEL"))
    chain = [forced] if forced else list(DEFAULT_GEMINI_MODELS)
    with _lock:
        good = _state.get("model")
    if good and good in chain:
        chain.remove(good)
        chain.insert(0, good)
    return chain


_lock = threading.Lock()
_state: dict[str, Any] = {"model": None}


def status() -> dict[str, Any]:
    p = provider()
    return {"provider": p, "audio": audio_enabled(), "model": (_state.get("model") or (_model_chain()[0] if p == "gemini" else None))}


# ----------------------------------------------------------------------------
# output handling
# ----------------------------------------------------------------------------
def _parse_json(raw: str) -> dict[str, Any]:
    raw = (raw or "").strip()
    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.I).strip()
    try:
        data = json.loads(raw)
    except ValueError:
        a, b = raw.find("{"), raw.rfind("}")
        if a < 0 or b <= a:
            raise LLMError("output", "The AI reply could not be read.")
        try:
            data = json.loads(raw[a:b + 1])
        except ValueError:
            raise LLMError("output", "The AI reply could not be read.")
    if not isinstance(data, dict):
        raise LLMError("output", "The AI reply could not be read.")
    return data


def _finalise(data: dict[str, Any]) -> dict[str, Any]:
    """Validate the model output into {transcript, language, items}. Items go through clean_items one by one
    so alt_amounts (possible mis-hearings) stay attached to the right item."""
    items: list[dict[str, Any]] = []
    for raw in data.get("items") or []:
        if not isinstance(raw, dict):
            continue
        one = clean_items([raw])
        if not one:
            continue
        it = one[0]
        alts: list[float] = []
        for a in raw.get("alt_amounts") or []:
            try:
                v = float(a)
            except (TypeError, ValueError):
                continue
            if v > 0 and v != it["amount"] and v not in alts:
                alts.append(v)
        it["_alts"] = alts[:2]
        items.append(it)
    lang = data.get("language")
    return {"transcript": str(data.get("transcript") or "").strip()[:600],
            "language": lang if lang in ("en", "hi", "te", "mixed") else "mixed", "items": items}


# ----------------------------------------------------------------------------
# Gemini
# ----------------------------------------------------------------------------
def _why(e: Exception) -> str:
    """Short, secret-free reason for a network failure (the key is only ever in a header, never in this text)."""
    return f"[{type(e).__name__}: {str(e)[:90]}]".replace("\n", " ")


def _gemini_call(parts: list[dict[str, Any]], timeout: float) -> dict[str, Any]:
    key = gemini_key()
    if not key:
        raise LLMError("key", "No Gemini API key is set.")
    body = {
        "system_instruction": {"parts": [{"text": SYSTEM}]},
        "contents": [{"role": "user", "parts": parts}],
        "generationConfig": {"responseMimeType": "application/json", "maxOutputTokens": 4096},
    }
    last: LLMError | None = None
    for model in _model_chain():
        try:
            r = httpx.post(GEMINI_URL.format(model=model), json=body,
                           timeout=httpx.Timeout(timeout, connect=10.0),
                           headers={"x-goog-api-key": key, "content-type": "application/json"})
        except httpx.ConnectTimeout as e:
            raise LLMError("network", "Could not connect to Google's AI service (connection timed out). "
                                      "Check the internet, VPN or firewall. " + _why(e))
        except httpx.TimeoutException:
            # Google was reached but this model was too slow: try the next model instead of giving up.
            last = LLMError("timeout", f"The AI ({model}) took too long to answer. Try again or say a shorter sentence.")
            continue
        except httpx.HTTPError as e:
            raise LLMError("network", "Could not reach Google's AI service. Check the internet, VPN or firewall. " + _why(e))
        if r.status_code == 200:
            try:
                cand = r.json()["candidates"][0]
                text = "".join(p.get("text", "") for p in cand["content"]["parts"] if not p.get("thought"))
            except (KeyError, IndexError, ValueError, TypeError):
                last = LLMError("output", "The AI gave an empty reply. Please try again.")
                continue
            data = _finalise(_parse_json(text))
            with _lock:
                _state["model"] = model
            return data
        msg = ""
        try:
            msg = str(r.json().get("error", {}).get("message", ""))[:300]
        except ValueError:
            pass
        low = msg.lower()
        if r.status_code in (400, 401, 403) and ("api key" in low or "api_key" in low or "permission_denied" in low and "key" in low):
            raise LLMError("key", "The Gemini API key was rejected. Check GEMINI_API_KEY in your .env file.")
        if r.status_code == 429:
            last = LLMError("quota", "The free Gemini limit was reached for now. Wait a minute or try again.")
            continue  # another model has its own quota
        if r.status_code in (400, 403, 404):
            last = LLMError("model", f"Model {model} is not available for this key.")
            continue
        last = LLMError("network", f"Google's AI service returned an error ({r.status_code}).")
    raise last or LLMError("model", "No Gemini model could be used.")


def gemini_audio(wav: bytes, lang_hint: str = "en-IN") -> dict[str, Any]:
    if len(wav) > MAX_AUDIO_BYTES:
        raise LLMError("too_big", "That recording is too long. Please keep it short.")
    parts = [
        {"inline_data": {"mime_type": "audio/wav", "data": base64.b64encode(wav).decode("ascii")}},
        {"text": f"Listen to the rider and return the JSON. The app language is {lang_hint}, but the rider may speak any mix."},
    ]
    return _gemini_call(parts, timeout=45)


def gemini_text(text: str, lang_hint: str = "en-IN") -> dict[str, Any]:
    parts = [{"text": f"Rider said (typed or transcribed): {text}\nApp language: {lang_hint}. Return the JSON."}]
    return _gemini_call(parts, timeout=25)


# ----------------------------------------------------------------------------
# Claude (text only, kept as an alternative provider)
# ----------------------------------------------------------------------------
def _claude_text(text: str) -> dict[str, Any]:
    try:
        r = httpx.post(
            "https://api.anthropic.com/v1/messages",
            headers={"x-api-key": anthropic_key(), "anthropic-version": "2023-06-01", "content-type": "application/json"},
            json={"model": os.environ.get("BOLKAMAI_MODEL", "claude-haiku-5-5"), "max_tokens": 700,
                  "system": SYSTEM, "messages": [{"role": "user", "content": text}]},
            timeout=15,
        )
    except httpx.HTTPError:
        raise LLMError("network", "Could not reach the AI service.")
    if r.status_code in (401, 403):
        raise LLMError("key", "The Anthropic API key was rejected.")
    if r.status_code != 200:
        raise LLMError("network", f"The AI service returned an error ({r.status_code}).")
    try:
        raw = r.json()["content"][0]["text"]
    except (KeyError, IndexError, ValueError, TypeError):
        raise LLMError("output", "The AI gave an empty reply.")
    return _finalise(_parse_json(raw))


# ----------------------------------------------------------------------------
# public entry points
# ----------------------------------------------------------------------------
def understand_text(text: str, lang_hint: str = "en-IN") -> dict[str, Any]:
    p = provider()
    if p == "gemini":
        return gemini_text(text, lang_hint)
    if p == "claude":
        return _claude_text(text)
    raise LLMError("key", "No AI key is set.")


def understand_audio(wav: bytes, lang_hint: str = "en-IN") -> dict[str, Any]:
    if not audio_enabled():
        raise LLMError("key", "Voice understanding needs GEMINI_API_KEY.")
    return gemini_audio(wav, lang_hint)


def ping() -> dict[str, Any]:
    """Tiny live check used by the 'Test AI' button. Never raises."""
    if not provider():
        return {"ok": False, "provider": None, "message": "No key set. The app is using the offline rules."}
    try:
        out = understand_text("Order 180, petrol 40", "en-IN")
        n = len(out["items"])
        return {"ok": n > 0, "provider": provider(), "model": _state.get("model"),
                "message": f"AI is working ({n} items understood from a test sentence)." if n else "AI replied but understood nothing."}
    except LLMError as e:
        return {"ok": False, "provider": provider(), "kind": e.kind, "message": e.message}
