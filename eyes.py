"""Takmeel Assist eyes: screen reading (Scam Shield) and the set-of-marks phone agent loop."""
import json
import os
import re
import sys
import time
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

import phone

load_dotenv(Path(__file__).parent / ".env")
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

SORRY_READ = "معاف کیجیے، اسکرین نہیں پڑھ سکا"
SORRY_TASK = "معاف کیجیے، یہ کام مکمل نہیں ہو سکا"
SORRY_BLOCKED = "معاف کیجیے، میں بینک یا پیسوں کی ایپس نہیں کھول سکتا۔ یہ آپ کی حفاظت کے لیے ہے۔"


def _emit(emit, type_, detail, image=None, step=None):
    """Never let a dashboard failure break the loop."""
    try:
        if emit:
            emit(type_, detail, image=image, step=step)
    except Exception:
        pass


def _parse_json(text: str) -> dict:
    t = (text or "").strip()
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t, flags=re.S).strip()
    try:
        data = json.loads(t)
    except Exception:
        m = re.search(r"\{.*\}", t, flags=re.S)
        if not m:
            raise
        data = json.loads(m.group(0))
    if isinstance(data, list):
        data = data[0] if data else {}
    if not isinstance(data, dict):
        raise ValueError("not a JSON object")
    return data


def _gemini_json(system: str, parts: list) -> dict:
    import brain  # shared client + model fallback chain (free-tier quota is per model)
    resp = brain.generate(
        parts,
        types.GenerateContentConfig(
            response_mime_type="application/json",
            system_instruction=system,
            temperature=0.2,
            thinking_config=types.ThinkingConfig(thinking_level=os.getenv("EYES_THINKING", "minimal")),
        ),
    )
    return _parse_json(resp.text)


# ---------------------------------------------------------------- read_screen
READ_SYSTEM = """You are Takmeel Assist, reading a phone screen aloud for an elderly Pakistani user who cannot read English.
Look at the screenshot and return JSON with exactly these keys:
{"summary_ur": Urdu-script plain summary, at most 35 words, of what the screen/message says (translate any English),
 "summary_roman": the same summary in Roman Urdu,
 "risk": "safe" | "suspicious" | "scam",
 "reason_ur": one Urdu sentence explaining why (for safe, a short calm sentence),
 "advice_ur": one short Urdu instruction, e.g. "یہ نمبر بلاک کر دیں، اپنا شناختی کارڈ نمبر یا کوڈ کسی کو نہ بتائیں"}

Scam heuristics (Pakistan-specific):
- Fake BISP / Benazir Income Support / Ehsaas prize or payment messages, "aap ka inaam nikla hai", lottery, prize, lucky draw.
- Any request for CNIC, OTP, PIN, verification code, or passwords.
- Fake JazzCash / Easypaisa / bank "account blocked" or "verify now" alerts.
- Links to unknown sites or shorteners such as bit.ly.
- Urgency combined with a payment demand.
- Unknown numbers claiming to be army, FIA, PTA, police or courier officers.
- Fake job offers that ask for a fee.
Use "scam" when clearly matching these, "suspicious" when partly matching or unsure.
Normal bills, news, chats, settings and ordinary apps are "safe".
A home screen, app drawer, app icons or a list of apps is ALWAYS "safe" (judge only message/web content, never the apps installed).
If nothing meaningful is on screen, briefly describe the screen with risk "safe".
If a message or notification is visible, focus the summary on what that message says.
Output Urdu in Urdu script; keep it simple and warm. Output JSON only."""


def read_screen(emit) -> dict:
    try:
        _emit(emit, "think", "Screen dekh raha hoon…")
        jpeg = phone.screenshot_jpeg(width=720)
        _emit(emit, "screen", "Screen", image=phone.screenshot_jpeg(width=480))
        data = None
        for attempt in range(2):
            try:
                data = _gemini_json(
                    READ_SYSTEM,
                    [types.Part.from_bytes(data=jpeg, mime_type="image/jpeg"),
                     "Read this screen for the user."],
                )
                break
            except Exception:
                if attempt == 1:
                    raise
        risk = str(data.get("risk", "safe")).lower().strip()
        if risk not in ("safe", "suspicious", "scam"):
            risk = "safe"
        result = {
            "summary_ur": str(data.get("summary_ur", "") or ""),
            "summary_roman": str(data.get("summary_roman", "") or ""),
            "risk": risk,
            "reason_ur": str(data.get("reason_ur", "") or ""),
            "advice_ur": str(data.get("advice_ur", "") or ""),
        }
        if risk != "safe":
            _emit(emit, "scam" if risk == "scam" else "think",
                  result["reason_ur"] or result["summary_roman"])
        _emit(emit, "done", result["summary_roman"] or result["summary_ur"])
        return result
    except Exception as e:
        _emit(emit, "error", str(e))
        return {"summary_ur": SORRY_READ, "summary_roman": "", "risk": "safe",
                "reason_ur": "", "advice_ur": ""}


