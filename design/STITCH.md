# Bolo × Google Stitch: UI redesign pack

How to use:
1. Open **stitch.withgoogle.com**, choose **Mobile**, and paste **Prompt 0 (theme + Home)** first.
2. Then generate each remaining screen **in the same project** with Prompts 1–7, one at a time, so they share the theme.
3. Refine with short follow-ups (see "Fix-up prompts").
4. Export **HTML/CSS** (Code → copy) for each screen into `design/stitch/<screen>.html`. Then we wire it to the server (see "Wiring contract").

Stitch works best with **one screen per prompt**, concrete layout words, and exact copy. Each prompt below is self-contained and short enough to paste as-is.

---

## 1. Context (what Stitch can't guess)

**Bolo** (بولو, "speak") is an Urdu voice assistant for **elderly and non-English-reading Pakistanis**. The user taps one big button, speaks in Urdu or Roman Urdu ("Ali ko bolo main late hoon"), and Bolo **operates their Android phone for them**: alarms, calls, WhatsApp, YouTube, settings. It reads any screen aloud, warns about **SMS scams** (fake BISP prize, "send your CNIC/OTP"), and **always asks "Bhej doon?" (Should I send?) before sending or calling.**

The phone UI is a web app (PWA) opened full-screen on the same phone. A laptop dashboard is projected for judges to show the AI "seeing" and tapping.

**Primary user:** "Nani Jaan", 68, reads Urdu slowly, little English, weak eyesight, shaky hands, scared of breaking something. **Design for her first and judges second.**

**Hard constraints**
- Readability: body text ≥ 20px, primary buttons ≥ 64px tall, contrast WCAG AAA where possible.
- Urdu is first-class: **Noto Nastaliq Urdu**, right-to-left, line-height ≥ 2.0. Roman Urdu / English is secondary and smaller beneath it.
- One obvious action per screen. No hidden gestures; no icon-only buttons without a label.
- Safety moments (confirm, scam) must be impossible to miss and impossible to tap by accident.

## 2. Design direction: avoid "AI slop"

What made v1 look generic, and what we do instead:

| Avoid (looks AI-generated) | Do instead |
|---|---|
| Green→teal gradients, glowing orbs, glassmorphism | **Flat, solid colour fields**; one strong shape per screen |
| Emoji as icons (phone, clock, battery emoji) | **One line-icon set** (Material Symbols Rounded, 2px weight), always with a text label |
| Rainbow tiles, each a different colour | **Two colours plus neutrals.** Colour carries meaning (green = go, red = danger) |
| Rounded-everything, soft shadows everywhere | Mix of **sharp and rounded**, mostly **borders, not shadows** |
| Tiny grey helper text, dense chips | **Big type, generous whitespace**, fewer elements |
| Generic "assistant" look | Feels like a **warm, trustworthy household object**: a radio, a prayer-time clock, a dak-khana (post office) form |

**Mood:** calm, dignified, homely, confident. Think *printed Urdu newspaper + Pakistani post-office signage + modern Material 3*, not a crypto app.

**Palette (fixed, use these hex codes)**
- Paper background `#F6F1E7` (warm off-white), card `#FFFDF8`, hairline border `#E2D8C3`
- Ink (text) `#1B2A24`, secondary text `#55635C`
- Primary **Bolo green** `#0B6E4F` (pressed `#08553D`), on-primary `#FFFFFF`
- Accent **marigold** `#E9A23B`, used sparingly: the listening state and highlights only
- Danger `#C62F2F` / danger-soft `#FBE7E4`; Warning `#B7791F` / warning-soft `#FCF1DC`; Safe `#1E7F4F` / safe-soft `#E3F2EA`

**Type**
- Urdu: **Noto Nastaliq Urdu** 26–34px for headlines, 22px for body
- Latin: **Inter** or **Poppins**, 600 weight for labels; 18–20px body, 14px minimum anywhere

**Shape and spacing:** 8px grid, 24px screen padding, cards 20px radius with 1px border `#E2D8C3`, primary button full width, 72px tall, 18px radius.

---

## 3. Prompts

