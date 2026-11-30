import os
import tempfile

os.environ["DB_PATH"] = os.path.join(tempfile.mkdtemp(), "t.db")
os.environ["AUTO_SEED_DEMO"] = "false"
for _k in ("ANTHROPIC_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY", "GEMINI_MODEL"):
    os.environ.pop(_k, None)

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

client = TestClient(app)


def setup_module(_):
    client.__enter__()


def teardown_module(_):
    client.__exit__(None, None, None)


def test_health_and_index():
    assert client.get("/api/health").json()["status"] == "ok"
    assert client.get("/").status_code == 200


def test_parse_does_not_save():
    r = client.post("/api/parse", json={"text": "Order 180, petrol 40, 25 minute wait"}).json()
    kinds = [(i["type"], i["amount"], i["minutes"]) for i in r["items"]]
    assert kinds == [("earning", 180.0, None), ("expense", 40.0, None), ("wait", None, 25)]
    assert "Is this correct?" in r["readback"]
    assert client.get("/api/summary").json()["gross"] == 0  # nothing saved yet


def test_confirm_then_dashboard():
    r = client.post("/api/parse", json={"text": "Swiggy order 180, petrol 40"}).json()
    s = client.post("/api/save", json={"items": r["items"]}).json()
    assert s["saved"] == 2
    d = client.get("/api/summary").json()
    assert d["gross"] == 180 and d["costs"] == 40 and d["net"] == 140
    assert d["by_platform"]["Swiggy"] == 180 and d["by_group"]["fuel"] == 40


def test_low_confidence_asks_instead_of_guessing():
    r = client.post("/api/parse", json={"text": "petrol forty", "confidence": 0.55,
                                        "alternatives": [{"text": "petrol forty"}, {"text": "petrol 140"}]}).json()
    it = r["items"][0]
    assert it["uncertain"] is True and it["options"][:2] == [40.0, 140.0]
    assert "₹40 or ₹140" in r["clarify"]


def test_low_confidence_but_hypotheses_agree_asks_nothing():
    r = client.post("/api/parse", json={"text": "order 180, petrol 40", "confidence": 0.6,
                                        "alternatives": [{"text": "order 180, petrol 40"},
                                                         {"text": "order 180 petrol 40"}]}).json()
    assert not any(i["uncertain"] for i in r["items"]) and r["clarify"] is None


def test_only_the_disputed_amount_is_flagged():
    r = client.post("/api/parse", json={"text": "order 180, petrol forty", "confidence": 0.6,
                                        "alternatives": [{"text": "order 180, petrol forty"},
                                                         {"text": "order 180, petrol 140"}]}).json()
    flags = {i["type"]: i["uncertain"] for i in r["items"]}
    assert flags == {"earning": False, "expense": True}


def test_shift_with_time_and_hourly():
    s = client.post("/api/save", json={"items": [{"type": "start_shift", "at": "09:00"}]}).json()
    assert s["saved"] == 1
    assert client.get("/api/summary").json()["open_shift"] is not None
    e = client.post("/api/save", json={"items": [{"type": "end_shift"}]}).json()
    assert "Shift ended" in e["messages"][0]["text"]


def test_question_answered_in_hindi():
    r = client.post("/api/parse", json={"text": "आज कितना कमाया", "lang": "hi-IN"}).json()
    assert r["answer"]["lang"] == "hi" and "₹" in r["answer"]["text"]


def test_edit_delete_entry():
    d = client.get("/api/summary").json()
    eid = d["entries"][0]["id"]
    assert client.patch(f"/api/entries/{eid}", json={"amount": 55}).status_code == 200
    assert client.delete(f"/api/entries/{eid}").status_code == 200
    assert client.delete(f"/api/entries/{eid}").status_code == 404


def test_payout_reconciliation_and_statement():
    client.post("/api/save", json={"items": [{"type": "earning", "amount": 1000, "platform": "Zomato"}]})
    p = client.post("/api/payout", json={"amount": 900, "platform": "Zomato"}).json()
    assert p["status"] == "less" and p["recorded"] >= 1000
    html = client.get("/api/statement?days=7").text
    assert "not an official income" in html.lower() and "Self-recorded" in html
    assert "date_time_local" in client.get("/api/export.csv").text


def test_reminders():
    r = client.post("/api/reminders", json={"kind": "insurance", "due_date": "2099-01-01"})
    assert r.status_code == 200
    assert client.post("/api/reminders", json={"kind": "x", "due_date": "2099-01-01"}).status_code == 400
    assert client.post("/api/reminders", json={"kind": "service", "due_date": "bad"}).status_code == 400
    assert len(client.get("/api/reminders").json()) == 1


def test_demo_is_labelled_and_clearable():
    client.post("/api/demo/seed")
    d = client.get("/api/summary?period=week").json()
    assert d["has_demo"] and d["includes_demo"]
    client.post("/api/demo/clear")
    assert not client.get("/api/summary?period=week").json()["has_demo"]
