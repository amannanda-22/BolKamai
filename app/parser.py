"""Rule-based voice-transcript parser for BolKamai.

Turns a transcript such as
    "Order 180, petrol 40, 25 minute wait"
    "swiggy ka order 180 aur chai 20"
    "ఆర్డర్ 180, పెట్రోల్ 40"
into structured items. It runs fully offline: no API key, no network.

Speech engines (Chrome Web Speech API) normally return numerals, so digits are the
main path. Spoken number words (English / Hindi / Telugu, romanised) are a fallback
for typed input and cover the common cases only.
"""
from __future__ import annotations

import re
from typing import Any

# Devanagari + Telugu digits -> ASCII
_DIGIT_MAP = str.maketrans("०१२३४५६७८९౦౧౨౩౪౫౬౭౮౯", "01234567890123456789")

# ----------------------------------------------------------------------------
# Number words
# ----------------------------------------------------------------------------
_EN = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
    "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13,
    "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18,
    "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60,
    "seventy": 70, "eighty": 80, "ninety": 90,
}
_HI = {
    "ek": 1, "do": 2, "teen": 3, "char": 4, "chaar": 4, "paanch": 5, "panch": 5, "chhe": 6,
    "chheh": 6, "chah": 6, "saat": 7, "aath": 8, "nau": 9, "das": 10, "gyarah": 11,
    "barah": 12, "terah": 13, "chaudah": 14, "pandrah": 15, "solah": 16, "satrah": 17,
    "atharah": 18, "unnis": 19, "bees": 20, "pachchis": 25, "pachis": 25, "tees": 30,
    "chalis": 40, "pachas": 50, "saath": 60, "sattar": 70, "assi": 80, "nabbe": 90,
    "dedh": 1.5, "dhai": 2.5,
}
_TE = {
    "okati": 1, "rendu": 2, "moodu": 3, "naalugu": 4, "nalugu": 4, "aidu": 5, "aaru": 6,
    "edu": 7, "enimidi": 8, "tommidi": 9, "padi": 10, "iravai": 20, "muppai": 30,
    "nalabhai": 40, "yabhai": 50, "aravai": 60, "debbhai": 70, "enabhai": 80, "tombhai": 90,
}
_HI_DEV = {
    "एक": 1, "दो": 2, "तीन": 3, "चार": 4, "पांच": 5, "पाँच": 5, "छह": 6, "छः": 6, "छे": 6,
    "सात": 7, "आठ": 8, "नौ": 9, "दस": 10, "ग्यारह": 11, "बारह": 12, "तेरह": 13, "चौदह": 14,
    "पंद्रह": 15, "पन्द्रह": 15, "सोलह": 16, "सत्रह": 17, "अठारह": 18, "उन्नीस": 19, "बीस": 20,
    "पच्चीस": 25, "तीस": 30, "चालीस": 40, "पचास": 50, "साठ": 60, "सत्तर": 70, "अस्सी": 80,
    "नब्बे": 90, "डेढ़": 1.5, "ढाई": 2.5,
}
_HI_EXTRA = {"pachaas": 50, "pachees": 25, "bais": 22, "chaubees": 24, "tis": 30, "paintees": 35,
             "pachpan": 55, "ikkis": 21, "athais": 28, "unchas": 49}
WORD_VALUES: dict[str, float] = {**_EN, **_HI, **_HI_EXTRA, **_HI_DEV, **_TE}
MULT = {
    "hundred": 100, "sau": 100, "vanda": 100, "nooru": 100, "सौ": 100, "सो": 100,
    "thousand": 1000, "hazaar": 1000, "hazar": 1000, "hajar": 1000, "veyyi": 1000,
    "हज़ार": 1000, "हजार": 1000,
}
CURRENCY = {"rs", "rs.", "rupees", "rupee", "rupaye", "rupay", "rupaiye", "inr", "रुपये", "रुपए",
            "రూపాయలు", "రూపాయల", "రూపాయి"}
# words that collide with ordinary English when they stand alone
AMBIGUOUS_SOLO = {"do", "one", "दो", "एक", "नौ", "सात", "चार", "तीन"}


