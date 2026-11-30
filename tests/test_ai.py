"""AI path tests. Google is never contacted: httpx.post is replaced with a fake."""
import base64
import json
import os
import tempfile

os.environ["DB_PATH"] = os.path.join(tempfile.mkdtemp(), "ai.db")
os.environ["AUTO_SEED_DEMO"] = "false"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import llm  # noqa: E402
from app.main import app  # noqa: E402

KEY = "AIzaSy-TEST-KEY-NOT-REAL"
WAV = base64.b64encode(b"RIFF" + b"\x00" * 400).decode()


class FakeResp:
    def __init__(self, status=200, payload=None):
        self.status_code = status
        self._p = payload or {}

    def json(self):
        return self._p


def gemini_ok(obj):
    return FakeResp(200, {"candidates": [{"content": {"parts": [{"text": json.dumps(obj)}]}}]})


def gemini_err(status, msg):
    return FakeResp(status, {"error": {"code": status, "message": msg}})


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", KEY)
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    llm._state["model"] = None
    with TestClient(app) as c:
        yield c


def test_audio_hinglish_free_phrasing(client, monkeypatch):
    seen = {}

    def fake_post(url, json=None, headers=None, timeout=None):
        seen.update(url=url, body=json, headers=headers)
        return gemini_ok({"transcript": "aaj maine paanch sau kamaye aur sau ka petrol dala", "language": "hi",
                          "items": [{"type": "earning", "amount": 500},
                                    {"type": "expense", "amount": 100, "category": "fuel"}]})

    monkeypatch.setattr(llm.httpx, "post", fake_post)
    r = client.post("/api/parse_audio", json={"audio_b64": WAV, "lang": "en-IN"}).json()
    assert [(i["type"], i["amount"]) for i in r["items"]] == [("earning", 500.0), ("expense", 100.0)]
    assert r["engine"] == "gemini" and r["lang"] == "hi" and "paanch sau" in r["transcript"]
    # the key travels in a header only, never in the URL, and audio is sent as WAV
    assert KEY not in seen["url"] and seen["headers"]["x-goog-api-key"] == KEY
    part = seen["body"]["contents"][0]["parts"][0]["inline_data"]
    assert part["mime_type"] == "audio/wav" and part["data"] == WAV


def test_telugu_and_query(client, monkeypatch):
    monkeypatch.setattr(llm.httpx, "post", lambda *a, **k: gemini_ok(
        {"transcript": "ఈరోజు ఎంత వచ్చింది", "language": "te",
         "items": [{"type": "query", "note": "how much did I earn today"}]}))
    r = client.post("/api/parse_audio", json={"audio_b64": WAV}).json()
    assert r["answer"] and r["answer"]["lang"] == "te" and r["items"] == []


def test_unsure_amount_asks_rider(client, monkeypatch):
    monkeypatch.setattr(llm.httpx, "post", lambda *a, **k: gemini_ok(
        {"transcript": "petrol forty", "language": "en",
         "items": [{"type": "expense", "amount": 40, "category": "fuel", "alt_amounts": [140]}]}))
    r = client.post("/api/parse_audio", json={"audio_b64": WAV}).json()
    it = r["items"][0]
    assert it["uncertain"] is True and it["options"] == [40.0, 140.0] and r["clarify"]


def test_quota_moves_to_next_model_and_remembers(client, monkeypatch):
    calls = []

    def fake_post(url, **k):
        calls.append(url.split("/models/")[1].split(":")[0])
        if len(calls) == 1:
            return gemini_err(429, "quota exceeded")
        return gemini_ok({"transcript": "order 180", "language": "en", "items": [{"type": "earning", "amount": 180}]})

    monkeypatch.setattr(llm.httpx, "post", fake_post)
    assert client.post("/api/parse_audio", json={"audio_b64": WAV}).status_code == 200
    assert calls[0] != calls[1] and llm._state["model"] == calls[1]


def test_bad_key_is_explained_without_leaking_it(client, monkeypatch):
    monkeypatch.setattr(llm.httpx, "post", lambda *a, **k: gemini_err(400, "API key not valid. Please pass a valid API key."))
    r = client.post("/api/parse_audio", json={"audio_b64": WAV})
    assert r.status_code == 502 and "GEMINI_API_KEY" in r.json()["detail"] and KEY not in r.text


def test_text_falls_back_to_rules_when_ai_fails(client, monkeypatch):
    monkeypatch.setattr(llm.httpx, "post", lambda *a, **k: gemini_err(429, "quota"))
    r = client.post("/api/parse", json={"text": "order 180, petrol 40"}).json()
    assert r["engine"] == "rules" and r["ai_error"] and len(r["items"]) == 2


