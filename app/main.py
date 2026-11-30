"""BolKamai API + static front end. One process, one port, no external services, no secret keys."""
from __future__ import annotations

import base64
import binascii
import mimetypes
import os
import re
import time
from datetime import date
from pathlib import Path
from typing import Any

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, HTMLResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import db, demo, llm, parser, speak, statement, stats

mimetypes.add_type("font/woff2", ".woff2")  # slim Docker images may not know this type

STATIC = Path(__file__).parent / "static"
CONF_THRESHOLD = float(os.environ.get("CONFIDENCE_THRESHOLD", "0.80"))



@asynccontextmanager
async def lifespan(_: FastAPI):
    db.init()
    # First launch only: load clearly-labelled sample data so the dashboard is not empty.
    if os.environ.get("AUTO_SEED_DEMO", "true").lower() == "true" and not db.get_setting("seeded") \
            and db.count_entries() == 0:
        demo.seed()
        db.set_setting("seeded", "1")
    yield


app = FastAPI(title="BolKamai", version="1.0.0", lifespan=lifespan)


# ----------------------------------------------------------------------------
# Models
# ----------------------------------------------------------------------------
class Alt(BaseModel):
    text: str
    confidence: float | None = None


class ParseIn(BaseModel):
    text: str = Field(min_length=1, max_length=600)
    lang: str = "en-IN"
    confidence: float | None = None  # speech recognizer confidence 0..1 (None for typed text)
    alternatives: list[Alt] = []


class Item(BaseModel):
    type: str
    amount: float | None = None
    category: str | None = None
    platform: str | None = None
    minutes: int | None = None
    note: str | None = None
    at: str | None = None


class SaveIn(BaseModel):
    items: list[Item]
    raw: str | None = None
    lang: str = "en-IN"


class EntryPatch(BaseModel):
    amount: float | None = None
    category: str | None = None
    platform: str | None = None
    minutes: int | None = None


class ReminderIn(BaseModel):
    kind: str
    label: str | None = Field(default=None, max_length=60)
    due_date: str
    remind_time: str = "09:00"
    lead_days: int = 7


class PayoutIn(BaseModel):
    amount: float = Field(gt=0)
    platform: str | None = None


# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------
def _options(item: dict[str, Any], alt_parses: list[dict[str, Any]]) -> list[float]:
    """Amounts the rider may have meant: other recognizer hypotheses first, then common slips."""
    n = item["amount"]
    opts: list[float] = [n]
    for ap in alt_parses:
        for it in ap["items"]:
            if it["type"] == item["type"] and it.get("category") == item.get("category") \
                    and it["amount"] is not None and it["amount"] not in opts:
                opts.append(it["amount"])
    if len(opts) < 2:
        opts.append(n + 100 if n < 100 else (n / 10 if n % 10 == 0 else n * 10))
    return opts[:3]


def _ts_for(at: str, now: int) -> int:
    h, m = (int(x) for x in at.split(":"))
    ts = stats.day_start(now) + h * 3600 + m * 60
    return ts - stats.DAY if ts > now + 60 else ts


def _local_today(now: int) -> date:
    return date.fromisoformat(time.strftime("%Y-%m-%d", time.gmtime(now + stats.TZ_OFFSET)))


# ----------------------------------------------------------------------------
# Voice -> structured items (nothing is saved here)
# ----------------------------------------------------------------------------
MONEY_TYPES = ("earning", "incentive", "tip", "expense", "fine", "set_target", "payout_check")
HINT_OF = {"en": "en-IN", "hi": "hi-IN", "te": "te-IN"}


class AudioIn(BaseModel):
    audio_b64: str = Field(min_length=100, max_length=2_200_000)  # 16 kHz mono 16-bit WAV, base64
    lang: str = "en-IN"