# ---------------------------------------------------------------- run_agent
AGENT_SYSTEM = """You control an Android phone for an elderly Urdu-speaking user. Each turn you get a screenshot with numbered boxes and the matching element list. Take exactly ONE action toward the goal. Prefer tapping numbered elements.
Never open or interact with banking/payment/wallet apps (JazzCash, Easypaisa, bank apps, etc.).
Before any irreversible action (sending a message, placing a call, deleting, posting, purchasing) use action "confirm" instead of tapping; "index" is the element you would tap and "summary_ur" is the Urdu question to ask the user, e.g. "کیا میں یہ پیغام بھیج دوں؟".
When the goal is achieved use "done" with a short Urdu "summary_ur". If the goal is impossible, use "done" with an Urdu apology.
If the screen looks like the home screen and the goal needs an app, use "open_app" first.
Return JSON only:
{"thought": short English reasoning,
 "thought_roman": short Roman Urdu version for the audience,
 "action": "tap"|"type"|"swipe"|"key"|"open_app"|"wait"|"confirm"|"done",
 "index": int (tap/confirm),
 "text": string (type; ASCII Roman letters only),
 "direction": "up"|"down"|"left"|"right" (swipe),
 "key": "back"|"home"|"enter" (key),
 "app": string (open_app),
 "summary_ur": Urdu string (done/confirm)}"""


def _trunc(s, n=40):
    s = (s or "").replace("\n", " ").replace('"', "'")
    return s[:n]


def _elements_text(els) -> str:
    if not els:
        return "(no elements detected)"
    lines = []
    for i, e in enumerate(els):
        line = f'[{i}] text="{_trunc(e.get("text"))}" desc="{_trunc(e.get("desc"))}" id={_trunc(e.get("id"))}'
        if e.get("clickable"):
            line += " clickable"
        lines.append(line)
    return "\n".join(lines)


def _screen_size(els):
    w = max([e["bounds"][2] for e in els], default=0)
    h = max([e["bounds"][3] for e in els], default=0)
    if w < 300 or h < 600:
        return 1080, 2400
    return w, h


def _label(e):
    return _trunc(e.get("text") or e.get("desc") or e.get("id") or "?", 30)


