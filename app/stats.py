"""Earnings maths and spoken-question answers."""
from __future__ import annotations

import os
import re
import time
from collections import defaultdict
from typing import Any

from . import db

TZ_OFFSET = int(os.environ.get("TZ_OFFSET_MINUTES", "330")) * 60  # default IST (UTC+5:30)
DAY = 86400
INCOME = ("earning", "incentive", "tip")
COSTS = ("expense", "fine")


def day_start(now: int) -> int:
    local = now + TZ_OFFSET
    return local - local % DAY - TZ_OFFSET


GROUP = {"fuel": "fuel", "repair": "servicing", "fine": "fines"}  # everything else -> other


def bounds(period: str, now: int | None = None) -> tuple[int, int, str]:
    now = now or int(time.time())
    today = day_start(now)
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", period or ""):  # a specific day, e.g. 2026-11-28
        import calendar
        y, m, d = (int(x) for x in period.split("-"))
        start = calendar.timegm((y, m, d, 0, 0, 0)) - TZ_OFFSET
        return start, start + DAY, period
    if period == "yesterday":
        return today - DAY, today, "yesterday"
    if period == "week":
        return today - 6 * DAY, now + 1, "week"
    return today, now + 1, "today"


def summary(period: str = "today", now: int | None = None) -> dict[str, Any]:
    now = now or int(time.time())
    start, end, label = bounds(period, now)
    rows = db.entries_between(start, end)
    gross = incentives = tips = base = costs = 0.0
    by_group: dict[str, float] = defaultdict(float)
    wait = orders = 0
    by_cat: dict[str, float] = defaultdict(float)
    by_plat: dict[str, float] = defaultdict(float)
    for r in rows:
        k, a = r["kind"], r["amount"] or 0
        if k == "earning":
            base += a
            orders += 1
        elif k == "incentive":
            incentives += a
        elif k == "tip":
            tips += a
        if k in INCOME:
            gross += a
            by_plat[r["platform"] or "Unspecified"] += a
        elif k in COSTS:
            costs += a
            by_cat[r["category"] or "other"] += a
            by_group[GROUP.get(r["category"] or "other", "other")] += a
        elif k == "wait":
            wait += r["minutes"] or 0
    secs = 0
    shift_list = []
    for sh in db.shifts_between(start, end):
        s0, s1 = max(sh["start_ts"], start), min(sh["end_ts"] or now, end)
        secs += max(0, s1 - s0)
        shift_list.append({"start_ts": sh["start_ts"], "end_ts": sh["end_ts"]})
    hours = secs / 3600
    net = gross - costs
    target = db.get_setting("daily_target")
    target_v = float(target) if target else None
    t_start, t_end, _ = bounds("today", now)
    today_net = sum((r["amount"] or 0) * (1 if r["kind"] in INCOME else -1)
                    for r in db.entries_between(t_start, t_end) if r["kind"] in INCOME + COSTS)
    shift = db.open_shift()
    return {
        "period": label, "start": start, "end": end,
        "gross": round(gross, 2), "base": round(base, 2), "incentives": round(incentives, 2),
        "tips": round(tips, 2), "costs": round(costs, 2), "net": round(net, 2),
        "orders": orders, "wait_minutes": wait, "hours": round(hours, 2),
        "hourly": round(net / hours, 1) if hours >= 0.05 else None,
        "by_category": {k: round(v, 2) for k, v in sorted(by_cat.items(), key=lambda x: -x[1])},
        "by_group": {g: round(by_group.get(g, 0.0), 2) for g in ("fuel", "servicing", "fines", "other")},
        "by_platform": {k: round(v, 2) for k, v in sorted(by_plat.items(), key=lambda x: -x[1])},
        "shifts": sorted(shift_list, key=lambda x: x["start_ts"]),
        "daily": daily_series(now),
        "includes_demo": any(r.get("demo") for r in rows),
        "target": target_v,
        "target_progress": round(max(0.0, today_net) / target_v * 100) if target_v else None,
        "today_net": round(today_net, 2),
        "open_shift": {"start_ts": shift["start_ts"]} if shift else None,
        "entries": rows[:30],
        "has_demo": db.has_demo(),
        "now": now,
    }


