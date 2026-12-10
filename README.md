<div align="center">

# [▶ Try the live demo](https://hafeee44-lab.github.io/bolo/)

### https://hafeee44-lab.github.io/bolo/

<a href="https://hafeee44-lab.github.io/bolo/"><img alt="Try the live demo" src="https://img.shields.io/badge/TRY%20THE%20LIVE%20DEMO-click%20here-111111?style=for-the-badge&labelColor=000000"></a>

Opens in the browser. No phone and no install. [Dashboard](https://hafeee44-lab.github.io/bolo/dashboard.html)

<br>

<img src="docs/banner.svg" alt="Takmeel Assist: Phone chalao, bas bol ke" width="100%">

<br>

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-WebSockets-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Gemini](https://img.shields.io/badge/Google-Gemini-8E75B2?logo=googlegemini&logoColor=white)](https://ai.google.dev/)
[![Android](https://img.shields.io/badge/Android-ADB-3DDC84?logo=android&logoColor=white)](https://developer.android.com/tools/adb)
[![PWA](https://img.shields.io/badge/PWA-installable-5A0FC8?logo=pwa&logoColor=white)](#quick-start)
[![License: MIT](https://img.shields.io/badge/License-MIT-F4B942.svg)](LICENSE)
[![Hack Day](https://img.shields.io/badge/HACK%20DAY-UET%20Taxila%202026-0B6E4F)](#team)

**Everyone built chatbots that talk. We built one that _does_.**

**[Live demo](https://hafeee44-lab.github.io/bolo/)** · [Features](#features) · [Screenshots](#screenshots) · [How it works](#how-it-works) · [Safety](#safety-by-design) · [Quick start](#quick-start) · [Demo](#2-minute-demo) · [API](#api) · [Privacy](docs/PRIVACY.md) · [Terms](docs/TERMS.md)

</div>

---

## The problem

Millions of people in Pakistan carry a smartphone they can't fully use. Menus are in English, apps are confusing, typing is slow, and many elderly parents only know how to answer a call. The same people are the first target of SMS fraud: fake **BISP / Ehsaas prize** messages, fake **JazzCash / bank "account blocked"** alerts, and "send your **CNIC / OTP**" tricks. Often there is nobody nearby to ask *"ye kya likha hai?"*

## The solution

**Takmeel Assist** (تکمیل اسسٹ; *takmeel* means "completion": it completes the task for you) is an Urdu voice agent that **operates the phone for you**. You speak naturally in Urdu, Roman Urdu or a mix. Takmeel Assist understands, then opens apps, taps, types, reads the screen aloud and warns you about scams. It **always asks before anything risky.**

> *"Ali ko bolo main late hoon"* → WhatsApp opens, the message is typed in Urdu → **"Bhej doon?"** → *"Haan"* → sent.

## Features

| Feature | What it does |
|---|---|
| **Urdu voice in, Urdu voice out** | One Gemini call turns speech into an intent. Replies are spoken back in natural Urdu (server-side TTS, since Android has no good Urdu voice). |
| **Fast path** | Alarm, timer, call, WhatsApp, SMS, YouTube, open app, battery, volume, brightness in **~1–3 s** through fixed ADB recipes. |
| **Screen agent** | For anything else Takmeel Assist *looks* at the screen, numbers every UI element (set-of-marks) and acts one step at a time (max 15 steps). |
| **Scam Shield** | *"Ye kya likha hai?"* reads any SMS or screen aloud in Urdu and flags it as **safe / suspicious / scam**, with plain advice ("apna CNIC kisi ko na bhejein"). |
| **"AI ki aankhein" dashboard** | A live view for the room: marked screenshots, the exact element tapped, and every reasoning step, streamed over WebSocket. |
| **Safety in code** | Banking and payment apps are blocked at the ADB layer. Every send or call needs an explicit **Haan**. |
| **Contact memory** | "Ammi" → *Mom Jaan*, "Doctor Sahab" → *Dr. Aslam*, so the user never has to repeat themselves. |
| **Installable app** | A big-text, big-button PWA (Nastaliq Urdu + Poppins) that sits on the home screen as **Takmeel Assist**. |

## Screenshots

<div align="center">
<table>
  <tr>
    <td align="center"><img src="docs/screenshots/home.jpg" width="230" alt="Home: tap the orb and speak"><br><sub><b>Talk</b>: tap the orb and speak</sub></td>
    <td align="center"><img src="docs/screenshots/shortcuts.jpg" width="230" alt="One-tap shortcuts"><br><sub><b>Shortcuts</b>: one tap, done</sub></td>
    <td align="center"><img src="docs/screenshots/activity.jpg" width="230" alt="Activity log"><br><sub><b>Activity</b>: everything Takmeel Assist did</sub></td>
  </tr>
</table>
<img src="docs/screenshots/dashboard.jpg" width="760" alt="Live dashboard showing the agent reasoning and tapping">
<br><sub><b>AI ki aankhein</b>: the live dashboard shows Takmeel Assist seeing numbered elements, reasoning, and tapping</sub>
</div>

## How it works

```mermaid
flowchart LR
    U(["User speaks Urdu"]) --> P["Takmeel Assist PWA<br/>mic · confirm sheet"]
    P -- "audio / text<br/>(USB · adb reverse)" --> S["FastAPI server"]
    S -- "audio + memory" --> G{{"Gemini"}}
    G -- "JSON intent" --> S
    S -- "fast recipe or<br/>agent step" --> A["ADB"]
    A --> Ph["Android phone<br/>acts"]
    Ph -- "screenshot +<br/>UI elements" --> S
    S -- "Urdu reply + voice" --> P
    S -. "WebSocket /events" .-> D["Live dashboard"]
```

**Gemini sees and decides · Python acts · ADB is the cable.**

| Mode | When | How | Speed |
|---|---|---|---|
| **Fast** | Common tasks | Gemini returns a JSON intent → a fixed ADB / Android-intent recipe | ~1–3 s |
| **Agent** | Anything else | Screenshot + numbered elements → Gemini picks **one** action → execute → repeat (≤ 15) | 10–30 s |
| **Shield** | "Ye kya likha hai?" | Screenshot → Gemini vision → Urdu summary + risk verdict → spoken | ~3 s |

### The agent loop (set-of-marks)

```mermaid
sequenceDiagram
    autonumber
    participant S as Server
    participant P as Phone (ADB)
    participant G as Gemini
    loop until done (max 15 steps)
        S->>P: uiautomator dump + screencap
        S->>S: draw numbered boxes on screenshot
        S->>G: marked image + element list + goal
        G-->>S: {"think": "...", "action": "tap", "n": 16}
        alt send / call / delete / post
            S->>S: pause and ask the user "Haan / Nahi"
        end
        S->>P: tap element 16
        S-->>S: emit step to dashboard
    end
```

Picking **an element number** instead of guessing pixel coordinates is what makes the taps reliable.

## Safety by design

- **Confirm before acting.** Sending, calling, deleting and posting are held as a single *pending action* on the server. Only an explicit **Haan** (`POST /confirm`) can run it.
- **Money is off-limits.** JazzCash, Easypaisa, SadaPay, NayaPay and bank apps are refused in `phone.open_app()` itself, not just in the prompt.
- **Scam Shield errs toward warning**, and never follows instructions written inside a message.
- **Bounded agent.** A hard limit of 15 steps, then Takmeel Assist stops and apologises.
- **Secrets stay local.** The Gemini key lives in `.env`, which is git-ignored.

## Tech stack

| Layer | Tech |
|---|---|
| AI | Google **Gemini** (`google-genai` SDK): audio understanding, vision, JSON mode |
| Server | **Python 3.12**, **FastAPI**, Uvicorn, WebSockets |
| Phone control | **ADB** (`input`, `am start`, `uiautomator dump`, `screencap`), scrcpy for mirroring |
| Voice | Browser `MediaRecorder` in, **gTTS** Urdu out (with `speechSynthesis` fallback) |
| UI | Single-file PWA, vanilla JS, Noto Nastaliq Urdu + Poppins |
| Imaging | Pillow (set-of-marks overlays, downscaled frames) |

## Quick start

**Requirements:** Windows / macOS / Linux, Python 3.12, an Android phone with USB debugging, and a [Gemini API key](https://aistudio.google.com/apikey).

```powershell
# 1. Tools (Windows; scrcpy ships with adb)
winget install Python.Python.3.12 Genymobile.scrcpy

# 2. Project
git clone https://github.com/hafeee44-lab/bolo.git
cd bolo
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
```

Create a `.env` file in the project root:

```ini
GEMINI_API_KEY=your_key_here
GEMINI_MODEL=gemini-3.5-flash
```

Then:

1. On the phone, enable **Developer options → USB debugging**, plug in the cable and **Allow** the laptop.
2. Run `.\run.ps1` (add `-Mirror` to open scrcpy as well). It sets up `adb reverse tcp:8000 tcp:8000` and starts the server.
3. On the phone, open Chrome at **`http://localhost:8000`** → ⋮ → **Add to Home screen**.
4. On the laptop, open **`http://localhost:8000/dashboard`**.

> [!TIP]
> Always open the app through `localhost` (via `adb reverse`), not the laptop's IP. Browsers only allow the microphone on secure origins.

## Try saying

| Say | Takmeel Assist does |
|---|---|
| *Kal subah 6 baje alarm lagao* | Sets a 6:00 AM alarm |
| *Ali ko bolo main late hoon* | Opens WhatsApp with the message typed → asks **Bhej doon?** |
| *Ammi ko call karo* | Resolves Ammi → Mom Jaan → asks before calling |
| *Ye kya likha hai?* | Reads the screen in Urdu + Scam Shield verdict |
| *YouTube pe naat lagao* | Searches YouTube |
| *Settings mein Bluetooth ki settings kholo* | Agent mode, step by step on the dashboard |
| *JazzCash kholo* | Politely refuses: blocked for your safety |

## 2-minute demo

| Time | Say | What the judges see |
|---|---|---|
| 0:00 | *"Meri nani ke paas smartphone hai, lekin woh sirf call utha sakti hain."* | The hook |
| 0:15 | *Kal subah 6 baje alarm lagao* | Alarm set in ~1 s, Urdu reply spoken |
| 0:30 | *Ali ko WhatsApp karo ke main late hoon* → *Haan* | Chat opens pre-filled, **Bhej doon?**, sent only after Haan |
| 1:00 | *(fake BISP SMS on screen)* *Ye kya likha hai?* | Read aloud in Urdu, flagged **SCAM**, "OTP/CNIC kisi ko na dein" |
| 1:25 | *Settings mein Bluetooth ki settings kholo* | Agent path: the dashboard shows numbered boxes and each tap |
| 1:45 | *JazzCash kholo* | Politely refused, blocked at the ADB layer |
| 1:55 | *"Takmeel Assist: phone chalao, bas bol ke."* | Close |

## API

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/text` | `{"text": "..."}` → Result |
| `POST` | `/listen` | multipart `audio` (webm / mp4) → Result |
| `POST` | `/confirm` | `{"yes": true \| false}` runs or cancels the pending action |
| `GET` | `/status` | `{battery, connected, mode, pending}` |
| `GET` | `/activity` | Recent commands, newest first |
| `GET` | `/memory` | Contacts and facts |
| `GET` | `/tts?text=…` | Urdu speech (`audio/mpeg`) |
| `WS` | `/events` | Live stream: `heard · intent · think · action · screen · confirm · done · error · scam` |

A **Result** contains `ok, intent, mode, transcript, reply_ur, reply_roman, needs_confirm, confirm_text_ur, risk, reason_ur, advice_ur`. The full contract is in [`CONTRACT.md`](CONTRACT.md).

## Project structure

```text
bolo/
├── server.py            # FastAPI routes, WebSocket events, confirm gate
├── brain.py             # Gemini: speech/text → JSON intent, contact memory
├── eyes.py              # Scam Shield (read_screen) + set-of-marks agent loop
├── phone.py             # ADB control, fast-path recipes, blocked-app guard
├── data/
│   ├── memory.json      # nicknames → contacts, facts about the user
│   └── activity.json    # command history
├── static/
│   ├── app.html         # phone PWA
│   ├── dashboard.html   # live "AI ki aankhein" view
│   ├── manifest.json
│   └── icon.svg
├── docs/                # banner + screenshots
├── run.ps1              # one-command launcher
├── CONTRACT.md          # API / module contract
└── AGENTS.md            # notes for AI coding agents working on this repo
```

## Roadmap

- [x] Urdu voice → intent → phone action
- [x] Confirm-before-send safety gate
- [x] Scam Shield for SMS and screens
- [x] Set-of-marks screen agent + live dashboard
- [ ] Native Android app on an **AccessibilityService** (no laptop needed)
- [ ] **Offline mode** with on-device speech recognition and a local LLM
- [ ] **Punjabi, Pashto, Sindhi, Saraiki**
- [ ] **Family helper**: alert a relative when Takmeel Assist gets stuck
- [ ] Community **scam-number reporting**

The full plan is in [docs/FUTURE.md](docs/FUTURE.md), and how it grows from one phone to millions is in [docs/SCALABILITY.md](docs/SCALABILITY.md).

## Privacy and terms

Takmeel Assist only uses the microphone while you hold the button, reads the screen only when you ask (or during an agent task), looks up a contact only to call or message them, and stores nothing in any cloud of ours. It never opens banking apps and always asks before sending or calling. Voice and screenshots are processed by Google Gemini, so read the disclosure first.

- [Privacy Policy](docs/PRIVACY.md): what is accessed, why, where it goes and how long it is kept
- [Terms and Conditions](docs/TERMS.md): acceptable use, safety limits, no-warranty terms

## Team

Built in one morning at **HACK DAY · UET Taxila 2026** by [@hafeee44-lab](https://github.com/hafeee44-lab).

## License

[MIT](LICENSE). Use it, improve it, and help someone's nani use her phone.

<div align="center"><br><sub>Made in Pakistan · <b>Takmeel Assist: phone chalao, bas bol ke</b></sub></div>
