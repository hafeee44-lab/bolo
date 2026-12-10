# Takmeel Assist: shared build contract (READ FIRST, every agent)

Takmeel Assist = Urdu voice agent that operates an Android phone over ADB, for elderly / non-English users in Pakistan.
Hackathon, ~90 min left. Several agents build in parallel. **Only edit the files you own.** If you need
something from another file, code against this contract and mention it in your final report.

Project root: `C:\Users\User\Desktop\bolo` (Windows, PowerShell). Python venv: `.venv\Scripts\python.exe`.
Do NOT run pip (the owner handles installs; internet is flaky). Do NOT send commands to the phone (no adb
taps/calls) — the owner tests on the device at the end. You may run `python -m py_compile <file>`.

## File ownership
| Owner | Files |
|---|---|
| (exists, owner only) | `phone.py`, `.env`, `.gitignore`, `CONTRACT.md` |
| Agent A — core | `brain.py`, `server.py`, `data/memory.json`, `data/activity.json` |
| Agent B — phone UI | `static/app.html`, `static/manifest.json`, `static/icon.svg` |
| Agent C — eyes | `eyes.py` |
| Agent D — dashboard | `static/dashboard.html` |
| Agent E — ship | `README.md`, `requirements.txt`, `run.ps1`, `SUBMISSION.md` |

## Environment
`.env`: `GEMINI_API_KEY=...`, `GEMINI_MODEL=gemini-2.5-flash`. Load with `python-dotenv`; client:
`from google import genai; client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])`; model `os.getenv("GEMINI_MODEL","gemini-2.5-flash")`.
Prefer JSON mode: `types.GenerateContentConfig(response_mime_type="application/json", system_instruction=...)`.
Deps: fastapi, uvicorn[standard], google-genai, python-dotenv, python-multipart, gTTS, pillow.

## phone.py (already written — import it, don't edit)
`connected()->bool`, `battery()->int`, `tap(x,y)`, `swipe(x1,y1,x2,y2,ms)`, `key(name)` (back/home/enter/recent/volume_up/volume_down),
`type_text(text)` (ASCII only), `open_app(name_or_pkg)->pkg` (raises `phone.Blocked` for banking/payment apps; accepts spoken names
like "whatsapp","youtube","settings"), `is_blocked(s)->bool`, `screenshot()->png bytes`,
`screenshot_jpeg(width=480, marks=None, dot=None)->jpeg bytes` (marks = list of elements; draws numbered boxes; dot=(x,y) device px red circle),
`ui_elements()->list[{text,desc,id,clickable,bounds:[x1,y1,x2,y2],x,y}]` (≤60), `find(label="",rid="")`, `tap_text(label)->bool`,
recipes: `call(number)`, `dial(number)`, `set_alarm(hour,minute,label)`, `set_timer(seconds)`, `whatsapp(number,message)` (opens chat with text pre-filled, does NOT send),
`whatsapp_send()->bool`, `sms(number,message)`, `youtube(query)`, `volume(direction,steps)`, `brightness(level0_255)`.

## HTTP API (server.py, port 8000)
Every command returns a **Result**:
```json
{"ok": true, "intent": "alarm", "mode": "fast|agent|read|chat|blocked",
 "transcript": "kal subah 6 baje alarm lagao",
 "reply_ur": "صبح 6 بجے کا الارم لگا دیا", "reply_roman": "Subah 6 baje ka alarm laga diya",
 "needs_confirm": false, "confirm_text_ur": null,
 "risk": null, "reason_ur": null, "advice_ur": null}
```
`risk` ∈ `safe|suspicious|scam` only for read_screen results.
- `POST /text` JSON `{"text": "..."}` → Result
- `POST /listen` multipart field `audio` (audio/webm or audio/mp4) → Result
- `POST /confirm` JSON `{"yes": true|false}` → Result (runs or cancels the pending action)
- `GET /status` → `{"battery": 82, "connected": true, "mode": "online", "pending": false}`
- `GET /activity` → list newest first `[{"t": "2026-12-10T10:31:00", "said": "...", "did": "...", "ok": true, "mode": "fast", "intent": "alarm"}]`
- `GET /memory` → contents of `data/memory.json`
- `GET /tts?text=...` → `audio/mpeg` (gTTS lang "ur"); 500 if offline (client falls back to speechSynthesis)
- `GET /` → `static/app.html`; `GET /dashboard` → `static/dashboard.html`; `/static/*` static files; `GET /manifest.json` → static/manifest.json
- `WS /events` → server pushes JSON events to all clients:
```json
{"t": 1765360000000, "type": "heard|intent|think|action|screen|confirm|done|error|scam",
 "detail": "human-readable line (Roman Urdu or English)", "step": 3, "mode": "agent",
 "image": "<base64 jpeg, only on type=screen>"}
```

## Intents (brain.understand)
`brain.understand(audio: bytes|None, text: str|None, mime="audio/webm") -> {"transcript","intent","args","reply_ur","reply_roman"}`
| intent | args |
|---|---|
| call | `{"contact": "Ammi"}` (confirm first) |
| alarm | `{"hour": 6, "minute": 0, "label": "..."}` (24h) |
| timer | `{"seconds": 300}` |
| whatsapp | `{"contact": "Ali", "message": "main late hoon"}` (confirm before send) |
| sms | `{"contact","message"}` (confirm first) |
| youtube | `{"query": "naat"}` |
| open_app | `{"app": "whatsapp"}` |
| battery | `{}` |
| volume | `{"direction": "up|down"}` |
| brightness | `{"level": 0-100}` |
| read_screen | `{}` → eyes.read_screen |
| agent | `{"goal": "..."}` → eyes.run_agent |
| chat | `{}` (just reply) |
| blocked | `{}` (banking/payment request → polite refusal) |

Contacts resolve through `data/memory.json`:
`{"people":[{"nick":"Ammi","name":"Mom Jaan","number":"03001234567","relation":"Walida"}], "facts":["..."]}`.

## eyes.py (Agent C) — called by server.py
`emit(type: str, detail: str, image: bytes|None = None, step: int|None = None)` is passed in by the server (thread-safe; server base64-encodes image).
- `read_screen(emit) -> {"summary_ur","summary_roman","risk","reason_ur","advice_ur"}`
- `run_agent(goal: str, emit, max_steps=15) -> {"ok": bool, "summary_ur": str, "steps": int, "needs_confirm": bool, "confirm_text_ur": str|None, "on_yes": callable|None}`
  If the agent reaches a send/call/delete/post step, it stops and returns `needs_confirm=True` and an `on_yes()` callable
  (performs that one final tap and returns a summary string in Urdu). server.py stores `on_yes` as the pending action.

## Design system (UI agents)
Deep green `#0B6E4F` primary, mint `#E8F5EE` background, gold `#F4B942` accent, white cards radius 20px, soft shadows.
Fonts: Poppins (Latin) + Noto Nastaliq Urdu (Urdu, `dir="rtl"`, line-height ≥ 2). Body 18px, buttons 20px+, touch targets ≥ 56px.
Risk colours: safe `#1E9E5A`, suspicious `#F4B942`, scam `#D93636`.
