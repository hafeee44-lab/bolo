"""Takmeel Assist server: FastAPI glue between the UI, the brain, the phone and the eyes."""
import asyncio
import base64
import json
import re
import threading
import time
from datetime import datetime
from pathlib import Path

import uvicorn
from fastapi import FastAPI, File, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

import brain
import phone

ROOT = Path(__file__).parent
STATIC = ROOT / "static"
DATA = ROOT / "data"
ACTIVITY_FILE = DATA / "activity.json"

app = FastAPI(title="Takmeel Assist")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@app.middleware("http")
async def _no_cache(request, call_next):
    """The installed phone app must always get the latest UI (no stale cached HTML/JS)."""
    resp = await call_next(request)
    p = request.url.path
    if p in ("/", "/dashboard", "/manifest.json") or p.startswith("/static/"):
        resp.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    return resp
if STATIC.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC)), name="static")

# ---------------- event bus ----------------
clients: set[WebSocket] = set()
loop: asyncio.AbstractEventLoop | None = None


@app.on_event("startup")
async def _startup():
    global loop
    loop = asyncio.get_running_loop()


async def _broadcast(msg: dict):
    dead = []
    for ws in list(clients):
        try:
            await ws.send_json(msg)
        except Exception:
            dead.append(ws)
    for ws in dead:
        clients.discard(ws)


def emit(type: str, detail: str = "", image: bytes | None = None, step: int | None = None,
         mode: str | None = None):
    """Thread-safe: push an event to every WebSocket client and print it."""
    msg = {"t": int(time.time() * 1000), "type": type, "detail": detail, "step": step, "mode": mode}
    if image:
        msg["image"] = base64.b64encode(image).decode()
    print(f"[{type}] {detail}" + (f" (step {step})" if step is not None else ""))
    if loop is not None and clients:
        try:
            asyncio.run_coroutine_threadsafe(_broadcast(msg), loop)
        except Exception:
            pass


@app.websocket("/events")
async def events(ws: WebSocket):
    await ws.accept()
    clients.add(ws)
    try:
        while True:
            await ws.receive_text()  # keep-alive; ignore content
    except (WebSocketDisconnect, Exception):
        clients.discard(ws)


# ---------------- state ----------------
pending_action = None  # callable or None
_pending_lock = threading.Lock()
_activity_lock = threading.Lock()


def set_pending(fn):
    global pending_action
    with _pending_lock:
        pending_action = fn


def take_pending():
    global pending_action
    with _pending_lock:
        fn, pending_action = pending_action, None
    return fn


def log_activity(said: str, did: str, ok: bool, mode: str, intent: str):
    row = {"t": datetime.now().isoformat(timespec="seconds"), "said": said, "did": did,
           "ok": ok, "mode": mode, "intent": intent}
    with _activity_lock:
        try:
            rows = json.loads(ACTIVITY_FILE.read_text(encoding="utf-8"))
        except Exception:
            rows = []
        rows.insert(0, row)
        ACTIVITY_FILE.write_text(json.dumps(rows[:200], ensure_ascii=False, indent=1), encoding="utf-8")


def make_result(**kw) -> dict:
    r = {"ok": True, "intent": "chat", "mode": "chat", "transcript": "", "reply_ur": "",
         "reply_roman": "", "needs_confirm": False, "confirm_text_ur": None,
         "risk": None, "reason_ur": None, "advice_ur": None}
    r.update(kw)
    return r


def _looks_like_number(s: str) -> bool:
    return bool(re.fullmatch(r"\+?[\d\s\-]{7,}", (s or "").strip()))


def _phone_lookup(*names):
    for n in names:
        if not n:
            continue
        try:
            num = phone.lookup_contact(n)
        except Exception:
            num = None
        if num:
            return num
    return None


def _contact_number(name: str):
    if _looks_like_number(name):
        return name.strip(), name.strip()
    c = brain.resolve_contact(name)
    if c:  # nickname from memory (Ammi -> Mom Jaan): prefer the phone's real saved number
        return _phone_lookup(c.get("name"), c.get("nick")) or c["number"], c["nick"]
    num = _phone_lookup(name)
    if num:
        return num, name
    return None, name