def test_text_uses_ai_when_available(client, monkeypatch):
    monkeypatch.setattr(llm.httpx, "post", lambda *a, **k: gemini_ok(
        {"transcript": "x", "language": "hi", "items": [{"type": "tip", "amount": 30}]}))
    r = client.post("/api/parse", json={"text": "customer ne kuch diya"}).json()
    assert r["engine"] == "gemini" and r["items"][0]["type"] == "tip"


def test_config_never_exposes_key(client):
    r = client.get("/api/config")
    assert KEY not in r.text and r.json()["ai"]["audio"] is True


def test_no_key_means_audio_unavailable(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    with TestClient(app) as c:
        assert c.get("/api/config").json()["ai"]["audio"] is False
        assert c.post("/api/parse_audio", json={"audio_b64": WAV}).status_code == 502
        assert c.post("/api/ai/test").json()["ok"] is False


def test_rejects_non_wav_and_garbage(client):
    assert client.post("/api/parse_audio", json={"audio_b64": base64.b64encode(b"x" * 300).decode()}).status_code == 400
    assert client.post("/api/parse_audio", json={"audio_b64": "!" * 200}).status_code == 400


def test_quoted_key_in_env_is_cleaned(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", '  "abc123"  ')
    assert llm.gemini_key() == "abc123"


def test_unclear_mic_with_hypotheses_uses_rules_not_ai(client, monkeypatch):
    def boom(*a, **k):
        raise AssertionError("AI must not be called for an unclear recognizer result")
    monkeypatch.setattr(llm.httpx, "post", boom)
    r = client.post("/api/parse", json={"text": "petrol forty", "confidence": 0.55, "alternatives": [
        {"text": "petrol forty", "confidence": 0.55}, {"text": "petrol 40", "confidence": 0.5}, {"text": "petrol 140", "confidence": 0.4}]}).json()
    it = r["items"][0]
    assert r["engine"] == "rules" and it["uncertain"] is True and set(it["options"]) >= {40.0, 140.0}


# ---- network problems must say WHICH problem it is (and never leak the key) -------------------
def test_connect_error_names_the_cause(client, monkeypatch):
    def boom(*a, **k):
        raise llm.httpx.ConnectError("[Errno -3] Temporary failure in name resolution")

    monkeypatch.setattr(llm.httpx, "post", boom)
    r = client.post("/api/parse_audio", json={"audio_b64": WAV})
    d = r.json()["detail"]
    assert r.status_code == 502 and "ConnectError" in d and "name resolution" in d and KEY not in r.text


def test_slow_model_tries_next_model_instead_of_calling_it_network(client, monkeypatch):
    calls = []

    def fake_post(url, **k):
        calls.append(url)
        if len(calls) == 1:
            raise llm.httpx.ReadTimeout("slow")
        return gemini_ok({"transcript": "order 180", "language": "en", "items": [{"type": "earning", "amount": 180}]})

    monkeypatch.setattr(llm.httpx, "post", fake_post)
    assert client.post("/api/parse_audio", json={"audio_b64": WAV}).status_code == 200 and len(calls) == 2


def test_all_models_slow_says_too_slow_not_offline(client, monkeypatch):
    def slow(*a, **k):
        raise llm.httpx.ReadTimeout("slow")

    monkeypatch.setattr(llm.httpx, "post", slow)
    d = client.post("/api/parse_audio", json={"audio_b64": WAV}).json()["detail"]
    assert "too long" in d and "internet" not in d


# ---- the spoken reply follows the language the rider SPOKE, not the selector -------------------
@pytest.mark.parametrize("spoken,heard,expect", [
    ("te", "ఈరోజు నూట ఎనభై ఆర్డర్", "te"),
    ("hi", "aaj do sau ka order mila", "hi"),
    ("en", "order one eighty", "en"),
])
def test_reply_language_follows_spoken_language(client, monkeypatch, spoken, heard, expect):
    monkeypatch.setattr(llm.httpx, "post", lambda *a, **k: gemini_ok(
        {"transcript": heard, "language": spoken, "items": [{"type": "earning", "amount": 180}]}))
    # selector is deliberately the OPPOSITE language
    sel = "en-IN" if spoken != "en" else "te-IN"
    r = client.post("/api/parse_audio", json={"audio_b64": WAV, "lang": sel}).json()
    assert r["lang"] == expect
    if expect == "te":
        assert any("ఀ" <= ch <= "౿" for ch in r["readback"])
    if expect == "hi":
        assert any("ऀ" <= ch <= "ॿ" for ch in r["readback"])
    if expect == "en":
        assert r["readback"].isascii() or "₹" in r["readback"]