def daily_series(now: int) -> list[dict[str, Any]]:
    """Net / gross / costs for each of the last 7 days (for the bar chart)."""
    today = day_start(now)
    out = []
    for back in range(6, -1, -1):
        d0 = today - back * DAY
        g = c = 0.0
        for r in db.entries_between(d0, d0 + DAY):
            if r["kind"] in INCOME:
                g += r["amount"] or 0
            elif r["kind"] in COSTS:
                c += r["amount"] or 0
        label = time.strftime("%a", time.gmtime(d0 + TZ_OFFSET))
        out.append({"label": label, "date": time.strftime("%Y-%m-%d", time.gmtime(d0 + TZ_OFFSET)),
                    "gross": round(g), "costs": round(c), "net": round(g - c)})
    return out


# ----------------------------------------------------------------------------
# Payout check
# ----------------------------------------------------------------------------
def payout_check(declared: float, platform: str | None, now: int | None = None) -> dict[str, Any]:
    now = now or int(time.time())
    rows = db.entries_between(now - 7 * DAY, now + 1)
    rec = sum(r["amount"] or 0 for r in rows if r["kind"] in INCOME
              and (not platform or (r["platform"] or "").lower() == platform.lower()))
    diff = declared - rec
    tol = max(20.0, 0.02 * max(declared, rec))
    status = "match" if abs(diff) <= tol else ("more" if diff > 0 else "less")
    return {"declared": declared, "recorded": round(rec, 2), "diff": round(diff, 2),
            "platform": platform, "status": status}


# ----------------------------------------------------------------------------
# Spoken answers (en / hi / te)
# ----------------------------------------------------------------------------
def inr(n: float) -> str:
    n = int(round(n))
    s, neg = str(abs(n)), n < 0
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        head = re.sub(r"(\d)(?=(\d\d)+$)", r"\1,", head)
        s = head + "," + tail
    return ("-" if neg else "") + "₹" + s


T = {
    "en": {
        "p": {"today": "Today", "yesterday": "Yesterday", "week": "Last 7 days"},
        "earn": "{p}: you earned {gross} in total, spent {costs}, so your net is {net}.",
        "exp": "{p}: your expenses are {costs}{detail}.",
        "hourly": "{p}: net {net} over {hours} hours, that is {hourly} per hour.",
        "nohours": "{p}: net is {net}. Say 'start shift' and 'end shift' so I can work out your hourly earning.",
        "target": "Daily target {t}. Net so far today is {net}, that is {pct} percent.",
        "notarget": "No daily target set. Say 'target 1500' to set one.",
        "wait": "{p}: you waited {m} minutes in total.",
        "plat": "{p}: your best platform is {name} with {amt}.",
        "empty": "{p}: nothing recorded yet.",
        "fuel": " (fuel {x})",
    },
    "hi": {
        "p": {"today": "आज", "yesterday": "कल", "week": "पिछले 7 दिन"},
        "earn": "{p}: कुल कमाई {gross}, खर्च {costs}, यानी नेट {net}।",
        "exp": "{p}: आपका खर्च {costs} रहा{detail}।",
        "hourly": "{p}: {hours} घंटे में नेट {net}, यानी {hourly} प्रति घंटा।",
        "nohours": "{p}: नेट {net} है। घंटे की कमाई जानने के लिए 'शिफ्ट शुरू' और 'शिफ्ट खत्म' बोलिए।",
        "target": "रोज़ का टारगेट {t} है। आज अब तक नेट {net}, यानी {pct} प्रतिशत।",
        "notarget": "टारगेट सेट नहीं है। 'टारगेट 1500' बोलकर सेट कीजिए।",
        "wait": "{p}: कुल {m} मिनट इंतज़ार किया।",
        "plat": "{p}: सबसे अच्छा प्लेटफ़ॉर्म {name} है, {amt} के साथ।",
        "empty": "{p}: अभी कुछ दर्ज नहीं है।",
        "fuel": " (पेट्रोल {x})",
    },
    "te": {
        "p": {"today": "ఈరోజు", "yesterday": "నిన్న", "week": "గత 7 రోజులు"},
        "earn": "{p}: మొత్తం సంపాదన {gross}, ఖర్చు {costs}, నికర ఆదాయం {net}.",
        "exp": "{p}: మీ ఖర్చు {costs}{detail}.",
        "hourly": "{p}: {hours} గంటల్లో నికర ఆదాయం {net}, అంటే గంటకు {hourly}.",
        "nohours": "{p}: నికర ఆదాయం {net}. గంట సంపాదన తెలుసుకోవాలంటే 'షిఫ్ట్ స్టార్ట్', 'షిఫ్ట్ ఎండ్' చెప్పండి.",
        "target": "రోజువారీ టార్గెట్ {t}. ఈరోజు ఇప్పటివరకు నికర ఆదాయం {net}, అంటే {pct} శాతం.",
        "notarget": "టార్గెట్ సెట్ చేయలేదు. 'టార్గెట్ 1500' అని చెప్పి సెట్ చేయండి.",
        "wait": "{p}: మొత్తం {m} నిమిషాలు వేచి ఉన్నారు.",
        "plat": "{p}: ఉత్తమ ప్లాట్‌ఫామ్ {name}, {amt}.",
        "empty": "{p}: ఇంకా ఏమీ నమోదు కాలేదు.",
        "fuel": " (పెట్రోల్ {x})",
    },
}