# ---------------- dispatch ----------------
def handle(u: dict) -> dict:
    intent = u.get("intent", "chat")
    args = u.get("args") or {}
    base = dict(intent=intent, transcript=u.get("transcript", ""),
                reply_ur=u.get("reply_ur", ""), reply_roman=u.get("reply_roman", ""))
    r = make_result(**base)
    set_pending(None)
    emit("heard", r["transcript"])
    emit("intent", f"{intent} {json.dumps(args, ensure_ascii=False)}", mode=None)
    if u.get("error"):
        emit("error", u["error"])
        r.update(ok=False)
    try:
        _dispatch(intent, args, r)
    except Exception as e:
        print("handler error:", repr(e))
        r.update(ok=False, reply_ur="کچھ مسئلہ ہو گیا", reply_roman="Kuch masla ho gaya")
        emit("error", str(e))
    if r["needs_confirm"]:
        emit("confirm", r["reply_roman"] or r["confirm_text_ur"] or "", mode=r["mode"])
    emit("done", r["reply_roman"] or r["reply_ur"], mode=r["mode"])
    log_activity(r["transcript"], r["reply_roman"] or r["reply_ur"], r["ok"], r["mode"], intent)
    return r


def _dispatch(intent: str, args: dict, r: dict):
    mode = "fast"
    if intent in ("call", "sms", "whatsapp"):
        who = args.get("contact", "")
        number, nick = _contact_number(who)
        if not number:
            r.update(ok=False, mode="chat", reply_ur=f"{who} کا نمبر نہیں ملا",
                     reply_roman=f"{who} ka number nahi mila")
            return
        msg = args.get("message", "")
        if intent == "call":
            set_pending(lambda: phone.call(number))
            r.update(mode=mode, needs_confirm=True, confirm_text_ur=f"کیا میں {nick} کو کال کر دوں؟")
        elif intent == "whatsapp":
            emit("action", f"WhatsApp chat khol raha hoon: {nick}", mode=mode)
            phone.whatsapp(number, msg)
            set_pending(phone.whatsapp_send)
            r.update(mode=mode, needs_confirm=True, confirm_text_ur=f"یہ پیغام بھیج دوں؟ «{msg}»")
        else:
            emit("action", f"SMS composer khol raha hoon: {nick}", mode=mode)
            phone.sms(number, msg)
            r.update(mode=mode)
        return

    if intent == "alarm":
        emit("action", "Alarm laga raha hoon", mode=mode)
        phone.set_alarm(int(args.get("hour", 7)), int(args.get("minute", 0)), args.get("label") or "Takmeel Assist")
    elif intent == "timer":
        emit("action", "Timer laga raha hoon", mode=mode)
        phone.set_timer(int(args.get("seconds", 60)))
    elif intent == "youtube":
        emit("action", "YouTube khol raha hoon", mode=mode)
        phone.youtube(args.get("query", ""))
    elif intent == "open_app":
        try:
            phone.open_app(args.get("app", ""))
            emit("action", f"App khol raha hoon: {args.get('app')}", mode=mode)
        except phone.Blocked:
            r.update(mode="blocked", reply_ur="معاف کیجیے، بینک اور پیسوں والی ایپس میں حفاظت کے لیے نہیں کھولتا",
                     reply_roman="Maazrat, bank aur paison wali apps hifazat ke liye nahi kholta")
            return
    elif intent == "battery":
        pct = phone.battery()
        r.update(reply_ur=f"آپ کے فون کی بیٹری {pct} فیصد ہے", reply_roman=f"Aap ke phone ki battery {pct} percent hai")
    elif intent == "volume":
        phone.volume(args.get("direction", "up"), 3)
    elif intent == "brightness":
        level = max(0, min(100, int(args.get("level", 50))))
        phone.brightness(round(level * 255 / 100))
    elif intent == "blocked":
        if not r["reply_ur"]:
            r["reply_ur"] = "معاف کیجیے، بینک اور پیسوں والی ایپس میں حفاظت کے لیے نہیں کھولتا"
            r["reply_roman"] = "Maazrat, bank aur paison wali apps hifazat ke liye nahi kholta"
        r.update(mode="blocked")
        return
    elif intent == "read_screen":
        try:
            import eyes
        except Exception as e:
            _eyes_missing(r, e)
            return
        res = eyes.read_screen(emit)
        risk = res.get("risk") or "safe"
        reply = res.get("summary_ur", "")
        if risk != "safe" and res.get("advice_ur"):
            reply += " " + res["advice_ur"]
        r.update(mode="read", reply_ur=reply, reply_roman=res.get("summary_roman") or r["reply_roman"],
                 risk=risk, reason_ur=res.get("reason_ur"), advice_ur=res.get("advice_ur"))
        if risk == "scam":
            emit("scam", res.get("reason_ur") or "Scam lag raha hai", mode="read")
        return
    elif intent == "agent":
        try:
            import eyes
        except Exception as e:
            _eyes_missing(r, e)
            return
        res = eyes.run_agent(args.get("goal", ""), emit, max_steps=8)  # each step = 1 Gemini request
        r.update(mode="agent", ok=bool(res.get("ok", True)), reply_ur=res.get("summary_ur") or r["reply_ur"],
                 reply_roman=res.get("summary_roman") or "")
        if res.get("needs_confirm") and res.get("on_yes"):
            set_pending(res["on_yes"])
            r.update(needs_confirm=True, confirm_text_ur=res.get("confirm_text_ur"))
        return
    # chat and anything else: reply only
    r.update(mode="chat" if intent == "chat" else mode)


