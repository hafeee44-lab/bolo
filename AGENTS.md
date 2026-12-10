# AGENTS.md: handoff notes for any AI coding agent picking up Takmeel Assist

Read this first, then `CONTRACT.md` (the API + file-ownership contract) and `README.md` (pitch + demo).

## What this is
**Takmeel Assist** ("Phone chalao, bas bol ke"): an Urdu / Roman-Urdu voice agent that operates an Android phone over ADB
for elderly and non-English users in Pakistan. Built at HACK DAY UET Taxila 2026 (solo builder, ~2 h, submit on MLH by 12:00).

Flow: phone Chrome PWA (`http://localhost:8000` via `adb reverse`) → FastAPI `server.py` on the laptop →
Gemini (`brain.py`: audio/text → JSON intent; `eyes.py`: screenshot → Urdu summary / scam verdict / agent steps)
→ `phone.py` runs ADB → phone acts. `WS /events` streams every step to `static/dashboard.html` ("AI's eyes").

## Files
| File | Role |
|---|---|
| `phone.py` | All ADB: primitives, `ui_elements()`, `screenshot_jpeg(marks, dot)`, fast-path recipes, `BLOCKED_PACKAGES` / `phone.Blocked` |
| `brain.py` | `understand(audio, text)` → `{transcript, intent, args, reply_ur, reply_roman}`; contact memory |
| `eyes.py` | `read_screen(emit)` (Scam Shield) and `run_agent(goal, emit)` (numbered-element agent loop, ≤15 steps) |
| `server.py` | Routes `/text /listen /confirm /status /activity /memory /tts /events`, pending-action confirm gate |
| `static/app.html` | Phone UI (orb mic, confirm sheet, shortcuts, activity, safety) |
| `static/dashboard.html` | Judges' screen: live marked screenshots + timeline |
| `data/memory.json` | People nicknames → names/numbers, facts (demo data) |
| `run.ps1` | Finds adb, sets `adb reverse`, starts server (`-Mirror` also opens scrcpy) |

## Environment (Windows laptop)
- Python 3.12 at `%LOCALAPPDATA%\Programs\Python\Python312`, venv in `.venv` (`.venv\Scripts\python.exe`).
- adb + scrcpy from `winget install Genymobile.scrcpy` (adb lives in `%LOCALAPPDATA%\Microsoft\WinGet\Packages\Genymobile.scrcpy*\...`;
  `phone.py` and `run.ps1` find it automatically).
- `.env` holds `GEMINI_API_KEY` and `GEMINI_MODEL` (default `gemini-2.5-flash`). **Never print, log or commit it.**
- Deps: `requirements.txt` (`.venv\Scripts\python.exe -m pip install -r requirements.txt`).
- Venue Wi-Fi corrupts HTTPS. Use the phone hotspot / USB tethering if pip or Gemini fail with SSL errors.

## Run
```powershell
.\run.ps1          # or .\run.ps1 -Mirror
```
Phone: Chrome → `http://localhost:8000` → ⋮ → Add to Home screen ("Takmeel Assist"). Dashboard: `http://localhost:8000/dashboard`.
Mic only works over `localhost` (secure origin), so always use `adb reverse`, never the laptop IP.

## Rules that must not be broken
1. **Confirm before send / call / delete / post.** Only `POST /confirm {"yes": true}` may run the pending action.
2. **Banking/payment apps are blocked in `phone.py`** (`is_blocked`, `phone.Blocked`). Don't route around it.
3. Agent loop hard limit: 15 steps.
4. `adb shell input text` is ASCII-only. Urdu messages go through the `wa.me/<num>?text=` prefill.
5. Demo uses test contacts only (Ali, etc.). Never message real people while testing.

## Status / next steps (update this section when you stop)
- [x] Tools installed, phone authorized, `adb reverse tcp:8000 tcp:8000`
- [x] All modules written by parallel agents (see CONTRACT.md ownership)
- [ ] `pip install -r requirements.txt` (blocked on flaky Wi-Fi at time of writing)
- [ ] On-device smoke test: alarm → WhatsApp+confirm → Scam Shield → agent (brightness) → JazzCash refusal
- [ ] Record backup demo video
- [ ] Push to GitHub, submit on MLH (`SUBMISSION.md`)

## Cut rule
If something isn't working 10 min after its budget, cut it. Priority: fast path + confirm → phone UI + voice →
Scam Shield → dashboard → agent → extra tabs.
