"""Takmeel Assist hands: everything that touches the Android phone goes through ADB here."""
import glob
import io
import os
import re
import shutil
import subprocess
import time
import urllib.parse
import xml.etree.ElementTree as ET

# Apps Takmeel Assist must never open (enforced here, not only in the AI prompt).
BLOCKED_PACKAGES = {
    "com.techlogix.mobilinkcustomer",  # JazzCash
    "pk.com.telenor.phoenix",          # Easypaisa
    "com.hbl.android.hblmobilebanking",
    "com.ubl.digital",
    "com.mcb.mcblive",
    "com.meezanbank.meezanbankingapp",
    "com.alfalah.alfa",
    "com.bankislami.digital",
    "com.sadapay.app",
    "com.nayapay.app",
}
BLOCKED_WORDS = ("jazzcash", "easypaisa", "bank", "sadapay", "nayapay", "wallet", "pay")

APPS = {  # spoken name -> package
    "whatsapp": "com.whatsapp",
    "youtube": "com.google.android.youtube",
    "camera": "android.media.action.STILL_IMAGE_CAMERA",  # intent action, handled in open_app
    "settings": "com.android.settings",
    "chrome": "com.android.chrome",
    "maps": "com.google.android.apps.maps",
    "gallery": "com.google.android.apps.photos",
    "photos": "com.google.android.apps.photos",
    "messages": "com.google.android.apps.messaging",
    "phone": "com.google.android.dialer",
    "contacts": "com.google.android.contacts",
    "clock": "com.google.android.deskclock",
    "calculator": "com.google.android.calculator",
    "play store": "com.android.vending",
    "facebook": "com.facebook.katana",
}


try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))
except Exception:
    pass

# Device-specific packages (this Infinix has two clocks and both WhatsApps). Override in .env.
CLOCK_PKG = os.getenv("CLOCK_PKG", "com.google.android.deskclock")
WHATSAPP_PKG = os.getenv("WHATSAPP_PKG", "com.whatsapp")
APPS["whatsapp"] = WHATSAPP_PKG


class Blocked(Exception):
    pass


def _find_adb() -> str:
    p = shutil.which("adb")
    if p:
        return p
    pats = [
        os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WinGet\Packages\Genymobile.scrcpy*\**\adb.exe"),
        os.path.expandvars(r"%LOCALAPPDATA%\Android\Sdk\platform-tools\adb.exe"),
    ]
    for pat in pats:
        hits = glob.glob(pat, recursive=True)
        if hits:
            return hits[0]
    return "adb"


ADB = _find_adb()


def adb(*args, timeout=20, binary=False):
    r = subprocess.run([ADB, *args], capture_output=True, timeout=timeout)
    if binary:
        return r.stdout
    return (r.stdout or b"").decode("utf-8", "replace").strip()


def sh(cmd: str, timeout=20) -> str:
    return adb("shell", cmd, timeout=timeout)


def connected() -> bool:
    try:
        out = adb("devices")
        return any(l.endswith("\tdevice") for l in out.splitlines())
    except Exception:
        return False


# ---------------- primitives ----------------
def tap(x: int, y: int):
    _frame["img"] = None  # screen will change
    sh(f"input tap {int(x)} {int(y)}")


def swipe(x1, y1, x2, y2, ms=300):
    sh(f"input swipe {int(x1)} {int(y1)} {int(x2)} {int(y2)} {int(ms)}")


KEYS = {"back": 4, "home": 3, "enter": 66, "recent": 187, "recents": 187, "delete": 67,
        "volume_up": 24, "volume_down": 25, "power": 26, "search": 84}


def key(name: str):
    sh(f"input keyevent {KEYS.get(name.lower(), name)}")


def type_text(text: str):
    """ASCII only (adb limitation). Urdu script is dropped."""
    t = text.encode("ascii", "ignore").decode()
    t = t.replace("\\", "\\\\").replace('"', '\\"').replace("'", "\\'")
    for ch in "()&|;<>*~`$!?#":
        t = t.replace(ch, "\\" + ch)
    t = t.replace(" ", "%s")
    sh(f'input text "{t}"')


def is_blocked(pkg_or_name: str) -> bool:
    s = (pkg_or_name or "").lower()
    return s in BLOCKED_PACKAGES or any(w in s for w in BLOCKED_WORDS)


