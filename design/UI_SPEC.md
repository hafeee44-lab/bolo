# Takmeel Assist: UI specification (v3, white and charcoal)

The phone app is the PWA in `static/app.html`. The judges' screen is `static/dashboard.html`.
User: a 60+ Pakistani who reads Urdu, not English. One job per screen, one primary action, nothing decorative.

## References used
| Source | What we took |
|---|---|
| [shadcn/ui](https://github.com/shadcn-ui/ui) (zinc theme) | Neutral zinc scale, 1px hairline borders, radius scale, restrained colour |
| [Lucide](https://github.com/lucide-icons/lucide) | One 2px line-icon set, always paired with a text label |
| [Material 3 motion](https://github.com/material-components/material-web) | Emphasized easing `cubic-bezier(.2,0,0,1)`, 200–400 ms durations, container transforms |
| Apple HIG / WCAG 2.2 | ≥ 64 px touch targets for elderly users, AA contrast, reduced-motion support |

## Tokens
| Token | Value | Use |
|---|---|---|
| `--bg` | `#FFFFFF` | App background |
| `--surface` | `#FAFAFA` | Cards, nav |
| `--line` | `#E4E4E7` | Hairline borders (zinc-200) |
| `--ink` | `#18181B` | Charcoal: text, primary buttons, mic (zinc-900) |
| `--ink-2` | `#3F3F46` | Secondary text (zinc-700) |
| `--ink-3` | `#71717A` | Captions (zinc-500) |
| `--danger` / soft | `#DC2626` / `#FEF2F2` | Scam, Nahi, errors only |
| `--warn` / soft | `#B45309` / `#FFFBEB` | Suspicious only |
| `--ok` / soft | `#15803D` / `#F0FDF4` | Safe and done only |

Colour appears **only** for meaning (safe / suspicious / scam / cancel). Everything else is charcoal on white.

Type:
- **Latin:** Inter 500/700/800.
- **Urdu:** Noto Nastaliq Urdu 600, RTL, line-height 2.1.
- **Sizes:** base 20 px (large-text mode 23 px). Urdu headlines 28–32 px; captions are never below 14 px.

Spacing and radius:
- 8 pt grid; 20 px side gutters; content max-width 480 px.
- Radii: 12 (chips), 16 (cards), 24 (sheet), full (mic, pills).
- Elevation: a border instead of a shadow. The only shadows are on the sheet and the mic.

## Screen map
```
Splash (0.9 s) ─► Onboarding (first run only)
                    1 Welcome  ─►  2 Permissions & privacy consent
                                                │ "Main razi hoon"
                                                ▼
          ┌──────────────── App shell ─────────────────┐
          │ Top bar: logo · status pill · settings      │
          │ ┌─ Home ─┐  ┌─ Shortcuts ─┐  ┌─ Activity ─┐ │
          │ └────────┘  └─────────────┘  └────────────┘ │
          │ Bottom nav (72 px, icon + label)            │
          └─────────────────────────────────────────────┘
   Overlays: Confirm sheet · Privacy & settings sheet · Toast
```

### 1. Splash
White screen with the centred charcoal mark, "Takmeel Assist" and the Urdu "تکمیل اسسٹ". It fades out after 900 ms.

### 2. Onboarding (shown once; stored in `localStorage.ta_onboarded`)
- **Step 1, Welcome.** Mark, an Urdu promise ("بس بولیں، کام ہو جائے گا"), three proof lines with icons (Call and message, Alarms and apps, Scam check), and a primary "Shuru karein" button.
- **Step 2, Permissions and privacy.** A list of what we access and why. Each row has an icon, a title, a one-line reason and a badge:
  - **Microphone:** "Aap ki awaaz samajhne ke liye". Required.
  - **Contacts:** "Naam se call / message ke liye". Read only.
  - **Apps and screen:** "Aap ke kehne par app kholna, screen parhna". Only on request.
  - **Photos / gallery:** "Sirf jab aap kahein". Never in the background.
  - **Banking apps:** "Hamesha band". Blocked.

  Under the list: "Aap ki ijazat ke baghair kuch nahi bheja jata" and links to the Privacy Policy and Terms. Primary button "Main razi hoon (I agree)"; secondary "Parhein (Read policy)".
- Progress dots at the top. Steps slide horizontally.

### 3. Home (one screen, four states)
Layout, top to bottom: greeting (Urdu 30 px, then the date with the Hijri date), the mic stage (centred, 200 px), the state caption, then a dynamic area.

| State | Mic | Caption | Dynamic area |
|---|---|---|---|
| idle | charcoal fill, white mic icon | "بولنے کے لیے دبائیں" / Tap and speak | 3 suggestion rows + "Likh kar batayein" |
| listening | white fill, 3 px charcoal ring, 2 expanding rings, live bars | "سن رہا ہوں…" | (hidden) |
| working | charcoal with a rotating arc | "سمجھ رہا ہوں…" | Live step list from `/events` (heard, understood, doing) |
| result | back to idle look | "ہو گیا" / error text | "You said" bubble, then a Reply card or a Scam Shield card |

Reply card: Urdu reply, Roman line, status tag (Done / Needs your OK / Not possible / Blocked) and a "Dobara sunein" replay button.

Scam Shield card:
- Full-width header in the risk colour, with an icon, the Urdu verdict, the Roman verdict and a badge (SCAM / SHAK / SAFE).
- Three sections: What the message says; Why (tinted); What to do (green).

### 4. Confirm sheet (overlay)
- A bottom sheet over a 50 % charcoal scrim.
- Contents: a circular icon (phone or message), the Urdu question, the Roman question and the quoted message (RTL, right rule).
- Buttons: **Haan** (charcoal, 76 px) and **Nahi** (white with a red outline, 76 px).
- Footer: "Takmeel Assist hamesha bhejne se pehle poochta hai".
- Tapping the scrim does not dismiss it (it shows a toast), so a send can't be cancelled by accident.

### 5. Shortcuts
- 2-column grid of equal 152 px tiles: icon chip, English label, Urdu label, last-used caption.
- Emergency 1122 is the only filled tile, in charcoal-on-red. A dashed "Naya shortcut" tile comes last.

### 6. Activity
- Three stat cards (Kaam aaj · Scam checks · Waqt bacha).
- "Yaad rakhta hai" people carousel (monogram avatars in zinc tones).
- Day-grouped list: icon, what was said, what was done, time and a done/failed mark.

### 7. Settings and privacy sheet (top-bar gear)
- Large-text toggle.
- Privacy summary (the same rows as onboarding).
- Links to `docs/PRIVACY.md` and `docs/TERMS.md`.
- "Onboarding dobara dekhein".

## Motion
| Event | Animation | Duration / easing |
|---|---|---|
| Tab change | outgoing fades; incoming slides 24 px from the direction of travel and fades in | 280 ms, emphasized |
| Onboarding step | horizontal slide, full width | 360 ms, emphasized |
| Sheet open / close | translateY 100 % → 0, scrim 0 → .5 | 320 ms in, 220 ms out |
| Mic state | scale .96 on press; listening rings pulse at 1.6 s; working arc spins at 1 s | spring-like 180 ms |
| Result cards | rise 12 px and fade; children staggered 60 ms | 300 ms |
| Toast | slides down from the top | 250 ms |

`prefers-reduced-motion: reduce` turns all of these into instant opacity changes.

## Accessibility
- Every control is at least 64 px high and has a text label, so there are no icon-only actions (except replay, which has a label).
- Contrast: charcoal on white is 17:1; zinc-500 captions are used only at 14 px or larger.
- Haptics: 30 ms on tap, a pattern on success, and a triple pulse when confirmation is needed.
- `translate="no"` so Chrome never offers to "translate" the Urdu.

## Wiring (unchanged)
`/text`, `/listen`, `/confirm`, `/status`, `/activity`, `/memory`, `/tts` and `WS /events`, as described in `CONTRACT.md`.