def _eyes_missing(r: dict, e: Exception):
    emit("error", f"eyes unavailable: {e}")
    r.update(ok=False, mode="agent", reply_ur="یہ سہولت ابھی تیار نہیں ہے", reply_roman="Ye sahulat abhi tayyar nahi hai")


# ---------------- endpoints ----------------
@app.post("/text")
def post_text(body: dict):
    return handle(brain.understand(text=(body.get("text") or "").strip()))


@app.post("/listen")
def post_listen(audio: UploadFile = File(...)):
    data = audio.file.read()
    mime = (audio.content_type or "audio/webm").split(";")[0].strip() or "audio/webm"
    emit("think", "Aawaz sun raha hoon...")
    return handle(brain.understand(audio=data, mime=mime))


@app.post("/confirm")
def post_confirm(body: dict):
    fn = take_pending()
    if fn is None:
        return make_result(reply_ur="کوئی کام انتظار میں نہیں", reply_roman="Koi kaam intezar mein nahi")
    if not body.get("yes"):
        emit("done", "Theek hai, nahi bheja")
        return make_result(reply_ur="ٹھیک ہے، نہیں بھیجا", reply_roman="Theek hai, nahi bheja")
    r = make_result(mode="fast", reply_ur="ہو گیا", reply_roman="Ho gaya")
    try:
        out = fn()
        if isinstance(out, str) and out.strip():
            r["reply_ur"] = out
        elif out is False:
            r.update(ok=False, reply_ur="کام مکمل نہیں ہو سکا", reply_roman="Kaam mukammal nahi ho saka")
    except Exception as e:
        r.update(ok=False, reply_ur="کچھ مسئلہ ہو گیا", reply_roman="Kuch masla ho gaya")
        emit("error", str(e))
    emit("done", r["reply_roman"], mode=r["mode"])
    log_activity("(confirm)", r["reply_roman"], r["ok"], r["mode"], "confirm")
    return r


_battery_cache = {"t": 0.0, "v": -1, "conn": False}


@app.get("/status")
def status():
    if time.time() - _battery_cache["t"] > 20:
        try:
            conn = phone.connected()
            _battery_cache["conn"] = conn
            _battery_cache["v"] = phone.battery() if conn else -1
        except Exception:
            _battery_cache.update(v=-1, conn=False)
        _battery_cache["t"] = time.time()
    return {"battery": _battery_cache["v"], "connected": _battery_cache["conn"],
            "mode": "online", "pending": pending_action is not None}


@app.get("/activity")
def get_activity():
    try:
        return json.loads(ACTIVITY_FILE.read_text(encoding="utf-8"))
    except Exception:
        return []


@app.get("/memory")
def get_memory():
    return brain.load_memory()


_tts_cache: dict[str, bytes] = {}


@app.get("/tts")
def tts(text: str):
    try:
        if text not in _tts_cache:
            from io import BytesIO
            from gtts import gTTS
            buf = BytesIO()
            gTTS(text, lang="ur", timeout=6).write_to_fp(buf)
            if len(_tts_cache) >= 50:
                _tts_cache.pop(next(iter(_tts_cache)))
            _tts_cache[text] = buf.getvalue()
        return Response(_tts_cache[text], media_type="audio/mpeg")
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


@app.get("/")
def index():
    return FileResponse(STATIC / "app.html")


@app.get("/dashboard")
def dashboard():
    return FileResponse(STATIC / "dashboard.html")


@app.get("/manifest.json")
def manifest():
    return FileResponse(STATIC / "manifest.json")


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
