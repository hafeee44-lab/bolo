"""Bolo brain: one Gemini call turns Urdu speech/text into an intent + reply."""
import json
import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from dotenv import load_dotenv
from google import genai
from google.genai import types

ROOT = Path(__file__).parent
load_dotenv(ROOT / ".env")

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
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
    return f"""You are Bolo, a warm, respectful Urdu phone assistant for elderly and non-English users in Pakistan (address user as 'aap', use 'ji'). The user speaks Urdu, Roman Urdu, Punjabi-flavoured Urdu, or English.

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


def understand(audio: bytes | None = None, text: str | None = None, mime: str = "audio/webm") -> dict:
    try:
        if audio:
            parts = [types.Part.from_bytes(data=audio, mime_type=mime),
                     "Understand this voice message and answer in the required JSON."]
        else:
            parts = [text or ""]
        resp = client.models.generate_content(
            model=MODEL,
            contents=parts,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                system_instruction=_system_prompt(),
                temperature=0.3,
            ),
        )
        data = json.loads(resp.text)
        if isinstance(data, list):
            data = data[0] if data else {}
        intent = data.get("intent")
        if intent not in INTENTS:
            intent = "chat"
        args = data.get("args")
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