def reply_lang(text: str, hint: str = "en-IN") -> str:
    if re.search(r"[ఀ-౿]", text):
        return "te"
    if re.search(r"[ऀ-ॿ]", text):
        return "hi"
    h = (hint or "en")[:2].lower()
    return h if h in T else "en"


def _period_of(q: str) -> str:
    if re.search(r"yesterday|(?<![a-z])kal(?![a-z])|कल|నిన్న", q):
        return "yesterday"
    if re.search(r"week|hafte|hafta|saptah|हफ्ते|हफ़्ते|सप्ताह|వారం|వారాల", q):
        return "week"
    return "today"


def answer_query(text: str, lang_hint: str = "en-IN", now: int | None = None) -> dict[str, Any]:
    from .parser import has, normalize  # local import avoids a cycle at import time

    q = normalize(text)
    lang = reply_lang(text, lang_hint)
    t = T[lang]
    period = _period_of(q)
    s = summary(period, now)
    p = t["p"][s["period"]]
    if re.search(r"target|lakshya|लक्ष्य|टारगेट|టార్గెట్|లక్ష్యం", q):
        msg = t["target"].format(t=inr(s["target"]), net=inr(s["today_net"]), pct=s["target_progress"]) \
            if s["target"] else t["notarget"]
        return {"text": msg, "lang": lang, "summary": s}
    if s["gross"] == 0 and s["costs"] == 0 and not s["wait_minutes"]:
        return {"text": t["empty"].format(p=p), "lang": lang, "summary": s}
    if re.search(r"per hour|hourly|ghante|ghanta|घंटे|घंटा|గంట", q):
        msg = t["hourly"].format(p=p, net=inr(s["net"]), hours=f"{s['hours']:.1f}", hourly=inr(s["hourly"])) \
            if s["hourly"] is not None else t["nohours"].format(p=p, net=inr(s["net"]))
    elif has("wait", q):
        msg = t["wait"].format(p=p, m=s["wait_minutes"])
    elif re.search(r"platform|kaunsa|kaun sa|best|which app|प्लेटफ़ॉर्म|प्लेटफॉर्म|कौन|ప్లాట్‌ఫామ్|ప్లాట్ఫామ్", q) \
            and s["by_platform"]:
        name, amt = next(iter(s["by_platform"].items()))
        msg = t["plat"].format(p=p, name=name, amt=inr(amt))
    elif has("expense", q) or has("fuel", q) or re.search(r"spent|खर्च|ఖర్చు", q):
        fuel = s["by_category"].get("fuel")
        msg = t["exp"].format(p=p, costs=inr(s["costs"]), detail=t["fuel"].format(x=inr(fuel)) if fuel else "")
    else:
        msg = t["earn"].format(p=p, gross=inr(s["gross"]), costs=inr(s["costs"]), net=inr(s["net"]))
    return {"text": msg, "lang": lang, "summary": s}