def _consume_number(toks: list[str], i: int, text_has_digits: bool):
    """Try to read one number starting at toks[i]. Returns (value, next_index) or None."""
    total = 0.0
    cur = 0.0
    prev = None  # None | 'word' | 'digit' | 'mult'
    j = i
    used_mult = False
    while j < len(toks):
        t = toks[j]
        if re.fullmatch(r"\d+(?:\.\d+)?", t):
            if prev is not None:
                break
            cur = float(t)
            prev = "digit"
        elif t in WORD_VALUES:
            v = WORD_VALUES[t]
            if prev in (None, "mult"):
                cur += v
                prev = "word"
            elif prev == "word" and _last_tens(toks, j) and v < 10 and t in _EN:
                cur += v  # "twenty five"
            else:
                break
        elif t in MULT:
            m = MULT[t]
            if prev is None:
                cur = 1.0
            if m == 100:
                cur = (cur if cur else 1.0) * 100
            else:
                total += (cur if cur else 1.0) * 1000
                cur = 0.0
            prev = "mult"
            used_mult = True
        elif t == "and" and prev == "mult" and j + 1 < len(toks) and toks[j + 1] in WORD_VALUES:
            j += 1
            continue
        else:
            break
        j += 1
    if prev is None:
        return None
    value = total + cur
    count = j - i
    # a lone small word ("do", "das") is only a number when it is clearly one
    if count == 1 and not used_mult and toks[i] in WORD_VALUES:
        followed_by_currency = j < len(toks) and toks[j] in CURRENCY
        if toks[i] in AMBIGUOUS_SOLO and not followed_by_currency:
            return None
        if value <= 10 and text_has_digits and not followed_by_currency:
            return None
    return value, j


def _last_tens(toks: list[str], j: int) -> bool:
    prev = toks[j - 1] if j > 0 else ""
    return prev in _EN and _EN[prev] >= 20


def _fmt(v: float) -> str:
    return str(int(round(v))) if abs(v - round(v)) < 1e-9 or v >= 100 else str(v)


def words_to_digits(text: str) -> str:
    toks = text.split()
    text_has_digits = any(re.fullmatch(r"\d+(?:\.\d+)?", t) for t in toks)
    out: list[str] = []
    i = 0
    while i < len(toks):
        t = toks[i]
        if re.fullmatch(r"\d+(?:\.\d+)?", t) and not (i + 1 < len(toks) and toks[i + 1] in MULT):
            out.append(t)
            i += 1
            continue
        res = _consume_number(toks, i, text_has_digits) if (t in WORD_VALUES or t in MULT or t.isdigit()) else None
        if res is None:
            out.append(t)
            i += 1
        else:
            val, j = res
            out.append(_fmt(val))
            i = j
    return " ".join(out)