def open_app(name_or_pkg: str) -> str:
    if is_blocked(name_or_pkg):
        raise Blocked(name_or_pkg)
    pkg = APPS.get(name_or_pkg.lower().strip(), name_or_pkg.strip())
    if pkg.startswith("android."):  # intent action
        sh(f"am start -a {pkg}")
        return pkg
    if "." not in pkg:  # unknown spoken name: search installed packages
        pkgs = sh("pm list packages").replace("package:", "").split()
        match = [p for p in pkgs if pkg.lower().replace(" ", "") in p.lower()]
        if not match:
            raise ValueError(f"app not found: {name_or_pkg}")
        pkg = sorted(match, key=len)[0]
        if is_blocked(pkg):
            raise Blocked(pkg)
    sh(f"monkey -p {pkg} -c android.intent.category.LAUNCHER 1")
    return pkg


def screenshot() -> bytes:
    return adb("exec-out", "screencap", "-p", binary=True, timeout=20)


_frame = {"t": 0.0, "img": None}


def screen_image(max_age=1.5):
    """PIL image of the screen via raw screencap (~4x faster than PNG). Reuses a very recent frame."""
    from PIL import Image
    if _frame["img"] is not None and time.time() - _frame["t"] < max_age:
        return _frame["img"].copy()
    raw = adb("exec-out", "screencap", binary=True, timeout=20)
    img = None
    try:
        import struct
        w, h = struct.unpack_from("<II", raw, 0)
        hdr = len(raw) - w * h * 4
        if 8 <= hdr <= 32 and 0 < w < 5000 and 0 < h < 5000:
            img = Image.frombuffer("RGBA", (w, h), raw[hdr:hdr + w * h * 4], "raw", "RGBA", 0, 1).convert("RGB")
    except Exception:
        img = None
    if img is None:  # fallback: PNG
        img = Image.open(io.BytesIO(screenshot())).convert("RGB")
    _frame.update(t=time.time(), img=img)
    return img.copy()


def screenshot_jpeg(width=480, marks=None, dot=None) -> bytes:
    """Downscaled JPEG; optionally draws numbered boxes (marks) and a red tap dot."""
    from PIL import ImageDraw
    img = screen_image()
    W, H = img.size
    if marks or dot:
        from PIL import ImageFont
        try:
            font = ImageFont.load_default(size=28)
        except Exception:
            font = ImageFont.load_default()
        d = ImageDraw.Draw(img)
        for i, e in enumerate(marks or []):
            x1, y1, x2, y2 = e["bounds"]
            d.rectangle([x1, y1, x2, y2], outline=(244, 185, 66), width=4)
            d.rectangle([x1, y1, x1 + 48, y1 + 36], fill=(11, 110, 79))
            d.text((x1 + 6, y1 + 3), str(i), fill=(255, 255, 255), font=font)
        if dot:
            x, y = dot
            d.ellipse([x - 28, y - 28, x + 28, y + 28], outline=(230, 30, 30), width=8)
    scale = width / W
    img = img.resize((width, int(H * scale)))
    out = io.BytesIO()
    img.save(out, "JPEG", quality=70)
    return out.getvalue()


_BOUNDS = re.compile(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]")