### Prompt 0: Theme + Home (idle) — paste this first
```
Design a mobile app screen (Android, 412x915) for "Bolo", an Urdu voice assistant for elderly Pakistanis who can't read English. Mood: calm, dignified, homely, like a printed Urdu newspaper meets modern Material 3. NOT a futuristic AI app: no gradients, no glow, no glassmorphism, no emoji icons.

Palette: background #F6F1E7 (warm paper), cards #FFFDF8 with 1px border #E2D8C3, text #1B2A24, primary green #0B6E4F, accent marigold #E9A23B used sparingly. Fonts: Noto Nastaliq Urdu for Urdu (right-to-left, line-height 2), Inter for Latin. Minimum text size 18px. Icons: Material Symbols Rounded, always with labels.

HOME screen, top to bottom:
1. Small top bar: left "Bolo" wordmark in green with a tiny speech-bubble logo; right a status pill "Phone connected" with a green dot and "Battery 92%".
2. Greeting in large Urdu: "السلام علیکم، نانی جان" and below in small Latin "Assalam-o-Alaikum, Nani Jaan · Thursday 10 December · 1 Rajab 1448".
3. Centre: ONE huge circular microphone button, 200px, solid #0B6E4F with a white mic icon, thick 8px #F6F1E7 inner ring and a thin outer #E2D8C3 ring. Under it big Urdu "بولنے کے لیے دبائیں" and small "Tap and speak".
4. A row "Aap keh sakti hain" with 3 large pill suggestions stacked vertically, each with an icon and Roman Urdu text: "Ammi ko call karo", "Kal subah 6 baje alarm lagao", "Ye message kya keh raha hai?".
5. Secondary text button with keyboard icon: "Likh kar batayein (Type instead)".
6. Bottom navigation, 3 items with icon + label, 72px tall: "Bolo" (active, green), "Shortcuts", "Activity".
Generous whitespace. Everything large enough for weak eyesight.
```

### Prompt 1: Home, listening + understanding states
```
Same app and style as before. Create the HOME screen in LISTENING state: the big mic button turns marigold #E9A23B with a white stop-square icon; around it 3 thin concentric rings in #E9A23B at decreasing opacity (static, no glow). Below it a live waveform of 24 rounded vertical bars in #1B2A24. Status text in large Urdu "سن رہا ہوں…" and small "Listening… tap to stop". Hide the suggestions.

Then create a second variant, UNDERSTANDING/WORKING: the mic button is green with a circular progress ring; status Urdu "واٹس ایپ کھول رہا ہوں…" with small "Opening WhatsApp…". Under it a compact vertical step list (3 rows, each with a small icon and Roman Urdu text, the current one bold): "Suna: Ali ko bolo main late hoon" (done, check icon), "Samjha: WhatsApp message" (done, check icon), "Kar raha hoon: chat khol raha hoon" (in progress, spinner icon).
```

### Prompt 2: Conversation result
```
Same app and style. HOME screen after a command finished. Top half: a conversation, newest at the bottom.
- User bubble (right aligned, #0B6E4F background, white text, 18px radius, square bottom-right corner): label "Aap ne kaha" and text "Kal subah 6 baje alarm lagao".
- Bolo reply card (left aligned, #FFFDF8 with border #E2D8C3): Urdu headline "صبح 6 بجے کا الارم لگا دیا" in Nastaliq 24px, Roman "Subah 6 baje ka alarm laga diya" below in 16px #55635C, a success chip "Ho gaya" with a check icon in #1E7F4F on #E3F2EA, and a text button with speaker icon "Dobara sunein (Play again)". Small meta text "Fast · 1.2s".
Bottom half: the big green mic button (smaller, 120px) with "Phir bolein" under it, and bottom navigation.
```

### Prompt 3: Confirm before sending (bottom sheet)
```
Same app and style. A modal BOTTOM SHEET over a dimmed home screen (scrim #1B2A24 at 50%). This is a safety moment: it must be unmistakable and hard to tap by accident.
Sheet (#FFFDF8, top radius 28px, 24px padding):
- Small grab handle.
- Icon in a 56px circle: WhatsApp-style chat icon in #0B6E4F on #E3F2EA.
- Urdu headline 30px: "کیا میں علی کو یہ پیغام بھیج دوں؟" and Roman "Ali ko ye paigham bhej doon?".
- Message preview in a quoted box with left border 4px #0B6E4F: "Main late hoon, thori der mein pohanchta hoon".
- Recipient row: avatar initials "A", "Ali · Dost · 0300 1234567".
- Two full-width buttons stacked with 16px gap, each 76px tall: first "ہاں، بھیج دیں · Haan, bhej dein" solid #0B6E4F white text with check icon; second "نہیں · Nahi" outlined 2px #C62F2F, red text, with close icon.
- Tiny reassurance line: "Bolo hamesha bhejne se pehle poochta hai".
```

