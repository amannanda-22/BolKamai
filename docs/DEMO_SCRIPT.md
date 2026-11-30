# 3-minute demo video script (BolKamai)

Limit is 3:00. Aim for 2:40. Record the phone screen (Chrome) with the mic allowed. Speak in a quiet place.
Before recording: put your free Google AI Studio key in `.env` (see README, "Turn on AI voice") and run `docker compose up --build`. The pill above the mic must say "AI voice on". Open http://localhost:3000, language English, tap "Clear sample data" ONLY if you want an empty start.
Keeping the sample data is fine and makes the charts look full; the app labels it SAMPLE on screen.

| Time | Show on screen | Say (voice-over, simple English) |
|---|---|---|
| 0:00–0:15 | Home screen, then the yellow safety line | "Delivery riders in India work ten hour days but cannot say what they really take home. This is BolKamai. A rider speaks, we do the maths. It is only for when the rider is safely stopped, never while riding." |
| 0:15–0:50 | Tap mic. Say it your own way, in a mix: **"Aaj maine paanch sau kamaye, sau ka petrol dala, aur bees minute wait karna pada."** Waveform moves, mic stops by itself, card appears, audio reads it back | "No fixed phrases. Say it the way you talk, in Hindi, English or a mix. AI turns it into an earning of 500, fuel 100, 20 minutes waiting, and reads it back. Nothing is saved yet." |
| 0:50–1:10 | Tap Edit, change 180 to 185, tap Confirm. Net earnings number changes | "The rider can fix anything, then taps Confirm. Only now it is saved. Net earnings and hourly earning update." |
| 1:10–1:40 | Switch language to हिन्दी. Ask **"आज कितना कमाया?"** or say an entry. Show the Hindi read-back / answer | "Same thing in Hindi. The screen, the confirmation and the spoken reply all stay in the rider's language. Telugu is in beta and more Indian languages are planned next." |
| 1:40–2:05 | Tap the dashed chip **"Demo: unclear mic (petrol forty)"**. Show the "₹40 or ₹140?" question and the two buttons | "This simulates a noisy microphone. When the app is not sure, it never guesses money. It asks: was it forty or one forty? Confirm stays locked until the rider picks." (Say "simulated" out loud.) |
| 2:05–2:25 | Say **"Aaj kitna kamaya?"**. Answer appears and is spoken. Scroll the dashboard: net, per hour, target bar, expense chart, platform chart | "Riders can ask questions by voice and hear the answer. The dashboard shows net, real earning per hour, expenses by type, and which platform pays better." |
| 2:25–2:45 | Scroll to Payout check: enter 900, Compare. Then Income statement: tap View | "A weekly payout check compares the platform payout with the rider's own records, without any platform access. And a self-recorded income statement, clearly marked not an official certificate, can support a loan application." |
| 2:45–2:58 | Back to the home screen | "BolKamai: speak, confirm, know your real earnings. Built by Team Audrix." |

Tips
* If the mic mis-hears on camera, use the example chips: they run the exact same code path.
* AI voice sends the recording to Google's Gemini. Say so if asked. Without a key the app still works offline with simpler phrases. Tap the pill above the mic to switch between AI voice and browser voice.
* Do a dry run first and tap **Test AI** at the bottom of the page. If it is green, the take will work. A free key can hit its per-minute limit if you retry many times quickly.
* Do not claim integrations with Swiggy/Zomato, bank access, or live users. Say "prototype".
* Upload as Public or Unlisted, paste the link into the submission form.
