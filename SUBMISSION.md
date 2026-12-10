# Takmeel Assist - MLH / Devpost submission (paste-ready)

**Live demo (click this): https://hafeee44-lab.github.io/bolo/**

Dashboard: https://hafeee44-lab.github.io/bolo/dashboard.html

## Name
Takmeel Assist

## Tagline
Phone chalao, bas bol ke - an Urdu voice agent that operates your phone and protects you from scams.

## Inspiration
Millions of people in Pakistan, especially elderly parents and people who can't read English, own smartphones but only use them to take calls. Menus are English, typing is hard, and SMS scams (fake prize money, fake bank or wallet alerts, "send your OTP") target exactly these users. We wanted an assistant that doesn't just chat, but actually does the task and warns you when something is fishy.

## What it does
You speak Urdu or Roman Urdu to a giant mic orb. Takmeel Assist understands in one Gemini call and acts on the phone:
- Fast intents: alarm, timer, call, WhatsApp with pre-filled Urdu text, SMS, YouTube, open app, battery, volume, brightness.
- Agent loop for anything else: it sees the screen, picks one action per step, at most 15 steps.
- Scam Shield: "Ye kya likha hai?" reads any screen or SMS aloud in Urdu and flags fake BISP/Ehsaas prizes, OTP/CNIC requests and fake JazzCash/bank alerts, with advice.
- "AI's eyes" dashboard: live timeline of what the AI sees and taps.
- Safety: banking/payment apps blocked at the ADB layer, spoken "Haan" before every send or call, step limit.
- Contact memory: "Ammi" becomes "Mom Jaan".

## How we built it
Phone opens a PWA at localhost:8000 through `adb reverse`. A FastAPI server on the laptop sends the audio straight to Gemini (google-genai), which returns a JSON intent. Python executes it over ADB. Replies are spoken in Urdu with gTTS. For the agent path we take a screenshot plus the uiautomator element list, draw numbered boxes (set-of-marks), and Gemini picks one numbered element per step. Every step streams over WebSocket to the dashboard.

## Challenges we ran into
- Urdu text can't be typed through `adb input text`. We pre-fill messages through wa.me links instead.
- Android phones often lack Urdu TTS, so speech is generated on the server with gTTS.
- Reliable taps: asking a model for pixel coordinates is flaky. Set-of-marks numbering fixed it.
- Flaky venue internet, so we kept the pipeline to one Gemini call per command and prepared a typed fallback.

## Accomplishments that we're proud of
- A voice agent that really operates a real phone, end to end, in Urdu.
- Scam Shield that turns a scary English SMS into plain Urdu advice.
- Safety enforced in code, not just in the prompt.
- A dashboard that makes the AI's reasoning visible to everyone in the room.

## What we learned
Grounding the model with numbered visual marks beats raw coordinates. Safety belongs in the execution layer. Voice UX for elderly users needs huge targets, short Urdu replies and explicit confirmations.

## What's next
Native Android app with an AccessibilityService (no laptop), offline Whisper plus a local LLM, Punjabi/Pashto/Sindhi/Saraiki, family-helper alerts when Takmeel Assist is stuck, and community scam-number reporting.

## Built with
Python, FastAPI, Uvicorn, WebSockets, Gemini API (google-genai), ADB, uiautomator, scrcpy, gTTS, Pillow, HTML/CSS/vanilla JS (PWA), MediaRecorder API.

---

## 5 slides

1. **Problem** - Smartphone in hand, locked out by English, complexity and scams. *Speaker: "Meri nani ke paas smartphone hai, lekin woh sirf call utha sakti hain, aur scam SMS se darti hain."*
2. **Solution** - Takmeel Assist: speak in Urdu, the phone does it. *Speaker: "Chatbots talk. Takmeel Assist acts."*
3. **How it works** - Phone PWA, FastAPI, Gemini, ADB, back to the phone; dashboard via WebSocket. *Speaker: "Gemini sees and decides, Python acts, ADB is the cable."*
4. **Safety + Scam Shield** - Blocked banking apps, Haan confirmation, step limit, scam detection. *Speaker: "It reads a fake BISP SMS and says: yeh scam hai, OTP mat dena."*
5. **Roadmap** - On-device app, offline mode, regional languages, family helper, scam reporting. *Speaker: "Next: Takmeel Assist on every phone, in every language of Pakistan."*

## 2-minute demo script

| Time | Say | What happens |
|---|---|---|
| 0:00 | "Meri nani ke paas smartphone hai, lekin woh sirf call utha sakti hain." | Hook |
| 0:15 | "Kal subah 6 baje alarm lagao" | Alarm set in about 1 s, Urdu reply spoken |
| 0:30 | "Ali ko WhatsApp karo ke main late hoon" then "Haan" | Chat opens with text pre-filled, Takmeel Assist asks "Bhej doon?", sends after Haan |
| 1:00 | (fake BISP SMS on screen) "Ye kya likha hai?" | Reads in Urdu, flags SCAM, advises not to share OTP/CNIC |
| 1:25 | "Settings mein Bluetooth ki settings kholo" | Agent path; point at dashboard: marked screenshots, tap target |
| 1:45 | "JazzCash kholo" | Politely refused, blocked at the ADB layer |
| 1:55 | "Takmeel Assist - phone chalao, bas bol ke." | Close |