# ----------------------------------------------------------------------------
# Keywords (Latin keywords use word boundaries; a trailing * means prefix match;
# Indic-script keywords are plain substrings)
# ----------------------------------------------------------------------------
KW: dict[str, list[str]] = {
    "payout": ["payout*", "settlement*", "weekly payment", "bank me aaya", "bank mein aaya",
               "transfer*", "पेआउट", "पे-आउट", "सेटलमेंट", "పేఔట్", "పేఅవుట్", "సెటిల్మెంట్"],
    "target": ["target*", "goal", "lakshya", "लक्ष्य", "टारगेट", "టార్గెట్", "లక్ష్యం"],
    "wait": ["wait*", "intezaar", "intezar", "intjaar", "इंतज़ार", "इंतजार", "वेट", "వెయిటింగ్",
             "వెయిట్", "నిరీక్షణ", "ఆగా"],
    "fine": ["challan*", "fine", "fines", "penalty", "चालान", "जुर्माना", "జరిమానా", "చలాన్"],
    "fuel": ["petrol", "diesel", "fuel", "cng", "ev charging", "पेट्रोल", "डीज़ल", "डीजल", "ईंधन",
             "పెట్రోల్", "డీజిల్", "ఇంధనం"],
    "tip": ["tip", "tips", "tipping", "baksheesh", "bakshish", "बख्शीश", "टिप", "టిప్"],
    "incentive": ["incentive*", "bonus*", "surge", "peak hour", "इंसेंटिव", "बोनस", "ఇన్సెంటివ్",
                  "బోనస్"],
    "food": ["chai", "tea", "food", "khana", "lunch", "breakfast", "dinner", "biryani", "snack*",
             "water", "चाय", "खाना", "नाश्ता", "టీ", "భోజనం", "తిండి", "టిఫిన్", "చాయ్"],
    "repair": ["repair*", "puncture", "mechanic", "service", "servicing", "oil change", "tyre",
               "tire", "chain", "brake*", "garage", "मरम्मत", "पंक्चर", "सर्विस", "రిపేర్",
               "సర్వీస్", "సర్వీసింగ్", "పంక్చర్"],
    "parking": ["parking", "toll", "पार्किंग", "टोल", "పార్కింగ్", "టోల్"],
    "phone": ["recharge*", "mobile data", "internet", "रिचार्ज", "రీఛార్జ్", "రీచార్జ్"],
    "expense": ["kharcha", "kharch", "kharcha*", "expense*", "spent", "spend", "खर्च", "खर्चा",
                "ఖర్చు"],
    "earning": ["order*", "deliver*", "trip*", "ride*", "drop*", "earn*", "kama*", "kamm*", "aamdani",
                "amdani", "mila", "mile", "mili", "mil gaya", "mil gaye", "mil gayi", "income",
                "received", "got", "made", "ऑर्डर", "आर्डर", "कमा", "कमाई", "कमाय", "आमदनी", "मिला",
                "मिले", "मिली", "मिल गए", "मिल गया", "मिल गई",
                "ఆర్డర్", "సంపాదన", "సంపాదించా", "వచ్చింది", "వచ్చాయి"],
    "shift_start": ["start shift", "shift start*", "shift shuru", "shuru", "duty start*", "on duty",
                    "going online", "log in", "शिफ्ट शुरू", "शुरू", "शिफ्ट स्टार्ट", "షిఫ్ట్ స్టార్ట్",
                    "మొదలు", "ప్రారంభం", "start my shift", "begin shift"],
    "shift_end": ["end shift", "shift end*", "shift khatam", "khatam", "done for the day", "duty over",
                  "off duty", "going offline", "finish shift", "log out", "समाप्त", "खत्म",
                  "ख़त्म", "శిఫ్ట్ ఎండ్", "ముగిసింది", "అయిపోయింది", "ముగించు"],
    "query": ["kitna", "kitni", "kitne", "how much", "how many", "what", "show", "batao", "bata",
              "summary", "total", "?", "कितना", "कितनी", "कितने", "बताओ", "बताइए", "క్యా", "ఎంత",
              "చెప్పు", "చూపించు", "ఎన్ని"],
}

PLATFORMS: dict[str, list[str]] = {
    "Swiggy": ["swiggy", "swigy", "instamart", "स्विगी", "इंस्टामार्ट", "స్విగ్గీ", "స్విగ్గి"],
    "Zomato": ["zomato", "zomatto", "जोमैटो", "ज़ोमैटो", "జొమాటో", "జోమాటో"],
    "Blinkit": ["blinkit", "blinket", "grofers", "ब्लिंकिट", "బ్లింకిట్"],
    "Zepto": ["zepto", "जेप्टो", "జెప్టో"],
    "Rapido": ["rapido", "रैपिडो", "రాపిడో"],
    "Uber": ["uber", "उबर", "ఉబర్"],
    "Ola": ["ola", "ओला", "ఓలా"],
    "Porter": ["porter", "पोर्टर", "పోర్టర్"],
    "Amazon": ["amazon", "अमेज़न", "अमेजन", "అమెజాన్"],
    "Flipkart": ["flipkart", "फ्लिपकार्ट", "ఫ్లిప్‌కార్ట్", "ఫ్లిప్కార్ట్"],
}

MINUTE_WORDS = ["min", "mins", "minute", "minutes", "minit", "मिनट", "నిమిషాలు", "నిమిషం", "నిమిషాల"]
HOUR_WORDS = ["hour", "hours", "ghanta", "ghante", "घंटे", "घंटा", "గంట", "గంటలు"]

EXPENSE_CATS = ["fuel", "food", "repair", "parking", "phone"]
_cache: dict[str, re.Pattern] = {}


def _is_ascii(s: str) -> bool:
    return all(ord(c) < 128 for c in s)


def _compile(words: list[str]) -> re.Pattern:
    parts = []
    for w in words:
        if _is_ascii(w):
            prefix = w.endswith("*")
            base = re.escape(w[:-1] if prefix else w)
            if w == "?":
                parts.append(r"\?")
            elif prefix:
                parts.append(r"(?<![a-z])" + base)
            else:
                parts.append(r"(?<![a-z])" + base + r"(?![a-z])")
        else:
            parts.append(re.escape(w))
    return re.compile("|".join(parts))


def has(kind: str, text: str) -> bool:
    pat = _cache.get(kind)
    if pat is None:
        pat = _cache[kind] = _compile(KW[kind])
    return bool(pat.search(text))


