"""Read-back and clarification sentences in English, Hindi and Telugu.

The read-back is what the rider hears after each voice entry ("I understood an earning of
Rs 180 ... Is this correct?"). Nothing is saved until the rider taps Confirm."""
from __future__ import annotations

from typing import Any

from .stats import inr

CAT = {
    "en": {"fuel": "fuel", "food": "food", "repair": "servicing", "parking": "parking", "phone": "recharge",
           "fine": "fine", "other": "other"},
    "hi": {"fuel": "पेट्रोल", "food": "खाने", "repair": "सर्विसिंग", "parking": "पार्किंग", "phone": "रिचार्ज",
           "fine": "चालान", "other": "अन्य"},
    "te": {"fuel": "పెట్రోల్", "food": "భోజనం", "repair": "సర్వీసింగ్", "parking": "పార్కింగ్",
           "phone": "రీఛార్జ్", "fine": "జరిమానా", "other": "ఇతర"},
}


def _phrase(it: dict[str, Any], lang: str) -> str | None:
    t = it["type"]
    a = inr(it["amount"]) if it.get("amount") is not None else ""
    at = it.get("at") or ""
    cat = CAT[lang].get(it.get("category") or "other", "")
    if lang == "hi":
        return {
            "earning": f"{a} की कमाई", "incentive": f"{a} का इंसेंटिव", "tip": f"{a} की टिप",
            "expense": f"{a} का {cat} खर्च", "fine": f"{a} का चालान",
            "wait": f"{it.get('minutes')} मिनट का इंतज़ार",
            "start_shift": "शिफ्ट शुरू" + (f" {at} बजे" if at else ""),
            "end_shift": "शिफ्ट खत्म" + (f" {at} बजे" if at else ""),
            "set_target": f"{a} का रोज़ का टारगेट", "payout_check": f"{a} का पेआउट",
        }.get(t)
    if lang == "te":
        return {
            "earning": f"{a} సంపాదన", "incentive": f"{a} ఇన్సెంటివ్", "tip": f"{a} టిప్",
            "expense": f"{a} {cat} ఖర్చు", "fine": f"{a} జరిమానా",
            "wait": f"{it.get('minutes')} నిమిషాల వేచి ఉండటం",
            "start_shift": "షిఫ్ట్ ప్రారంభం" + (f" {at}" if at else ""),
            "end_shift": "షిఫ్ట్ ముగింపు" + (f" {at}" if at else ""),
            "set_target": f"{a} రోజువారీ టార్గెట్", "payout_check": f"{a} పేఔట్",
        }.get(t)
    return {
        "earning": f"an earning of {a}", "incentive": f"an incentive of {a}", "tip": f"a tip of {a}",
        "expense": f"a {cat} expense of {a}", "fine": f"a fine of {a}",
        "wait": f"{it.get('minutes')} minutes of waiting",
        "start_shift": "shift start" + (f" at {at}" if at else ""),
        "end_shift": "shift end" + (f" at {at}" if at else ""),
        "set_target": f"a daily target of {a}", "payout_check": f"a payout of {a}",
    }.get(t)


def readback(items: list[dict[str, Any]], lang: str) -> str:
    parts = [p for p in (_phrase(i, lang) for i in items if i["type"] != "query") if p]
    if not parts:
        return ""
    if lang == "hi":
        return "मैंने समझा: " + ", ".join(parts) + "। क्या यह सही है?"
    if lang == "te":
        return "నేను అర్థం చేసుకున్నది: " + ", ".join(parts) + ". ఇది సరైనదేనా?"
    joined = parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]
    return f"I understood {joined}. Is this correct?"


def clarify(item: dict[str, Any], lang: str) -> str:
    """Ask only about the uncertain amount, e.g. 'Was your fuel expense Rs 40 or Rs 140?'"""
    opts = item.get("options") or []
    cat = CAT[lang].get(item.get("category") or "", "")
    what = {"earning": {"en": "earning", "hi": "कमाई", "te": "సంపాదన"},
            "incentive": {"en": "incentive", "hi": "इंसेंटिव", "te": "ఇన్సెంటివ్"},
            "tip": {"en": "tip", "hi": "टिप", "te": "టిప్"},
            "fine": {"en": "fine", "hi": "चालान", "te": "జరిమానా"},
            "expense": {"en": f"{cat} expense", "hi": f"{cat} खर्च", "te": f"{cat} ఖర్చు"},
            }.get(item["type"], {"en": "amount", "hi": "रकम", "te": "మొత్తం"})[lang]
    a = [inr(o) for o in opts[:3]]
    if len(a) < 2:
        return {"en": f"I am not sure about the {what}. Please say it again or type it.",
                "hi": f"{what} साफ़ नहीं सुनाई दी। कृपया दोबारा बोलिए या टाइप कीजिए।",
                "te": f"{what} స్పష్టంగా వినిపించలేదు. దయచేసి మళ్లీ చెప్పండి లేదా టైప్ చేయండి."}[lang]
    if lang == "hi":
        return f"आपका {what} {a[0]} था या {a[1]}?"
    if lang == "te":
        return f"మీ {what} {a[0]}నా లేక {a[1]}నా?"
    return f"Was your {what} {a[0]} or {a[1]}?"