### Prompt 4: Scam Shield warning
```
Same app and style. SCAM SHIELD result screen, shown after the user asked "Ye message kya keh raha hai?" about a fraudulent SMS. Calm but serious. No skulls, no flashing.
- Full-width top banner #C62F2F, white text: shield-with-exclamation icon, Urdu 30px "خبردار! یہ دھوکہ ہے" and Roman "Khabardar! Ye dhoka hai". Badge "SCAM" in white outline.
- Card "Message mein kya likha hai": Urdu summary 22px "یہ پیغام کہتا ہے کہ آپ نے بینظیر پروگرام سے پچاس ہزار روپے جیتے ہیں اور اپنا شناختی کارڈ نمبر بھیجیں۔", with the original English SMS shown smaller in a grey quoted box: "Congratulations! You won Rs 50,000 from BISP. Send your CNIC to 0345-XXXXXXX to claim".
- Card on #FBE7E4 with red left border, heading "Kyun dhoka hai?" and 3 bullet rows with icons: "BISP kabhi SMS par inaam nahi deta", "Shanakhti card number maanga gaya hai", "Anjaan number se aaya hai".
- Card on #E3F2EA heading "Ab kya karein?": "Jawab na dein", "Koi number ya OTP na bhejein", "Kisi ghar wale ko dikhayein".
- Two buttons: solid green "Beta ko bhejein (Share with family)" with share icon, and text button "Dobara sunein" with speaker icon.
Also create a small variant of the banner for SAFE (#1E7F4F, "یہ پیغام ٹھیک لگتا ہے · Ye theek lagta hai") and SUSPICIOUS (#B7791F, "احتیاط کریں · Ehtiyat karein").
```

### Prompt 5: Shortcuts
```
Same app and style. SHORTCUTS screen. Title: Urdu "فوری کام" 30px with Latin "Shortcuts" beside it, and subtitle "Ek tap, Bolo kar dega".
A 2-column grid of 8 large tiles (each about 170x150), ALL the same style: #FFFDF8 card, 1px border #E2D8C3, 20px radius. Inside each: a 48px icon in #0B6E4F top-left, Roman label 20px semibold, Urdu label 20px Nastaliq below, tiny "Last: 9:15 AM" in #55635C. Do NOT colour each tile differently.
Tiles: Ammi ko call / امی کو کال (phone icon); Subah ka alarm / صبح کا الارم (alarm); Ali ko WhatsApp / علی کو واٹس ایپ (chat); Naat chalao / نعت چلائیں (play); Message theek hai? / پیغام ٹھیک ہے؟ (shield); Battery / بیٹری (battery); Roshni kam / روشنی کم (brightness); Emergency 1122 / ایمرجنسی (emergency).
The Emergency tile is the only exception: solid #C62F2F with white text and icon.
Last row: a dashed-border tile "+ Naya shortcut".
Bottom navigation with "Shortcuts" active.
```

### Prompt 6: Activity + people memory
```
Same app and style. ACTIVITY screen. Title Urdu "سرگرمی" with Latin "Activity".
1. A row of 3 equal stat cards: "11 kaam aaj" (tasks today), "2 dhokay roke" (scams stopped, with shield icon, number in #C62F2F), "~34 min bachaye" (time saved).
2. Section "Bolo yaad rakhta hai" (Bolo remembers): a horizontal row of 5 people as round initials avatars (solid muted colours from the palette only) with nickname and real name: Ammi → Mom Jaan, Abbu, Bhai → Hamza, Doctor Sahab → Dr. Aslam, Beti → Ayesha.
3. Timeline grouped by day headers "Aaj" and "Kal". Each row: 44px icon square in #E3F2EA, quoted command in bold ("Kal subah 6 baje alarm lagao"), result line in #55635C ("Alarm laga diya"), right side time "10:56" and a small status (check in green, or cross in red). Include one row with a red shield icon: "Ye kya likha hai?" → "Dhoka pakra: BISP inaam".
Bottom navigation with "Activity" active.
```

### Prompt 7: Judges' dashboard (switch Stitch to **Web**, 1920×1080)
```
Design a desktop web dashboard (1920x1080, projected on a big screen) called "Bolo — AI ki aankhein" (the AI's eyes). It shows an AI agent operating an Android phone live. Dark theme for projectors: background #0F1A16, panels #16241F with 1px border #24382F, text #EEF3EF, accent marigold #E9A23B, success #3FB27F, danger #E5534B. Fonts Inter + Noto Nastaliq Urdu. Flat, no glow.
Layout:
- Top bar: logo + "Bolo — AI ki aankhein"; centre the user's spoken command in big quotes "Settings mein Bluetooth ki settings kholo"; right side pills: mode "Agent", "Step 3 / 8", timer "12.4s", live dot.
- Left 40%: a large phone frame showing the phone screenshot with numbered marigold boxes over UI elements (labels 0-20) and a red tap circle on element 16 "More connections".
- Right 60%: a vertical timeline of steps, newest at the bottom, each row with an icon and type label: "Heard" (mic), "Understood" (brain), "Saw 27 elements" (eye, with tiny thumbnail), "Thinking: Bluetooth is inside More connections, tapping it" (lightbulb, italic), "Tapped #16 'More connections'" (hand, marigold), "Done" (check, green). Text at least 24px, readable from the back of a room.
- Bottom strip: pipeline chips "Voice → Gemini → Python → ADB → Phone" with the active chip highlighted marigold.
```

