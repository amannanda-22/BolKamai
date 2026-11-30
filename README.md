# BolKamai (बोल कमाई) — a voice-first earnings co-pilot for India's delivery riders

> **Speak. Confirm. Know your real earnings.**
> Team **Audrix** · Scaler × Wispr Flow "Build for Bharat" · Round 2 prototype
> Theme: **Livelihoods and small business**
>
> **Languages today:** English and Hindi/Hinglish are tested end to end (speaking and spoken replies). **Telugu is in beta**: the screen is translated and the AI can understand it, but we have not finished testing speech recognition and spoken replies for it. More Indian languages are planned next.
>
> **Live demo (no install, no key needed):** <https://bolkamai.onrender.com>. It runs the same code with AI voice switched on. Notes: the first open can take up to a minute while the free server wakes up; the demo has one shared database and no login, so everyone sees the same records; and with AI voice on, the recording is sent through our server to Google Gemini. To run it yourself without a key, use the Docker steps below.

India's gig delivery riders work 10–12 hour days but usually cannot say what they actually take home. Fuel, waiting time at restaurants, bike servicing, fines and incentives are never added up, so income is guessed from app screens and memory. Typing numbers in Telugu or Hindi on a small phone between orders is slow, so records never get kept.

BolKamai lets a rider **say** it: *"Order 180, petrol 40, 25 minute wait."* The app understands English and Hindi/Hinglish (Telugu is in beta), shows an editable card, and saves only after the rider taps **Confirm**. Then it shows net earnings, true hourly earning, expense breakdown, platform comparison and a daily target.

> **Safety:** BolKamai is designed for safe, stationary moments only (at a petrol pump, parked outside a restaurant). It never asks a rider to use it while riding, and says so on screen.

---

## 1. Quick start (one command)

You need only **Docker** with Compose. No account, no API key, no `.env` file.

```bash
git clone <this-repo-url>
cd bolkamai
docker compose up --build
```

Then open **http://localhost:3000** in **Google Chrome** (on a phone or laptop).

