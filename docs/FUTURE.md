# Future Plans

**Takmeel Assist**: from a hackathon prototype to an assistant that anyone's nani can use without help.

Today the prototype works end to end: Urdu voice in, the phone acts, Urdu voice out, a confirm-before-send safety gate, Scam Shield, and a step-by-step screen agent. It needs a laptop connected by USB. The roadmap below removes that laptop, makes the AI cheaper and more private, and widens who can use it.

---

## Phase 1 · Next 1 month: make it dependable

| Goal | What we build |
|---|---|
| **Reliable demo to real users** | Pilot with 10–20 elderly users and families in Taxila / Rawalpindi; record what they actually ask for |
| **Faster common commands** | Grow the instant local rules so most daily commands need no AI call (already 0–2 s for alarm, call, WhatsApp, battery, YouTube) |
| **Better Urdu voice** | Slower, clearer speech option; repeat-last-reply button; larger-text mode |
| **Family helper** | If the assistant gets stuck twice, it sends a WhatsApp to a chosen family member with a screenshot (after the user says Haan) |
| **Medicine and prayer reminders** | "Dawai yaad dilana subah 9 baje": recurring reminders spoken in Urdu |

## Phase 2 · 3 months: no laptop needed

| Goal | What we build |
|---|---|
| **Native Android app** | Move phone control from ADB to Android's **AccessibilityService**, so the whole assistant is one installable app on the phone |
| **Play Store release** | Simple onboarding in Urdu, permission screens that explain each permission in plain words |
| **Works on cheap phones** | Target Android 8+ phones with 2–3 GB RAM, which are common in Pakistan |
| **Low data use** | Compress audio and screenshots; work on slow 3G/4G |

## Phase 3 · 6 months: private and offline

| Goal | What we build |
|---|---|
| **On-device speech recognition** | Urdu speech-to-text on the phone, so voice never leaves the device for common commands |
| **Small on-device model** | A compact local model for intent detection; the cloud model only for hard screens |
| **Screenshot redaction** | Blur CNIC numbers, OTPs, amounts and faces before any screenshot leaves the phone |
| **Offline mode** | Alarms, calls, reminders and app opening work with no internet at all |

## Phase 4 · 12 months: for everyone in Pakistan

| Goal | What we build |
|---|---|
| **More languages** | Punjabi, Pashto, Sindhi, Saraiki, Balochi, and English for the family helper |
| **Community Scam Shield** | Users can report scam numbers and messages (with consent); verified reports warn other users; one-tap forwarding to PTA / FIA complaint channels |
| **Trusted government flows** | Guided, read-only help for official services, such as checking real BISP / NADRA information on official sites, so people stop trusting fake SMS |
| **Accessibility** | Full voice-only mode for blind and low-vision users |
| **Caregiver dashboard** | Optional, consent-based weekly summary for family: "Ammi used the phone 30 times, 2 scam messages blocked" |

---

## How it can sustain itself

| Model | Idea |
|---|---|
| **Free for individuals** | Core features free forever for elderly users |
| **Telecom partnerships** | Bundled with low-cost smartphones or SIM packages for senior citizens (B2B2C) |
| **NGOs and CSR** | Funded deployment through elderly-care, financial-inclusion and digital-literacy programmes |
| **Family plan** | Paid caregiver features (remote help, reports) for families living abroad |

## What success looks like

- An elderly user can make a call, send a WhatsApp and set a reminder **without asking anyone for help**.
- Fewer people fall for fake prize and "account blocked" messages, because they now **hear a warning in their own language**.
- Families trust the assistant because it **always asks before acting** and **never touches money**.