### Optional Prompt 8: Splash + first-run onboarding
```
Same mobile app and style. Three screens:
1. SPLASH: solid #0B6E4F background, centred white speech-bubble logo with three sound bars, "Bolo" wordmark, Urdu tagline "فون چلاؤ، بس بول کے" and "Phone chalao, bas bol ke".
2. ONBOARDING 1 of 2: big illustration area (simple flat line illustration of an elderly woman holding a phone, two colours only), Urdu "بس بولیں، بولو کر دے گا" / "Just speak, Bolo will do it", page dots, big green "Aage" button.
3. ONBOARDING 2 of 2: shield illustration, Urdu "آپ کی حفاظت: بھیجنے سے پہلے پوچھے گا" / "Your safety: asks before sending", text field "Aap ka naam" with placeholder "Nani Jaan", big green button "Shuru karein".
```

### Fix-up prompts (use after a generation if needed)
- "Remove all gradients and shadows; use flat fills and 1px borders #E2D8C3."
- "Replace every emoji with Material Symbols Rounded icons and keep text labels."
- "Increase all text by 2px and make the primary button 76px tall."
- "Render Urdu text in Noto Nastaliq Urdu, right-aligned, line-height 2."
- "Make all shortcut tiles the same colour; only Emergency is red."

---

## 4. Wiring contract (for whoever converts the Stitch export)

The server is unchanged; only `static/app.html` and `static/dashboard.html` get replaced. Keep the export as plain HTML + Tailwind CDN + vanilla JS, a single file per page.

**Phone app endpoints**
| Action | Call |
|---|---|
| Voice | `POST /listen` multipart field `audio` (webm/mp4 from `MediaRecorder`) |
| Typed / shortcut tile | `POST /text` `{"text": "Ammi ko call karo"}` |
| Haan / Nahi | `POST /confirm` `{"yes": true}` / `{"yes": false}` |
| Status pills | `GET /status` → `{battery, connected, mode, pending}` (poll every 20 s) |
| Activity | `GET /activity` → `[{t, said, did, ok, mode, intent}]` newest first |
| People | `GET /memory` → `{people:[{nick,name,number,relation}], facts:[...]}` |
| Speak reply | `new Audio('/tts?text=' + encodeURIComponent(reply_ur))`; fall back to `speechSynthesis` |
| Live steps | `WebSocket('/events')` → `{t, type, detail, step, mode, image?}` |

**Result object** (returned by `/text`, `/listen`, `/confirm`) drives which screen or state to show:
```json
{"ok": true, "intent": "whatsapp", "mode": "fast|agent|read|chat|blocked",
 "transcript": "...", "reply_ur": "...", "reply_roman": "...",
 "needs_confirm": true, "confirm_text_ur": "...",
 "risk": "safe|suspicious|scam|null", "reason_ur": "...", "advice_ur": "..."}
```
- `needs_confirm: true` → Prompt 3 bottom sheet (text = `confirm_text_ur` or `reply_ur`).
- `mode: "read"` with `risk` → Prompt 4 (banner colour by `risk`; summary = `reply_ur`; reasons = `reason_ur`; advice = `advice_ur`).
- `mode: "blocked"` → reply card with a lock icon, danger-soft background.
- WS `type` drives the step list in Prompt 1 and the dashboard timeline: `heard · intent · think · action · screen · confirm · done · error · scam`. `screen` events carry a base64 JPEG in `image`.

**State machine on Home:** `idle → listening → working → (result | confirm → result) → idle`. The mic button auto-stops after 1.4 s of silence or 9 s total.

**No emoji anywhere** (repo rule): use inline SVG or Lucide / Material Symbols icons. Arrows (→) are fine.

**Keep for the elderly user:** `navigator.vibrate(30)` on taps, `localStorage` for text-size preference (wrap in try/catch), the app opened via `http://localhost:8000` (mic needs a secure origin).