def find_platform(text: str) -> str | None:
    for name, words in PLATFORMS.items():
        if _compile(words).search(text):
            return name
    return None


# ----------------------------------------------------------------------------
# Normalisation + splitting
# ----------------------------------------------------------------------------
_SEG_SPLIT = re.compile(
    r"\s*(?:,|;|\n|\.\s|\band\b|\baur\b|\bphir\b|\bthen\b|\bplus\b|\bsaath me\b|और|फिर|మరియు|ఆ తర్వాత)\s*"
)


def normalize(text: str) -> str:
    t = text.lower().translate(_DIGIT_MAP)
    t = t.replace("₹", " ").replace("rs.", " rs ")
    t = re.sub(r"(?<=\d),(?=\d{3}\b)", "", t)  # 1,200 -> 1200
    t = re.sub(r"(\d+(?:\.\d+)?)\s*k\b", lambda m: str(int(float(m.group(1)) * 1000)), t)
    t = re.sub(r"(\d)([^\d\s.,:])", r"\1 \2", t)  # 180rs -> 180 rs
    t = re.sub(r"([^\d\s.,:])(\d)", r"\1 \2", t)  # rs180 -> rs 180
    t = re.sub(r"(?<=[a-z])-(?=[a-z])", " ", t)  # twenty-five -> twenty five
    t = re.sub(r"([,;?!])", r" \1 ", t)  # keep punctuation from gluing onto number words
    t = re.sub(r"\.(?=\s|$)", " , ", t)  # sentence-final full stop acts like a comma
    t = words_to_digits(t)
    toks = [w for w in t.split() if w not in CURRENCY]
    return " ".join(toks)


_NUM = re.compile(r"\d+(?:\.\d+)?")


def _numbers(s: str) -> list[float]:
    return [float(x) for x in _NUM.findall(s)]


def _chunks(segment: str) -> list[str]:
    toks = segment.split()
    is_num = [bool(re.fullmatch(r"\d+(?:\.\d+)?", t)) for t in toks]
    if sum(is_num) <= 1:
        return [segment]
    out: list[str] = []
    cur: list[str] = []
    if is_num[0]:  # "180 order 40 petrol": number first -> split before each number
        for t, n in zip(toks, is_num):
            if n and cur:
                out.append(" ".join(cur))
                cur = []
            cur.append(t)
        out.append(" ".join(cur))
    else:  # "order 180 petrol 40": split after each number; tail joins the last chunk
        units = set(MINUTE_WORDS) | set(HOUR_WORDS)
        i = 0
        while i < len(toks):
            cur.append(toks[i])
            if is_num[i]:
                # "25 minute wait": keep the unit (and a following wait word) with its number
                while i + 1 < len(toks) and toks[i + 1] in units:
                    i += 1
                    cur.append(toks[i])
                if cur[-1] in units and i + 1 < len(toks) and has("wait", toks[i + 1]):
                    i += 1
                    cur.append(toks[i])
                out.append(" ".join(cur))
                cur = []
            i += 1
        if cur:
            if out:
                out[-1] += " " + " ".join(cur)
            else:
                out.append(" ".join(cur))
    return out


def _item(type_: str, **kw: Any) -> dict[str, Any]:
    d = {"type": type_, "amount": None, "category": None, "platform": None, "minutes": None,
         "note": None, "at": None}
    d.update(kw)
    return d


def _classify_chunk(chunk: str) -> dict[str, Any] | None:
    nums = _numbers(chunk)
    if not nums:
        return None
    n = nums[0]
    platform = find_platform(chunk)
    if has("payout", chunk):
        return _item("payout_check", amount=n, platform=platform)
    if has("target", chunk):
        return _item("set_target", amount=n)
    if has("wait", chunk):
        minutes = n * 60 if any(re.search(r"(?<![a-z])" + w + r"(?![a-z])", chunk) if _is_ascii(w) else w in chunk
                                for w in HOUR_WORDS) else n
        return _item("wait", minutes=int(round(minutes)), platform=platform)
    if has("fine", chunk):
        return _item("fine", amount=n, category="fine")
    if has("fuel", chunk):
        return _item("expense", amount=n, category="fuel")
    if has("tip", chunk):
        return _item("tip", amount=n, platform=platform)
    if has("incentive", chunk):
        return _item("incentive", amount=n, platform=platform)
    for cat in ("food", "repair", "parking", "phone"):
        if has(cat, chunk):
            return _item("expense", amount=n, category=cat)
    if has("expense", chunk):
        return _item("expense", amount=n, category="other")
    if has("earning", chunk) or platform:
        return _item("earning", amount=n, platform=platform)
    return None


