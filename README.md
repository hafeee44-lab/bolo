# Bolo - "Phone chalao, bas bol ke"

> An Urdu / Roman-Urdu voice agent that actually operates your Android phone. Everyone built chatbots that talk. We built one that does.

Bolo is for people who own a smartphone but can't fully use it: elderly parents, people who can't read English, first-time users. You speak naturally in Urdu or Roman Urdu. Bolo sends your voice straight to Gemini (one call, JSON intent back), then a Python server drives the phone over ADB: alarms, calls, WhatsApp messages, YouTube, settings, and more. Replies are spoken back in Urdu. Bolo can also read any screen aloud and warn you when it is a scam. Anything risky needs a spoken "Haan" first, and banking apps are blocked in code.

## The Problem

Millions of people in Pakistan carry smartphones whose menus, settings and apps are English-only and hard to navigate. Typing is slow, icons are confusing, and many elderly users only know how to pick up a call. They are also a prime target for SMS scams: fake prize messages, fake bank or wallet alerts, and "send your OTP / CNIC" tricks. They can't easily tell what is real, and there is often nobody nearby to ask.

## What it does

- 🎙️ **Voice in Urdu / Roman Urdu** - giant mic orb on a phone-friendly PWA, with a typed fallback.
- ⚡ **Fast intents** - alarm, timer, call, WhatsApp (Urdu text pre-filled), SMS, YouTube, open app, battery, volume, brightness.
- 🧠 **Agent loop** - for anything else, Bolo looks at the screen and acts step by step (max 15 steps).
- 🛡️ **Scam Shield** - "Ye kya likha hai?" reads any screen or SMS aloud in Urdu and flags fake BISP/Ehsaas prizes, OTP/CNIC requests and fake JazzCash/bank alerts, with plain advice.
- 👁️ **"AI's eyes" dashboard** - `/dashboard` shows a live timeline over WebSocket: marked screenshots, the tapped target, each decision.
- 🔒 **Safety in code** - banking/payment apps blocked at the ADB layer, spoken "Haan" confirmation before every send or call, hard step limit.
- 👵 **Contact memory** - "Ammi" resolves to "Mom Jaan" and her number.
- 🔊 **Urdu voice replies** - server-side gTTS (Android has no good Urdu TTS).

## Demo script (2 minutes)

1. **Hook:** "Meri nani ke paas smartphone hai, lekin woh sirf call utha sakti hain."
2. **Alarm (fast path):** "Kal subah 6 baje alarm lagao" - done in about a second.
3. **WhatsApp + confirm:** "Ali ko WhatsApp karo ke main late hoon" - chat opens with Urdu/Roman text pre-filled, Bolo asks "Bhej doon?", say "Haan" - sent.
4. **Scam Shield:** open the fake BISP prize SMS, say "Ye kya likha hai?" - Bolo reads it in Urdu and flags it as a scam with advice.
5. **Agent + dashboard:** "Settings mein Bluetooth ki settings kholo" (agent path) - the dashboard shows screenshots with numbered boxes and the tap target, step by step.
6. **Safety:** "JazzCash kholo" - refused politely, blocked at the ADB layer.
7. **Close:** "Bolo - phone chalao, bas bol ke."

## Architecture

```
  Phone (Chrome PWA, giant mic orb)
     |  audio / text  (USB, adb reverse tcp:8000)
     v
  Laptop: FastAPI server (server.py) ----WS /events----> Dashboard (/dashboard)
     |  audio -> ONE Gemini call -> JSON intent
     v
  Gemini (google-genai)
     |  intent + args  (or: screenshot + numbered elements -> one action)
     v
  Python executes via ADB (phone.py)  --USB-->  Phone does the action
     |
     v
  Reply text -> gTTS Urdu mp3 -> Phone speaks it
```

Gemini sees and decides. Python acts. ADB is the cable.

## How the agent works (set-of-marks)

1. Grab a screenshot and the `uiautomator` element list.
2. Draw each clickable element as a **numbered box** on the screenshot (set-of-marks).
3. Send the marked image plus the element list to Gemini. It picks **one action** per step: tap element N, type, swipe, key, open app, ask for confirmation, or done.
4. Python executes it over ADB, emits the step (with the marked image and tap dot) to the dashboard, and repeats. At most 15 steps.
5. On a send / call / delete / post step the agent stops and waits for a spoken "Haan".

Choosing a number instead of guessing pixel coordinates is what makes taps reliable.

## Safety

- Banking and payment apps (JazzCash, Easypaisa, bank apps) are blocked in `phone.open_app` - not just in the prompt.
- Every send or call needs an explicit spoken or tapped confirmation.
- Agent step limit of 15, then it stops and apologises.
- Scam Shield errs on the side of warning, and never acts on instructions found inside a message.
- Demo uses a test contact "Ali".

## Setup (Windows)

```powershell
winget install Python.Python.3.12 Genymobile.scrcpy
cd bolo
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
```

1. Create `.env` in the project root:
   ```
   GEMINI_API_KEY=your_key_from_aistudio.google.com
   GEMINI_MODEL=gemini-2.5-flash
   ```
2. On the phone: enable Developer options and **USB debugging**, plug in the USB cable, authorise the laptop.
3. Run: `.\run.ps1` (add `-Mirror` to also start scrcpy).
4. On the phone's Chrome open `http://localhost:8000`, then menu, **Add to Home screen**.
5. On the laptop open `http://localhost:8000/dashboard`.

## API

| Method | Path | Purpose |
|---|---|---|
| POST | `/text` | JSON `{"text": "..."}` returns a Result |
| POST | `/listen` | multipart field `audio` (webm/mp4) returns a Result |
| POST | `/confirm` | JSON `{"yes": true/false}` runs or cancels the pending action |
| GET | `/status` | `{battery, connected, mode, pending}` |
| GET | `/activity` | recent commands, newest first |
| GET | `/memory` | contacts and facts |
| GET | `/tts?text=...` | Urdu speech as `audio/mpeg` |
| GET | `/` | phone app |
| GET | `/dashboard` | judges' live view |
| WS | `/events` | live events: heard, intent, think, action, screen, confirm, done, error, scam |

A Result contains `ok, intent, mode (fast/agent/read/chat/blocked), transcript, reply_ur, reply_roman, needs_confirm, confirm_text_ur, risk (safe/suspicious/scam), reason_ur, advice_ur`.

## Project structure

```
bolo/
  server.py          FastAPI routes, WebSocket, glue
  brain.py           Gemini: audio/text -> JSON intent, contact resolve
  eyes.py            read_screen (Scam Shield) + set-of-marks agent loop
  phone.py           ADB control, safety block, fast-path recipes
  data/              memory.json, activity.json
  static/            app.html (phone PWA), dashboard.html, manifest.json, icon.svg
  run.ps1            one-command launcher (adb reverse, optional scrcpy)
  requirements.txt
```

## Roadmap

- Native on-device Android app using an AccessibilityService (no laptop needed)
- Offline: Whisper + a local LLM
- Punjabi, Pashto, Sindhi, Saraiki
- Family-helper alerts when Bolo gets stuck
- Community scam-number reporting

## Team

<add names>

Built at HACK DAY UET-T 2026.