That is all. The first launch loads clearly labelled **SAMPLE** data so the dashboard is not empty (see [Sample data vs real data](#sample-data-vs-real-data)).

To stop: `Ctrl+C`, then `docker compose down`. Your records live in a Docker volume (`bolkamai-data`) and survive restarts. To wipe everything: `docker compose down -v`.

### Turn on AI voice: speak in ANY language mix (optional, 2 minutes)

Without a key the app understands simple, clear phrases offline. With a free **Google AI Studio** key, a rider can say anything, in English, Hindi or Hinglish (Telugu is in beta), and in any order: *"aaj maine paanch sau kamaye, sau ka petrol dala"*, *"ఈరోజు ఐదు వందలు వచ్చాయి, పెట్రోల్ నూరు"*, *"bhai 20 minute wait karna pada"*.

1. Create a key at <https://aistudio.google.com/apikey>.
2. In the project folder, create a file named **`.env`** (next to `docker-compose.yml`) with one line:
   ```
   GEMINI_API_KEY=paste-your-key-here
   ```
3. Run `docker compose up --build` (or `docker compose up -d --force-recreate` if it was already running).
4. Open the app. The pill above the mic should read **"AI voice on · speak in any language"**. Scroll to the bottom and tap **Test AI** to confirm the key works.

How it works with a key: the browser records a few seconds, sends a small 16 kHz WAV to *this server*, and the server asks Gemini for the transcript and the structured entries. **The key stays on the server**; it is never sent to the browser. It lives in `.env`, which is git-ignored.
Never put the key in the code or commit it. Anyone who clones a public repo would get it.

### Try it in 60 seconds

1. Tap the big **microphone**, allow the microphone, and say: **"Order 180, petrol 40, 25 minute wait."** (With AI voice on you can say it in your own words and language; it stops listening by itself when you pause.)
2. A **Detected entry** card appears and the app speaks: *"I understood an earning of ₹180, a fuel expense of ₹40 and 25 minutes of waiting. Is this correct?"*
3. Tap **Edit** to change anything, then **Confirm**. Nothing is saved before this tap.
4. Watch **Net earnings**, **Per hour** and the charts update.
5. Say **"Aaj kitna kamaya?"** (or tap the example chip) and the answer is shown and spoken.
6. Switch the language selector to **हिन्दी** and try the example chips. **తెలుగు (beta)** is there too, but it is still being tested.

No microphone, or not using Chrome? Every example is a tap-to-run chip, and there is a text box. The whole flow works by typing too.

### Without Docker (optional)

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
PORT=3000 DB_PATH=./data/bolkamai.db uvicorn app.main:app --port 3000
```

Run the tests: `pip install -r requirements-dev.txt && python -m pytest -q`

---

## 2. What the prototype does

| Area | What works |
|---|---|
| **Voice entry** | Mic button + language selector (English / हिन्दी / తెలుగు beta). **With a Gemini key (AI voice): speak English, Hindi or Hinglish in free phrasing** (Telugu is in beta); the waveform reacts to your voice and the mic stops by itself on silence. **Without a key:** offline rules for clear phrases ("Swiggy ka order 180 aur chai 20", Hindi and Telugu script, "2 hazaar", "do sau", "1.5k"). |
| **Intents** | Delivery earning, incentive, tip, expense (fuel, food, servicing, parking, recharge, other), fine, waiting time, shift start/end with clock time ("Shift start at 9 AM"), daily target, weekly payout check, and questions. |
| **Confirm before saving** | Every entry shows an **editable confirmation card** (type, amount, category, platform, minutes, time) with **Edit / Confirm / Discard / Speak again**, plus a spoken read-back. Nothing is written until **Confirm**. |
| **Never silently guess amounts** | If the recognizer's confidence is low and its own hypotheses disagree (for example 40 vs 140), the card asks *"Was your fuel expense ₹40 or ₹140?"* and **blocks Confirm until the rider picks**. Only the disputed amount is asked about. |
| **Dashboard** | Gross, expenses, **net**, **actual hourly earning** (from recorded shift hours), orders, waiting time, **daily target with progress**, expense breakdown (fuel / servicing / fines / other), platform-wise comparison, last-7-days chart, shift start/end/duration. Filter by **Today / 7 days / any single day**. |
| **Voice questions** | "Aaj kitna kamaya?", "Petrol pe kitna kharch hua?", "Which platform gave me better earnings this week?", hourly, waiting, target. Answered as **text and spoken audio, in the language the rider used** (English and Hindi are tested; Telugu is in beta). |
| **Records** | Every saved record can be **edited** or **deleted**. |
| **Reminders** | Bike servicing, driving-licence expiry, insurance expiry: rider sets the date, reminder time and how many days before to start. Shown on screen and as browser notifications while the app is open. |
| **Weekly payout check** | Rider enters the payout received; BolKamai compares it with the rider's own records for the last 7 days and says *matches / more / less*. It states plainly that it cannot see any platform account. |
| **Income statement** | One-tap **self-recorded income statement** (HTML you can print to PDF) and a **CSV** export. Clearly labelled *"not an official income certificate"*, and it adds a red banner if sample data is included. |
| **Languages** | The whole interface (labels, buttons, messages) is available in English and Hindi, plus **Telugu (beta)**, with self-hosted fonts (Bricolage Grotesque, Plus Jakarta Sans, Noto Sans Devanagari and Telugu) so the script looks right offline. |
| **If it is not understood** | It never dead-ends: the app shows what it heard and, when a number was heard, offers one-tap **Earning ₹X / Expense ₹X / Tip ₹X** buttons. |
| **Feel** | Staged card reveals, number count-ups, bar-chart growth, a coin-burst when an entry is saved, a floating mic when you scroll, language-switch crossfade. All of it switches off under the browser's *reduce motion* setting. |

### Sample data vs real data

* On the very first launch the app loads **SAMPLE** entries so the charts have something to show. Each sample record carries a purple **SAMPLE** tag, a banner says *"You are looking at SAMPLE data, not real rider records"*, and the income statement refuses to look real (red *SAMPLE DATA INCLUDED* banner).
* **Clear sample data** removes only the sample rows and keeps anything you entered. **Delete all my data** wipes everything.
* Start empty instead: set `AUTO_SEED_DEMO=false`.

---

## 3. How it works

```
 Chrome Web Speech API                 FastAPI (one container, one port)                 SQLite file
 (mic -> transcript +      POST /api/parse   ┌──────────────────────────────┐
  confidence + 3 alts) ───────────────────▶  │ parser.py  rule engine (offline)│
                                             │   normalise -> number words ->  │
 typed text / example chips ───────────────▶ │   split -> classify -> items    │
                                             │ llm.py     OPTIONAL Gemini (audio+text) │
 editable confirmation card ◀─────────────── │ speak.py   read-back + "₹40 or  │
   (Edit / Confirm / Discard)    items       │            ₹140?" in en/hi/te    │
        │                                    └──────────────────────────────┘
        │ POST /api/save  (only on Confirm)   stats.py  net, hourly, answers      /data/bolkamai.db
        └────────────────────────────────────▶ db.py     entries, shifts, reminders (Docker volume)
```

* **Parse, never save.** `/api/parse` only interprets speech. `/api/save` is the only route that writes, and the browser calls it only after **Confirm**.
* **Offline rule engine (default).** `app/parser.py` normalises the text (digits in three scripts, number words like "forty" / "do sau", "1.5k"), splits it into segments, and classifies each by keywords in English, Hinglish, Hindi and Telugu. This is what runs when you start the app: **no key, no network**.
* **Optional AI understanding.** If `GEMINI_API_KEY` is set, `app/llm.py` sends the rider's recording (or typed text) to Gemini and asks for `{transcript, language, items}` as JSON. Every item is validated by `clean_items`, so a bad model reply can never write garbage. Model ids change often, so the app tries `GEMINI_MODEL` if set, otherwise a short list of current Flash models, and remembers the one that works; a rate-limited model moves on to the next. Typed text falls back to the rule engine on any AI error. If the model is unsure of a number it returns the other possibilities, and the rider gets the same **"₹40 or ₹140?"** choice. An `ANTHROPIC_API_KEY` is supported for typed text only (Claude takes no audio here).
* **Confidence check.** The browser asks the speech API for the confidence and up to 3 alternative transcripts. If confidence is below `CONFIDENCE_THRESHOLD` (default 0.80), each alternative is parsed with the same rule engine. An amount is flagged only where the hypotheses disagree (or there was no second opinion), and the rider must choose.
* **Money maths** (`app/stats.py`): `net = earnings + incentives + tips − expenses − fines`; `hourly = net ÷ recorded shift hours` (an open shift counts up to now); week = last 7 days including today.

### API (all JSON, under `/api`)

| Method & path | Purpose |
|---|---|
| `POST /parse` | Transcript (+ confidence, alternatives) → items, read-back, clarification question, or an answer to a question. **Saves nothing.** |
| `POST /parse_audio` | AI voice: base64 16 kHz WAV → transcript + the same response as `/parse`. Needs `GEMINI_API_KEY`. **Saves nothing.** |
| `POST /ai/test` | Tiny live check of the configured AI key. Never returns the key. |
| `POST /save` | Save the confirmed items (earnings, expenses, waiting, shifts, target, payout check). |
| `GET /summary?period=today\|yesterday\|week\|YYYY-MM-DD` | Dashboard numbers, charts data, shifts, records. |
| `PATCH /entries/{id}` · `DELETE /entries/{id}` | Edit or delete a record. |
| `GET/POST /reminders` · `DELETE /reminders/{id}` | Servicing / licence / insurance reminders. |
| `POST /payout` | Compare a payout amount with the last 7 days of records. |
| `GET /statement?days=30[&download=true]` · `GET /export.csv` | Self-recorded income statement and CSV. |
| `POST /demo/seed` · `/demo/clear` · `/reset` | Sample-data controls. |
| `GET /health` · `GET /config` | Health check and non-secret config. |

---

## 4. Configuration

Everything has a safe default; the app starts with **no `.env` file**. Copy `.env.example` to `.env` only to change something.

| Variable | Default | Meaning |
|---|---|---|
| `PORT` | `3000` | Port inside the container (compose maps `3000:3000`). |
| `DB_PATH` | `/data/bolkamai.db` | SQLite file (Docker volume). |
| `GEMINI_API_KEY` | *(empty)* | Optional. Turns on **AI voice** (any language mix, audio understanding). Empty = fully offline rules. |
| `GEMINI_MODEL` | *(empty)* | Optional. Force a Gemini model id. Empty = automatic (tries current Flash models). |
| `ANTHROPIC_API_KEY` | *(empty)* | Optional alternative for typed text only. |
| `BOLKAMAI_MODEL` | `claude-haiku-5-5` | Model used only with the Anthropic key. |
| `TZ_OFFSET_MINUTES` | `330` | Minutes ahead of UTC (India = 330) for "today" and shift times. |
| `AUTO_SEED_DEMO` | `true` | Load labelled sample data on the very first launch. |
| `CONFIDENCE_THRESHOLD` | `0.80` | Below this, ambiguous amounts must be confirmed by the rider. |

**If a feature needs a key it says so instead of failing:** *AI voice* is the only keyed feature. Without a key the app uses the offline engine and the pill above the mic says **"Offline mode · simple phrases"** (`GET /api/config` shows `"ai": {"audio": false}`). With a wrong key, a used-up free quota or no internet, the app tells the rider in plain words and falls back (typed text → offline rules; voice → browser voice after two failures).

---

## 5. Project layout

```
docker-compose.yml     one-command start (port 3000)
Dockerfile             python:3.12-slim, installs 3 packages
.env.example           placeholder values (optional)
app/
  main.py              FastAPI routes + static hosting
  parser.py            offline multilingual rule parser (core logic)
  llm.py               optional Gemini/Claude understanding (audio + text) with safe fallback
  speak.py             read-back and clarification sentences (en/hi/te)
  stats.py             earnings maths, charts data, spoken answers
  db.py                SQLite layer
  statement.py         income statement + CSV
  demo.py              clearly-labelled sample data
  static/              index.html, style.css, app.js, fx.js (motion), fonts/ (self-hosted, OFL) - no build step, no CDN
tests/                 34 tests: parser phrases in 3 languages, every API behaviour, and the AI path with a mocked Gemini
```

---

## 6. Honest limits of this prototype

* **AI voice sends audio to Google.** With `GEMINI_API_KEY` set, each recording is sent to the Gemini API to be understood. Free-tier keys have rate limits and Google's free-tier terms apply (check them before using real rider data). The app's own storage stays on your server. Leave the key empty to keep everything offline.
* **How the AI path was verified.** The tests exercise the whole AI path against a *mocked* Gemini (request shape, WAV upload, quota fallback, bad-key message, uncertain amounts). A live call needs your key, which is why the **Test AI** button exists: use it once after pasting your key.
* **Without a key, speech recognition comes from the browser.** We use Chrome's built-in Web Speech API. In Chrome it sends audio to Google's speech service, so **it needs internet and Chrome (or another browser that supports it)**. If it is unavailable, the app says so and the typing path works. Spoken replies use the phone's installed voices; **a Telugu voice may be missing on some devices**, in which case the text answer is still shown.
* **Spoken number words are partial.** Digits are the normal path (speech engines return numerals). Number words are supported for common English, Hindi and Telugu forms ("forty", "do sau", "dedh sau", "2 hazaar") but not every regional variant.
* **Reminders fire only while BolKamai is open in the browser** (on-screen banner plus a browser notification if allowed). Background push notifications are not part of this prototype.
* **Payout check uses typed amounts.** Uploading a payout screenshot or PDF is not built.
* **The income statement is HTML to print or save as PDF**, not a generated PDF file.
* **One rider, no login.** Data is stored in this deployment's SQLite file. There are no accounts.
* **No platform or bank integration.** BolKamai does not connect to Swiggy, Zomato, Blinkit, Zepto, Rapido or any payment system. Every figure comes from what the rider says or types.
* **Not a certificate.** The income statement is self-recorded and says so on every page.

## 7. Roadmap (finale)

WhatsApp voice-note input so riders need no install · own on-device Telugu/Hindi speech model so it works without internet · push reminders · payout screenshot reading · per-rider accounts with encrypted storage · bank-ready export formats agreed with lending partners.

## 8. Troubleshooting

| Problem | Fix |
|---|---|
| Port 3000 is busy | Change the left side in `docker-compose.yml`: `"3001:3000"`, then open `localhost:3001`. |
| Mic button says blocked | Allow the microphone for the site in the browser's address-bar settings. On a phone use `https` or `localhost`. |
| "Voice recognition is not available" | Use Google Chrome, or type in the box / tap an example chip. |
| Pill says "Offline mode" though I added a key | The key must be in a file named exactly `.env` next to `docker-compose.yml`, as `GEMINI_API_KEY=...` (no spaces around `=`). Then `docker compose up -d --force-recreate`. |
| **Test AI** says the key was rejected | Create a fresh key at aistudio.google.com/apikey and paste it again. |
| **Test AI** says the free limit was reached | Wait a minute and retry, or set `GEMINI_MODEL` to another Flash model. |
| **Test AI** says "Could not reach Google's AI service" | The message ends with the real reason in brackets, e.g. `[ConnectError: ... name resolution]` (DNS / VPN / firewall / college Wi-Fi). Check from inside the container: `docker compose exec bolkamai python -c "import httpx;print(httpx.get('https://generativelanguage.googleapis.com/').status_code)"`. Any number (even 404) means Google is reachable; an error means the network blocks it. |
| **Test AI** says the AI "took too long" | Google was reached but the model was slow. Tap Test AI again, or set `GEMINI_MODEL=gemini-2.5-flash`. |
| The spoken reply is silent in Telugu or Hindi | The device has no voice for that language. The answer still shows as text. Install the language voice in the OS settings. |
| Dashboard is empty | Set `AUTO_SEED_DEMO=true` and `docker compose down -v`, or tap **Load sample data**. |
| Times are off by hours | Set `TZ_OFFSET_MINUTES` (India = 330). |

## 9. Tests

`python -m pytest -q` runs 41 tests covering the brief's example sentences, Hinglish, Hindi and Telugu scripts, number words, the low-confidence "₹40 or ₹140" flow, shifts with clock time, question answering in three languages, edit/delete, payout reconciliation, reminders, income-statement labelling and sample-data handling, plus the AI path (WAV upload, Hinglish and Telugu replies, uncertain amounts, quota fallback, bad key, the key never appearing in any response) against a mocked Gemini.

## License

MIT, see `LICENSE`. Written by Team Audrix during the hackathon. Fonts in `app/static/fonts/` (Bricolage Grotesque, Plus Jakarta Sans, Noto Sans Devanagari, Noto Sans Telugu) are under the SIL Open Font License 1.1, see `app/static/fonts/LICENSES.txt`.
