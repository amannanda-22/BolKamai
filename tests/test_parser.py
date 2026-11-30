from app.parser import parse_rules


def kinds(text):
    return [(i["type"], i["amount"], i["category"], i["platform"], i["minutes"], i["at"])
            for i in parse_rules(text)["items"]]


def test_brief_examples():
    assert kinds("Order 180, petrol 40, 25 minute wait") == [
        ("earning", 180.0, None, None, None, None), ("expense", 40.0, "fuel", None, None, None),
        ("wait", None, None, None, 25, None)]
    assert kinds("Aaj 500 rupaye kamaya") == [("earning", 500.0, None, None, None, None)]
    assert kinds("Bike servicing ki 600 rupaye kharch hua") == [("expense", 600.0, "repair", None, None, None)]
    assert kinds("Shift start at 9 AM")[0][0::5] == ("start_shift", "09:00")
    assert kinds("Today shift ended at 8 PM")[0][0::5] == ("end_shift", "20:00")


def test_hinglish_and_platforms():
    assert kinds("swiggy ka order 180 aur chai 20") == [
        ("earning", 180.0, None, "Swiggy", None, None), ("expense", 20.0, "food", None, None, None)]
    assert kinds("zomato order 220 tip 30")[1][0] == "tip"


def test_scripts_and_digits():
    assert kinds("ఆర్డర్ 180, పెట్రోల్ 40")[1][1:3] == (40.0, "fuel")
    assert kinds("ऑर्डर १८०, पेट्रोल ४०")[0][1] == 180.0
    assert kinds("शिफ्ट शुरू सुबह 9 बजे")[0][0::5] == ("start_shift", "09:00")


def test_number_words_and_separators():
    assert kinds("Order 1,200 and petrol 2 hazaar")[1][1] == 2000.0
    assert kinds("one hundred eighty order")[0][1] == 180.0
    assert kinds("order 180 25 minute wait petrol 40")[1][4] == 25


def test_questions_have_no_amounts():
    assert kinds("Aaj kitna kamaya?")[0][0] == "query"
    assert kinds("What do I earn today?")[0][0] == "query"
    assert kinds("Which platform gave me better earnings this week?")[0][0] == "query"


def test_unknown_numbers_are_not_guessed():
    r = parse_rules("seven eleven 55")
    assert r["items"] == [] and r["unparsed"]


def test_every_ui_example_phrase_parses():
    cases = {
        "ఈరోజు 500 సంపాదించా": ("earning", 500.0),
        "బైక్ సర్వీసింగ్ 600 ఖర్చు": ("expense", 600.0),
        "आज 500 रुपये कमाया": ("earning", 500.0),
        "बाइक सर्विसिंग 600 रुपये खर्च": ("expense", 600.0),
        "ऑर्डर 180, पेट्रोल 40": ("earning", 180.0),
    }
    for text, (kind, amount) in cases.items():
        first = parse_rules(text)["items"][0]
        assert (first["type"], first["amount"]) == (kind, amount), text
    for text in ["ఈరోజు ఎంత సంపాదించాను?", "పెట్రోల్ ఖర్చు ఎంత?", "आज कितना कमाया?", "पेट्रोल पर कितना खर्च हुआ?",
                 "Petrol pe kitna kharch hua?"]:
        assert parse_rules(text)["items"][0]["type"] == "query", text
    assert parse_rules("షిఫ్ట్ స్టార్ట్ ఉదయం 9 గంటలకు")["items"][0]["at"] == "09:00"


def test_number_words_next_to_punctuation():
    assert [(i["type"], i["amount"]) for i in parse_rules("petrol forty, order 180")["items"]] == [
        ("expense", 40.0), ("earning", 180.0)]
    assert parse_rules("order twenty-five.")["items"][0]["amount"] == 25.0
    assert parse_rules("Aaj kitna kamaya?")["items"][0]["type"] == "query"


def _types(text):
    from app.parser import parse_rules
    r = parse_rules(text)
    items = r if isinstance(r, list) else r.get("items", [])
    return [(i["type"], i.get("amount")) for i in items]


def test_kamaye_plural_hinglish():
    assert _types("aaj maine 500 rupaye kamaye") == [("earning", 500.0)]
    assert ("earning", 500.0) in _types("maine 500 kamaye aur petrol 100 dala")


def test_devanagari_number_words_and_verbs():
    assert _types("बारह सौ कमाए") == [("earning", 1200.0)]
    assert _types("पांच सौ रुपये मिले") == [("earning", 500.0)]
    assert ("earning", 500.0) in _types("आज 500 रुपये कमाए और पेट्रोल 100")


def test_got_made_and_no_false_positive():
    assert _types("got 300 today") == [("earning", 300.0)]
    assert _types("made a call") == []