def run_agent(goal: str, emit, max_steps: int = 15) -> dict:
    history: list[str] = []
    n = 0
    last_sig, repeat = None, 0

    for n in range(1, max_steps + 1):
        # --- observe
        try:
            els = phone.ui_elements()
            img = phone.screenshot_jpeg(width=720, marks=els)
            _emit(emit, "screen", f"Step {n}: {len(els)} cheezein nazar aayi",
                  image=phone.screenshot_jpeg(width=480, marks=els), step=n)
        except Exception as e:
            _emit(emit, "error", f"Phone se rabta nahi: {e}", step=n)
            return {"ok": False, "summary_ur": SORRY_TASK, "steps": n,
                    "needs_confirm": False, "confirm_text_ur": None, "on_yes": None}

        prompt = (f"GOAL: {goal}\n\nRecent history:\n"
                  + ("\n".join(history[-6:]) or "(none)")
                  + f"\n\nElements:\n{_elements_text(els)}\n\nChoose ONE action.")
        parts = [types.Part.from_bytes(data=img, mime_type="image/jpeg"), prompt]

        # --- decide (retry once on parse/API error, then treat as wait)
        act = None
        for attempt in range(2):
            try:
                act = _gemini_json(AGENT_SYSTEM, parts)
                break
            except Exception as e:
                if attempt == 1:
                    _emit(emit, "error", f"Model jawab samajh nahi aaya: {e}", step=n)
        if act is None:
            act = {"action": "wait", "thought": "model error, waiting", "thought_roman": "Zara intezar…"}

        action = str(act.get("action", "wait")).lower().strip()
        thought = act.get("thought_roman") or act.get("thought") or ""
        _emit(emit, "think", thought, step=n)

        # --- repeat guard
        sig = (action, act.get("index"), act.get("text"), act.get("direction"), act.get("key"),
               act.get("app"), tuple(_label(e) for e in els[:8]))
        repeat = repeat + 1 if sig == last_sig else 1
        last_sig = sig
        if repeat >= 3 and action not in ("done", "confirm"):
            try:
                phone.key("back")
            except Exception:
                pass
            history.append(f"step {n}: repeated {action} 3 times with no change; pressed back, try a different approach")
            _emit(emit, "think", "Same cheez baar baar ho rahi hai, wapas ja raha hoon", step=n)
            last_sig, repeat = None, 0
            time.sleep(1.2)
            continue

        note = f"step {n}: {action}"
        try:
            if action == "tap" or action == "confirm":
                idx = act.get("index")
                if not isinstance(idx, int) or isinstance(idx, bool) or not (0 <= idx < len(els)):
                    if action == "confirm":
                        # model wants confirmation but gave no valid element: ask anyway, no tap target
                        idx = None
                    else:
                        history.append(f"step {n}: invalid index {idx}, choose from the list")
                        time.sleep(1.2)
                        continue
                if action == "confirm":
                    q = act.get("summary_ur") or "کیا میں یہ کام کر دوں؟"
                    if idx is None:
                        history.append(f"step {n}: confirm needs a valid element index")
                        time.sleep(1.0)
                        continue
                    x, y = els[idx]["x"], els[idx]["y"]
                    label = _label(els[idx])
                    _emit(emit, "confirm", f"Pooch raha hoon: #{idx} '{label}'", step=n)
                    return {"ok": True, "summary_ur": q, "steps": n, "needs_confirm": True,
                            "confirm_text_ur": q, "on_yes": _make_on_yes(emit, x, y, n)}
                x, y = els[idx]["x"], els[idx]["y"]
                label = _label(els[idx])
                _emit(emit, "action", f"Tap #{idx} '{label}'", step=n)
                try:
                    _emit(emit, "screen", f"Step {n}: yahan tap",
                          image=phone.screenshot_jpeg(width=480, marks=None, dot=(x, y)), step=n)
                except Exception:
                    pass
                phone.tap(x, y)
                note += f" #{idx} '{label}'"

            elif action == "type":
                text = str(act.get("text", ""))
                _emit(emit, "action", f"Type: {text}", step=n)
                phone.type_text(text)
                note += f" '{text}'"

            elif action == "swipe":
                d = str(act.get("direction", "up")).lower()
                W, H = _screen_size(els)
                cx, cy = W // 2, H // 2
                if d == "up":
                    pts = (cx, int(H * 0.7), cx, int(H * 0.3))
                elif d == "down":
                    pts = (cx, int(H * 0.3), cx, int(H * 0.7))
                elif d == "left":
                    pts = (int(W * 0.8), cy, int(W * 0.2), cy)
                else:
                    pts = (int(W * 0.2), cy, int(W * 0.8), cy)
                _emit(emit, "action", f"Swipe {d}", step=n)
                phone.swipe(*pts, 350)
                note += f" {d}"

            elif action == "key":
                k = str(act.get("key", "back")).lower()
                if k not in ("back", "home", "enter"):
                    k = "back"
                _emit(emit, "action", f"Key {k}", step=n)
                phone.key(k)
                note += f" {k}"

            elif action == "open_app":
                app = str(act.get("app", "")).strip()
                _emit(emit, "action", f"App kholta hoon: {app}", step=n)
                try:
                    phone.open_app(app)
                    note += f" {app}"
                except phone.Blocked:
                    _emit(emit, "error", f"Blocked app: {app}", step=n)
                    return {"ok": False, "summary_ur": SORRY_BLOCKED, "steps": n,
                            "needs_confirm": False, "confirm_text_ur": None, "on_yes": None}
                except ValueError:
                    note += f" '{app}' -> app not found"
                    history.append(note)
                    time.sleep(1.2)
                    continue

            elif action == "wait":
                time.sleep(1.5)

            elif action == "done":
                summary = act.get("summary_ur") or "ہو گیا"
                _emit(emit, "done", act.get("thought_roman") or act.get("thought") or "Kaam mukammal", step=n)
                return {"ok": True, "summary_ur": summary, "steps": n,
                        "needs_confirm": False, "confirm_text_ur": None, "on_yes": None}

            else:
                note += " (unknown action)"
        except Exception as e:
            note += f" FAILED: {e}"
            _emit(emit, "error", f"Action fail: {e}", step=n)

        history.append(f"{note} | thought: {_trunc(act.get('thought'), 80)}")
        time.sleep(1.2)

    _emit(emit, "error", f"{max_steps} qadam poore")
    return {"ok": False, "summary_ur": SORRY_TASK, "steps": max_steps,
            "needs_confirm": False, "confirm_text_ur": None, "on_yes": None}


def _make_on_yes(emit, x, y, n):
    def on_yes():
        phone.tap(x, y)
        time.sleep(1)
        _emit(emit, "action", "Confirmed tap", step=n)
        _emit(emit, "done", "Ho gaya", step=n)
        return "ہو گیا"
    return on_yes


if __name__ == "__main__":
    def _print_emit(type_, detail, image=None, step=None):
        print(f"[{type_}]{'' if step is None else f' #{step}'} {detail}"
              + (f" (image {len(image)} bytes)" if image else ""))

    args = sys.argv[1:]
    if args and args[0] == "read":
        print(json.dumps(read_screen(_print_emit), ensure_ascii=False, indent=2))
    elif args and args[0] == "agent" and len(args) > 1:
        r = run_agent(" ".join(args[1:]), _print_emit)
        if r.get("needs_confirm"):
            print("CONFIRM:", r["confirm_text_ur"])
            if input("yes? ").strip().lower().startswith("y"):
                print(r["on_yes"]())
        else:
            print(json.dumps({k: v for k, v in r.items() if k != "on_yes"}, ensure_ascii=False, indent=2))
    else:
        print("usage: python eyes.py read | python eyes.py agent <goal>")