_AM_WORDS = re.compile(r"morning|subah|सुबह|ఉదయం")
_PM_WORDS = re.compile(r"evening|night|shaam|sham|raat|dopahar|afternoon|शाम|रात|दोपहर|సాయంత్రం|రాత్రి|మధ్యాహ్నం")
_TIME_RE = re.compile(r"(?<![\d.:])(\d{1,2})(?::(\d{2}))?(?![\d:])\s*(am|pm)?")


def extract_time(seg: str, kind: str) -> str | None:
    """Clock time for 'shift start at 9 AM' / 'shift ended 8 pm' -> 'HH:MM' (24h), else None."""
    m = _TIME_RE.search(seg)
    if not m:
        return None
    h, mm, mark = int(m.group(1)), int(m.group(2) or 0), m.group(3)
    if h > 23 or mm > 59:
        return None
    if mark == "pm" and h < 12:
        h += 12
    elif mark == "am" and h == 12:
        h = 0
    elif mark is None and h <= 12:
        if _PM_WORDS.search(seg):
            h = h + 12 if h < 12 else h
        elif _AM_WORDS.search(seg):
            h = 0 if h == 12 else h
        elif kind == "end_shift" and h <= 11:
            h += 12  # "shift ended at 8" -> 8 pm
    return f"{h:02d}:{mm:02d}"


def parse_rules(text: str) -> dict[str, Any]:
    """Return {"items": [...], "unparsed": [...], "normalized": str}."""
    norm = normalize(text)
    items: list[dict[str, Any]] = []
    unparsed: list[str] = []
    query_text = None
    for seg in [s for s in _SEG_SPLIT.split(norm) if s.strip()]:
        if has("shift_end", seg) or has("shift_start", seg):
            kind = "end_shift" if has("shift_end", seg) else "start_shift"
            items.append(_item(kind, at=extract_time(seg, kind)))
            continue
        has_num = bool(_numbers(seg))
        if not has_num:
            if has("shift_end", seg):
                items.append(_item("end_shift"))
            elif has("shift_start", seg):
                items.append(_item("start_shift"))
            elif has("query", seg):
                query_text = (query_text + " " + seg) if query_text else seg
            else:
                unparsed.append(seg)
            continue
        for ch in _chunks(seg):
            it = _classify_chunk(ch)
            if it:
                items.append(it)
            else:
                unparsed.append(ch)
    if query_text is not None and not items:
        items.append(_item("query", note=query_text))
    elif query_text is not None:
        unparsed.append(query_text)
    # one platform mentioned overall -> apply to earning-like items missing it
    plats = {p for p in (find_platform(norm),) if p}
    only = {i["platform"] for i in items if i["platform"]} | plats
    if len(only) == 1:
        p = next(iter(only))
        for i in items:
            if i["type"] in ("earning", "incentive", "tip") and not i["platform"]:
                i["platform"] = p
    return {"items": items, "unparsed": unparsed, "normalized": norm}


ALLOWED_TYPES = {"earning", "incentive", "tip", "expense", "fine", "wait", "start_shift", "end_shift",
                 "set_target", "payout_check", "query"}
ALLOWED_CATS = {"fuel", "food", "repair", "parking", "phone", "fine", "other"}


def clean_items(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Sanitise items coming from any source (rules, LLM, or the browser)."""
    out = []
    for it in items:
        t = it.get("type")
        if t not in ALLOWED_TYPES:
            continue
        amount = it.get("amount")
        try:
            amount = float(amount) if amount is not None else None
        except (TypeError, ValueError):
            amount = None
        minutes = it.get("minutes")
        try:
            minutes = int(minutes) if minutes is not None else None
        except (TypeError, ValueError):
            minutes = None
        cat = it.get("category")
        cat = cat if cat in ALLOWED_CATS else None
        if t == "expense" and not cat:
            cat = "other"
        platform = it.get("platform")
        platform = str(platform)[:30] if platform else None
        at = it.get("at")
        at = at if isinstance(at, str) and re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", at) else None
        out.append({"type": t, "amount": amount, "category": cat, "platform": platform,
                    "minutes": minutes, "note": (str(it["note"])[:200] if it.get("note") else None),
                    "at": at})
    return out
