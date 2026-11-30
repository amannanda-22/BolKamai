"""Demo data so the dashboard is meaningful on first open. Always flagged demo=1 and clearly labelled in the UI."""
from __future__ import annotations

import random
import time

from . import db, stats

PLATFORMS = ["Swiggy", "Zomato", "Blinkit"]


def seed(now: int | None = None) -> None:
    now = now or int(time.time())
    rnd = random.Random(7)
    today = stats.day_start(now)
    for back in range(6, -1, -1):
        d0 = today - back * stats.DAY
        s_start = d0 + int(9.5 * 3600) + rnd.randint(0, 1800)
        if back == 0:
            s_start = min(s_start, now - 3 * 3600)
            s_end = None
            horizon = now
        else:
            s_end = s_start + int((9 + rnd.random() * 2) * 3600)
            horizon = s_end
        if s_end is None:
            db.start_shift(s_start, demo=1)
        else:
            db.add_closed_shift(s_start, s_end, demo=1)
        span = max(horizon - s_start, 3600)
        n_orders = rnd.randint(9, 14) if back else rnd.randint(5, 8)
        for _ in range(n_orders):
            ts = s_start + rnd.randint(0, span - 60)
            db.add_entry("earning", rnd.choice([42, 48, 55, 61, 68, 75, 82, 95]), platform=rnd.choice(PLATFORMS),
                         ts=ts, demo=1, raw="demo")
        for _ in range(rnd.randint(2, 4)):
            db.add_entry("wait", 0, minutes=rnd.choice([10, 15, 20, 25, 35]), ts=s_start + rnd.randint(0, span - 60),
                         demo=1, raw="demo")
        db.add_entry("expense", rnd.choice([160, 180, 200, 240]), category="fuel", ts=s_start + 1800, demo=1, raw="demo")
        db.add_entry("expense", rnd.choice([40, 60, 70]), category="food", ts=s_start + span // 2, demo=1, raw="demo")
        if back in (1, 4):
            db.add_entry("incentive", rnd.choice([150, 220, 300]), platform="Swiggy", ts=horizon - 600, demo=1, raw="demo")
        if back in (2, 5):
            db.add_entry("tip", rnd.choice([20, 30]), platform="Zomato", ts=horizon - 900, demo=1, raw="demo")
        if back == 3:
            db.add_entry("expense", 180, category="repair", ts=s_start + 3600, demo=1, raw="demo")
            db.add_entry("fine", 200, category="fine", ts=s_start + 7200, demo=1, raw="demo")
    from datetime import date, timedelta
    base = date.fromtimestamp(now)
    db.add_reminder("service", "Bike service (sample)", str(base + timedelta(days=5)), "09:00", 7, demo=1)
    db.add_reminder("insurance", "Insurance expiry (sample)", str(base + timedelta(days=21)), "10:00", 14, demo=1)
    db.add_reminder("licence", "Driving licence expiry (sample)", str(base + timedelta(days=120)), "10:00", 30, demo=1)
    if not db.get_setting("daily_target"):
        db.set_setting("daily_target", "900")
