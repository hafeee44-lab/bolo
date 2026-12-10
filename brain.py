"""Takmeel Assist brain: one Gemini call turns Urdu speech/text into an intent + reply."""
import json
import os
import re
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from dotenv import load_dotenv
from google import genai
from google.genai import types

ROOT = Path(__file__).parent
load_dotenv(ROOT / ".env")

def _make_client():
    # Hard timeout + few retries: on flaky venue Wi-Fi we'd rather fail fast and fall back.
    try:
        opts = types.HttpOptions(timeout=int(os.getenv("GEMINI_TIMEOUT_MS", "20000")),
                                 retry_options=types.HttpRetryOptions(attempts=2))
    except Exception:
        opts = types.HttpOptions(timeout=int(os.getenv("GEMINI_TIMEOUT_MS", "20000")))
    return genai.Client(api_key=os.environ["GEMINI_API_KEY"], http_options=opts)


client = _make_client()
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash")
# Free tier = ~20 requests/day PER MODEL, so fall through a chain of models on quota errors.
MODELS = [m.strip() for m in os.getenv(
    "GEMINI_MODELS",
    f"{MODEL},gemini-3.5-flash-lite,gemini-3.1-flash-lite,gemini-2.5-flash-lite,gemini-3.7-flash,gemini-2.5-pro",
).split(",") if m.strip()]
_exhausted: dict[str, float] = {}  # model -> time it hit quota


def generate(contents, config):
    """generate_content with automatic fallback to the next model on 429 / 404."""
    last = None
    for m in MODELS:
        if time.time() - _exhausted.get(m, 0) < 3600:
            continue
        try:
            resp = client.models.generate_content(model=m, contents=contents, config=config)
            print(f"[gemini] {m} ok")
            return resp
        except Exception as e:
            s = str(e)
            if "RESOURCE_EXHAUSTED" in s or "429" in s or "NOT_FOUND" in s or "404" in s:
                print(f"[gemini] {m} unavailable ({s[:40]}...), trying next model")
                _exhausted[m] = time.time()
                last = e
                continue
            raise
    raise last or RuntimeError("all Gemini models exhausted")
MEMORY_FILE = ROOT / "data" / "memory.json"

INTENTS = {"call", "alarm", "timer", "whatsapp", "sms", "youtube", "open_app", "battery",
           "volume", "brightness", "read_screen", "agent", "chat", "blocked"}
ERROR_REPLY_UR = "معاف کیجیے، دوبارہ بولیں"