def ui_elements() -> list[dict]:
    sh("uiautomator dump /sdcard/takmeel_ui.xml", timeout=25)
    xml = sh("cat /sdcard/takmeel_ui.xml")
    xml = xml[xml.find("<"):] if "<" in xml else ""
    out = []
    try:
        root = ET.fromstring(xml)
    except ET.ParseError:
        return out
    for n in root.iter("node"):
        text = n.get("text", "")
        desc = n.get("content-desc", "")
        rid = n.get("resource-id", "")
        clickable = n.get("clickable") == "true"
        m = _BOUNDS.match(n.get("bounds", ""))
        if not m:
            continue
        x1, y1, x2, y2 = map(int, m.groups())
        if x2 - x1 < 8 or y2 - y1 < 8:
            continue
        if not (text or desc or clickable):
            continue
        out.append({"text": text, "desc": desc, "id": rid.split("/")[-1], "clickable": clickable,
                    "bounds": [x1, y1, x2, y2], "x": (x1 + x2) // 2, "y": (y1 + y2) // 2})
    # de-duplicate identical boxes, keep at most 60
    seen, uniq = set(), []
    for e in out:
        k = tuple(e["bounds"])
        if k in seen:
            continue
        seen.add(k)
        uniq.append(e)
    return uniq[:60]


def find(label: str = "", rid: str = ""):
    for e in ui_elements():
        if rid and e["id"] == rid:
            return e
        if label and (label.lower() in e["text"].lower() or label.lower() in e["desc"].lower()):
            return e
    return None


def tap_text(label: str) -> bool:
    e = find(label)
    if e:
        tap(e["x"], e["y"])
        return True
    return False


def lookup_contact(name: str) -> str | None:
    """Find a phone number in the phone's own contacts by display name."""
    out = sh("content query --uri content://com.android.contacts/data/phones --projection display_name:data1")
    best = None
    for line in out.splitlines():
        m = re.search(r"display_name=(.*?), data1=(.*)$", line)
        if not m:
            continue
        dn, num = m.group(1).strip(), m.group(2).strip()
        if dn.lower() == name.lower():
            return num
        if name.lower() in dn.lower() and best is None:
            best = num
    return best


# ---------------- fast-path recipes ----------------
def call(number: str):
    num = re.sub(r"[^\d+]", "", number)
    sh(f"am start -a android.intent.action.CALL -d tel:{num}")


def dial(number: str):
    num = re.sub(r"[^\d+]", "", number)
    sh(f"am start -a android.intent.action.DIAL -d tel:{num}")


def set_alarm(hour: int, minute: int = 0, label: str = "Takmeel Assist"):
    lab = re.sub(r"[^A-Za-z0-9 ]", "", label or "Takmeel Assist").replace(" ", "\\ ") or "Takmeel Assist"
    sh("am start -a android.intent.action.SET_ALARM"
       f" --ei android.intent.extra.alarm.HOUR {int(hour)}"
       f" --ei android.intent.extra.alarm.MINUTES {int(minute)}"
       f" --es android.intent.extra.alarm.MESSAGE {lab}"
       f" --ez android.intent.extra.alarm.SKIP_UI true {CLOCK_PKG}")


def set_timer(seconds: int):
    sh("am start -a android.intent.action.SET_TIMER"
       f" --ei android.intent.extra.alarm.LENGTH {int(seconds)}"
       f" --ez android.intent.extra.alarm.SKIP_UI true {CLOCK_PKG}")


def whatsapp(number: str, message: str):
    """Opens the chat with the message pre-typed (Unicode-safe). Does NOT send."""
    num = re.sub(r"[^\d]", "", number)
    if num.startswith("0"):
        num = "92" + num[1:]
    url = f"https://wa.me/{num}?text={urllib.parse.quote(message)}"
    sh(f"am start -a android.intent.action.VIEW -d '{url}' {WHATSAPP_PKG}")


def whatsapp_send() -> bool:
    for _ in range(4):
        e = find(rid="send") or find(label="Send")
        if e:
            tap(e["x"], e["y"])
            return True
        time.sleep(0.8)
    return False


def sms(number: str, message: str):
    num = re.sub(r"[^\d+]", "", number)
    sh(f"am start -a android.intent.action.SENDTO -d 'smsto:{num}' --es sms_body '{message}'")


def youtube(query: str):
    q = query.replace("'", "")
    sh(f"am start -a android.intent.action.SEARCH -p com.google.android.youtube --es query '{q}'")


def battery() -> int:
    m = re.search(r"level:\s*(\d+)", sh("dumpsys battery"))
    return int(m.group(1)) if m else -1


def torch(on: bool = True):
    # No universal adb torch command; open quick settings so the user/agent can tap it.
    sh("cmd statusbar expand-settings")


def volume(direction: str = "up", steps: int = 3):
    for _ in range(steps):
        key("volume_up" if direction == "up" else "volume_down")


def brightness(level: int):
    sh("settings put system screen_brightness_mode 0")
    sh(f"settings put system screen_brightness {max(1, min(255, int(level)))}")


if __name__ == "__main__":
    print("adb:", ADB)
    print("connected:", connected())
    print("battery:", battery())