def _prepare(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Add the confirmation flags. AI items may carry _alts: other amounts the model thought it could have heard."""
    out = []
    for i in items:
        alts = i.pop("_alts", None) or []
        it = {**i, "uncertain": False, "options": []}
        if alts and it.get("amount") is not None and it["type"] in MONEY_TYPES:
            it["uncertain"], it["options"] = True, ([it["amount"]] + alts)[:3]
        out.append(it)
    return out


def _respond(items: list[dict[str, Any]], unparsed: list[str], engine: str, text: str, lang_hint: str,
             conf: float | None = None, alternatives: list[Alt] | None = None, ai_error: str | None = None) -> dict[str, Any]:
    lang = stats.reply_lang(text, lang_hint)
    items = _prepare(items)
    alternatives = alternatives or []
    if conf is not None and conf < CONF_THRESHOLD and engine == "rules":
        alt_parses = [parser.parse_rules(a.text) for a in alternatives[1:]]
        for it in items:
            if it["type"] in MONEY_TYPES and it["amount"] is not None:
                opts = _options(it, alt_parses)
                heard_differently = any(o != it["amount"] for o in opts[1:]) and any(
                    x["amount"] != it["amount"] for ap in alt_parses for x in ap["items"]
                    if x["type"] == it["type"] and x.get("category") == it.get("category") and x["amount"] is not None)
                # ask only about amounts the recognizer itself disagreed on (or when it gave no second opinion)
                if heard_differently or not alt_parses:
                    it["uncertain"] = True
                    it["options"] = opts

    queries = [i for i in items if i["type"] == "query"]
    actions = [i for i in items if i["type"] != "query"]
    out: dict[str, Any] = {"engine": engine, "lang": lang, "transcript": text, "confidence": conf,
                           "items": actions, "unparsed": unparsed, "answer": None, "ai_error": ai_error,
                           "readback": speak.readback(actions, lang), "clarify": None}
    first_unsure = next((i for i in actions if i["uncertain"]), None)
    if first_unsure:
        out["clarify"] = speak.clarify(first_unsure, lang)
    if queries:
        out["answer"] = stats.answer_query(queries[0].get("note") or text, lang_hint)
        out["readback"] = ""
    return out


@app.post("/api/parse")
def parse(body: ParseIn) -> dict[str, Any]:
    """Typed or browser-transcribed text -> structured items. Nothing is saved here."""
    text = body.text.strip()
    rules = parser.parse_rules(text)
    items, unparsed, engine, ai_error, hint = rules["items"], rules["unparsed"], "rules", None, body.lang
    unclear = body.confidence is not None and 0 < body.confidence < CONF_THRESHOLD and len(body.alternatives) > 1
    # An unclear recognizer result with several hypotheses is settled by the rider choosing between them
    # (offline rules), not by an AI guess. Everything else goes to the AI when a key is set.
    if llm.enabled() and not unclear:  # AI understands free phrasing in any language mix; rules stay the fallback
        try:
            out = llm.understand_text(text, body.lang)
            if out["items"]:
                items, unparsed, engine = out["items"], [], llm.provider() or "ai"
                if out["language"] in HINT_OF:
                    hint = HINT_OF[out["language"]]
        except llm.LLMError as e:
            ai_error = e.message
    conf = body.confidence if (body.confidence is not None and body.confidence > 0) else None
    return _respond(parser.clean_items(items) if engine == "rules" else items, unparsed, engine, text, hint,
                    conf, body.alternatives, ai_error)


@app.post("/api/parse_audio")
def parse_audio(body: AudioIn) -> dict[str, Any]:
    """Recorded speech (WAV) -> transcript + structured items via Gemini. Nothing is saved here."""
    try:
        wav = base64.b64decode(body.audio_b64, validate=True)
    except (binascii.Error, ValueError):
        raise HTTPException(400, "The recording could not be read.")
    if wav[:4] != b"RIFF":
        raise HTTPException(400, "The recording must be a WAV file.")
    try:
        out = llm.understand_audio(wav, body.lang)
    except llm.LLMError as e:
        raise HTTPException(413 if e.kind == "too_big" else 502, e.message)
    hint = HINT_OF.get(out["language"], body.lang)
    return _respond(out["items"], [], llm.provider() or "ai", out["transcript"], hint)


@app.post("/api/ai/test")
def ai_test() -> dict[str, Any]:
    return llm.ping()


# ----------------------------------------------------------------------------
# Save confirmed items
# ----------------------------------------------------------------------------
@app.post("/api/save")
def save(body: SaveIn) -> dict[str, Any]:
    now = int(time.time())
    msgs: list[dict[str, str]] = []
    saved = 0
    payout = None
    for it in parser.clean_items([i.model_dump() for i in body.items]):
        t = it["type"]
        if t in ("earning", "incentive", "tip", "expense", "fine"):
            if not it["amount"] or it["amount"] <= 0:
                msgs.append({"kind": "warn", "text": f"Skipped {t}: amount missing."})
                continue
            db.add_entry(t, it["amount"], it["category"], it["platform"], None, it["note"], "voice")
            saved += 1
        elif t == "wait":
            if not it["minutes"] or it["minutes"] <= 0:
                msgs.append({"kind": "warn", "text": "Skipped waiting time: minutes missing."})
                continue
            db.add_entry("wait", 0, None, it["platform"], it["minutes"], None, "voice")
            saved += 1
        elif t == "start_shift":
            if db.open_shift():
                msgs.append({"kind": "info", "text": "A shift is already running."})
                continue
            db.start_shift(_ts_for(it["at"], now) if it["at"] else now)
            msgs.append({"kind": "ok", "text": "Shift started" + (f" at {it['at']}." if it["at"] else ".")})
            saved += 1
        elif t == "end_shift":
            sh = db.open_shift()
            if not sh:
                msgs.append({"kind": "info", "text": "No shift is running, so there is nothing to end."})
                continue
            ts = _ts_for(it["at"], now) if it["at"] else now
            if ts <= sh["start_ts"]:
                ts = now
                msgs.append({"kind": "info", "text": "End time was before the start, so the current time was used."})
            db.end_shift(sh["id"], ts)
            hrs = (ts - sh["start_ts"]) / 3600
            msgs.append({"kind": "ok", "text": f"Shift ended. Total working time {hrs:.1f} hours."})
            saved += 1
        elif t == "set_target":
            if it["amount"] and it["amount"] > 0:
                db.set_setting("daily_target", str(int(it["amount"])))
                msgs.append({"kind": "ok", "text": f"Daily target set to {stats.inr(it['amount'])}."})
                saved += 1
        elif t == "payout_check":
            if it["amount"] and it["amount"] > 0:
                payout = stats.payout_check(it["amount"], it["platform"], now)
                saved += 1
    return {"saved": saved, "messages": msgs, "payout": payout}


# ----------------------------------------------------------------------------
# Dashboard, records, reminders, payout
# ----------------------------------------------------------------------------
@app.get("/api/summary")
def summary(period: str = Query("today", pattern=r"^(today|yesterday|week|\d{4}-\d{2}-\d{2})$")) -> dict[str, Any]:
    return stats.summary(period)


@app.post("/api/ask")
def ask(body: ParseIn) -> dict[str, Any]:
    return stats.answer_query(body.text, body.lang)


@app.patch("/api/entries/{entry_id}")
def patch_entry(entry_id: int, body: EntryPatch) -> dict[str, bool]:
    fields = {k: v for k, v in body.model_dump().items() if v is not None}
    if "amount" in fields and fields["amount"] <= 0:
        raise HTTPException(400, "Amount must be above zero")
    if not db.update_entry(entry_id, fields):
        raise HTTPException(404, "Entry not found")
    return {"ok": True}


@app.delete("/api/entries/{entry_id}")
def delete_entry(entry_id: int) -> dict[str, bool]:
    if not db.delete_entry(entry_id):
        raise HTTPException(404, "Entry not found")
    return {"ok": True}


@app.get("/api/reminders")
def reminders() -> list[dict[str, Any]]:
    today = _local_today(int(time.time()))
    out = []
    for r in db.list_reminders():
        left = (date.fromisoformat(r["due_date"]) - today).days
        out.append({**r, "days_left": left, "due_soon": left <= r["lead_days"]})
    return out


@app.post("/api/reminders")
def add_reminder(body: ReminderIn) -> dict[str, int]:
    if body.kind not in ("service", "licence", "insurance", "other"):
        raise HTTPException(400, "Unknown reminder type")
    try:
        date.fromisoformat(body.due_date)
    except ValueError:
        raise HTTPException(400, "Date must look like 2026-12-31")
    if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", body.remind_time):
        raise HTTPException(400, "Time must look like 09:30")
    return {"id": db.add_reminder(body.kind, body.label, body.due_date, body.remind_time,
                                  max(0, min(365, body.lead_days)))}


@app.delete("/api/reminders/{rid}")
def delete_reminder(rid: int) -> dict[str, bool]:
    if not db.delete_reminder(rid):
        raise HTTPException(404, "Reminder not found")
    return {"ok": True}


@app.post("/api/payout")
def payout(body: PayoutIn) -> dict[str, Any]:
    return stats.payout_check(body.amount, body.platform)


# ----------------------------------------------------------------------------
# Reports and sample data
# ----------------------------------------------------------------------------
@app.get("/api/statement", response_class=HTMLResponse)
def income_statement(days: int = Query(30, ge=1, le=180), download: bool = False) -> HTMLResponse:
    headers = {"Content-Disposition": 'attachment; filename="bolkamai-self-recorded-income-statement.html"'} \
        if download else {}
    return HTMLResponse(statement.build_html(days), headers=headers)


@app.get("/api/export.csv", response_class=PlainTextResponse)
def export_csv(days: int = Query(30, ge=1, le=180)) -> PlainTextResponse:
    return PlainTextResponse(statement.build_csv(days), media_type="text/csv",
                             headers={"Content-Disposition": 'attachment; filename="bolkamai-records.csv"'})


@app.post("/api/demo/seed")
def seed_demo() -> dict[str, bool]:
    if db.has_demo():
        return {"ok": True}
    demo.seed()
    return {"ok": True}


@app.post("/api/demo/clear")
def clear_demo() -> dict[str, bool]:
    db.clear_demo()
    db.set_setting("seeded", "1")
    return {"ok": True}


@app.post("/api/reset")
def reset() -> dict[str, bool]:
    db.reset_all()
    db.set_setting("seeded", "1")
    return {"ok": True}


@app.get("/api/config")
def config() -> dict[str, Any]:
    return {"llm": llm.enabled(), "ai": llm.status(), "confidence_threshold": CONF_THRESHOLD,
            "tz_offset_minutes": stats.TZ_OFFSET // 60}


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "app": "BolKamai"}


# ----------------------------------------------------------------------------
# Front end
# ----------------------------------------------------------------------------
app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC / "index.html", headers={"Cache-Control": "no-store"})