# ---------------- memory ----------------
def load_memory() -> dict:
    try:
        return json.loads(MEMORY_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {"people": [], "facts": []}


def resolve_contact(name: str):
    """Find a person by nick or name (case-insensitive, partial ok, e.g. 'ammi jaan' -> Ammi)."""
    q = (name or "").strip().lower()
    if not q:
        return None
    people = load_memory().get("people", [])
    for p in people:  # exact
        if q in (p["nick"].lower(), p["name"].lower()):
            return {"nick": p["nick"], "name": p["name"], "number": p["number"]}
    for p in people:  # partial either way
        for key in (p["nick"].lower(), p["name"].lower()):
            if key in q or q in key:
                return {"nick": p["nick"], "name": p["name"], "number": p["number"]}
    for p in people:  # any word of the query matches nick
        if p["nick"].lower() in q.split():
            return {"nick": p["nick"], "name": p["name"], "number": p["number"]}
    return None


# ---------------- prompt ----------------
def _system_prompt() -> str:
    mem = load_memory()
    people = "\n".join(f'- {p["nick"]} ({p["name"]}, {p["relation"]})' for p in mem.get("people", []))
    facts = "\n".join(f"- {f}" for f in mem.get("facts", []))
    now = datetime.now(ZoneInfo("Asia/Karachi")).strftime("%A %Y-%m-%d %H:%M")
    return f"""You are Takmeel Assist, a warm, respectful Urdu phone assistant for elderly and non-English users in Pakistan (address user as 'aap', use 'ji'). The user speaks Urdu, Roman Urdu, Punjabi-flavoured Urdu, or English.

Current date/time (Asia/Karachi): {now}. Use it to resolve "kal subah 6 baje" -> hour 6 (24h clock), "shaam 5 baje" -> 17, etc.

People the user knows (use the nick as the contact arg):
{people}

Facts about the user:
{facts}

Pick exactly ONE intent and fill args:
- call {{"contact": "Ammi"}}
- alarm {{"hour": 6, "minute": 0, "label": "..."}} (24h)
- timer {{"seconds": 300}}
- whatsapp {{"contact": "Ali", "message": "main late hoon"}}
- sms {{"contact": "...", "message": "..."}}
- youtube {{"query": "naat"}}
- open_app {{"app": "whatsapp"}}
- battery {{}}
- volume {{"direction": "up" or "down"}}
- brightness {{"level": 0-100}}
- read_screen {{}}  (for "ye kya likha hai", "ye message theek hai", "parh ke sunao", "fraud to nahi")
- agent {{"goal": "..."}}  (any phone task not covered above; write goal as a clear English instruction)
- chat {{}}  (just talk / answer)
- blocked {{}}  (banking, payment, JazzCash, Easypaisa, bank, OTP, PIN requests: refuse politely)

Rules:
- reply_ur: Urdu script, short (max 15 words), friendly. reply_roman: the same in Roman Urdu.
- For WhatsApp/SMS keep the user's own wording in "message" (Roman Urdu or Urdu is fine).
- For blocked, reply_ur must politely refuse and say it is for their safety.
- transcript: exactly what the user said (for audio, transcribe it).

Return ONLY JSON with keys: transcript, intent, args, reply_ur, reply_roman."""


# ---------------- instant local rules (no network) ----------------
def _r(transcript, intent, args, ur, roman):
    return {"transcript": transcript, "intent": intent, "args": args,
            "reply_ur": ur, "reply_roman": roman, "source": "rules"}


_URDU_NUM = {"ek": 1, "do": 2, "teen": 3, "char": 4, "chaar": 4, "panch": 5, "paanch": 5, "chay": 6,
             "chhe": 6, "che": 6, "saat": 7, "aath": 8, "aat": 8, "nau": 9, "das": 10, "gyarah": 11, "barah": 12}


def quick_rules(text: str):
    """Deterministic parser for the common demo commands. Returns None if unsure."""
    t = " " + re.sub(r"[^\w\s:]", " ", (text or "").lower()) + " "
    t = re.sub(r"\s+", " ", t)
    if not t.strip():
        return None
    if re.search(r"jazz ?cash|easy ?paisa|\bbank\b|\botp\b|\bpin\b|sada ?pay|naya ?pay|\bwallet\b", t):
        return _r(text, "blocked", {}, "معاف کیجیے، آپ کی حفاظت کے لیے میں بینک اور پیسوں والی ایپس نہیں کھولتا",
                  "Maazrat, aap ki hifazat ke liye main bank aur paison wali apps nahi kholta")
    if re.search(r"kya likha|message theek|message thik|theek hai\b.*\?|parh|padh|fraud|scam|dhoka|kya keh raha", t) \
            or re.search(r"\b(ye|yeh|is)\b.*\b(message|sms|msg)\b", t):
        return _r(text, "read_screen", {}, "جی، میں اسکرین پڑھ رہا ہوں", "Ji, main screen parh raha hoon")
    m = re.search(r"\b(settings?|whatsapp|youtube|chrome|camera|gallery|maps)\s+(mein|me|main|men|par|pe)\b", t)
    if m:  # "Settings mein ... karo" = multi-step task -> agent (the showcase path)
        return _r(text, "agent", {"goal": f"In the {m.group(1).replace('setting ', 'settings ')} app: {text}"},
                  "جی، میں خود کر کے دکھاتا ہوں", "Ji, main khud kar ke dikhata hoon")
    if "battery" in t or "charge" in t:
        return _r(text, "battery", {}, "", "")
    if "alarm" in t:
        m = re.search(r"\b(\d{1,2})(?::(\d{2}))?\b", t)
        hour = int(m.group(1)) if m else None
        minute = int(m.group(2)) if m and m.group(2) else 0
        if hour is None:
            for w, n in _URDU_NUM.items():
                if f" {w} baje" in t:
                    hour = n
                    break
        if hour is None:
            return None
        if re.search(r"shaam|sham|raat|dopahar|dopehar|evening|night", t) and hour < 12:
            hour += 12
        label = "Takmeel Assist"
        return _r(text, "alarm", {"hour": hour, "minute": minute, "label": label},
                  f"جی، {hour % 12 or 12}:{minute:02d} بجے کا الارم لگا دیا", f"Ji, {hour % 12 or 12}:{minute:02d} baje ka alarm laga diya")
    m = re.search(r"^\s*(.+?) ko (?:whatsapp|whats app|message|msg|bolo|batao|kaho|likho)(?: karo| kar do| kardo)?(?: ke| k| ki| kay| that)? (.+?)\s*$", t)
    if m and len(m.group(2).split()) >= 1:
        who, msg = m.group(1).strip(), m.group(2).strip()
        return _r(text, "whatsapp", {"contact": who.title(), "message": msg},
                  "جی، پیغام تیار ہے", "Ji, paigham tayyar hai")
    m = re.search(r"^\s*(.+?) ko (?:call|phone|fone|kaal)", t)
    if m:
        who = m.group(1).strip()
        return _r(text, "call", {"contact": who.title()}, "جی، کال ملانے سے پہلے پوچھوں گا", "Ji, call milane se pehle poochunga")
    if "youtube" in t or "naat" in t or "gaana" in t or "video" in t:
        q = re.sub(r"\b(youtube|pe|par|per|chalao|chala do|lagao|laga do|kholo|play|karo|sunao)\b", " ", t)
        q = re.sub(r"\s+", " ", q).strip() or "naat"
        return _r(text, "youtube", {"query": q}, "جی، یوٹیوب پر چلا رہا ہوں", "Ji, YouTube par chala raha hoon")
    if re.search(r"brightness|roshni|roshani", t):
        level = 15 if re.search(r"kam|low|dim", t) else 90
        return _r(text, "brightness", {"level": level}, "جی، روشنی ٹھیک کر دی", "Ji, roshni theek kar di")
    if re.search(r"awaz|awaaz|volume|aawaz", t):
        d = "down" if re.search(r"kam|low|dheemi|dhimi", t) else "up"
        return _r(text, "volume", {"direction": d}, "جی، آواز ٹھیک کر دی", "Ji, awaz theek kar di")
    m = re.search(r"\b(whatsapp|youtube|settings|setting|camera|chrome|maps|gallery|photos|clock|calculator|contacts|facebook)\b.*\b(kholo|khol do|open|chalao)\b", t)
    if m:
        app = m.group(1).replace("setting", "settings").replace("settingss", "settings")
        return _r(text, "open_app", {"app": app}, "جی، کھول رہا ہوں", f"Ji, {app} khol raha hoon")
    return None


def understand(audio: bytes | None = None, text: str | None = None, mime: str = "audio/webm") -> dict:
    if text and not audio and os.getenv("QUICK_RULES", "1") == "1":
        quick = quick_rules(text)
        if quick:
            return quick
    try:
        if audio:
            parts = [types.Part.from_bytes(data=audio, mime_type=mime),
                     "Understand this voice message and answer in the required JSON."]
        else:
            parts = [text or ""]
        resp = generate(
            parts,
            types.GenerateContentConfig(
                response_mime_type="application/json",
                system_instruction=_system_prompt(),
                temperature=0.3,
                thinking_config=types.ThinkingConfig(thinking_level=os.getenv("THINKING", "minimal")),
            ),
        )
        data = json.loads(resp.text)
        if isinstance(data, list):
            data = data[0] if data else {}
        intent = data.get("intent")
        args = data.get("args")
        if isinstance(intent, dict):  # some lite models nest it: {"intent": {"name": ..., "args": ...}}
            args = args or intent.get("args")
            intent = intent.get("name") or intent.get("intent") or intent.get("type")
        if isinstance(intent, list):
            intent = intent[0] if intent else "chat"
        intent = str(intent or "chat").strip().lower()
        if intent not in INTENTS:
            intent = "chat"
        return {
            "transcript": data.get("transcript") or text or "",
            "intent": intent,
            "args": args if isinstance(args, dict) else {},
            "reply_ur": data.get("reply_ur") or "",
            "reply_roman": data.get("reply_roman") or "",
        }
    except Exception as e:
        return {"transcript": text or "", "intent": "chat", "args": {},
                "reply_ur": ERROR_REPLY_UR, "reply_roman": "Maazrat, dobara boliye",
                "error": str(e)}


if __name__ == "__main__":
    for s in ["Ammi ko call karo",
              "kal subah 6 baje alarm laga do",
              "Ali ko whatsapp karo ke main late hoon",
              "mera easypaisa kholo",
              "ye message theek hai ya fraud hai, parh ke sunao"]:
        print(s, "->", json.dumps(understand(text=s), ensure_ascii=False, indent=2))
