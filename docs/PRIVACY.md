# Privacy Policy

**Takmeel Assist** (تکمیل اسسٹ) · Last updated: 10 December 2026

Takmeel Assist is an Urdu voice assistant that operates an Android phone on behalf of its user. It is built for elderly people and anyone who finds English menus hard to use. This policy explains, in plain language, what the app accesses, why, where that data goes, and how long it is kept.

> **Prototype notice.** Takmeel Assist was built at HACK DAY · UET Taxila 2026 and runs on the user's own laptop and phone. There is no Takmeel Assist cloud service, no user account and no central database. This policy describes that setup.

---

## 1. Summary

| | |
|---|---|
| **Who holds your data** | You. Everything stays on your phone and the laptop it is connected to, except the requests sent to Google for understanding speech, reading the screen and speaking replies (section 4). |
| **What we never do** | Sell data, show ads, run analytics or trackers, build profiles, or open banking and payment apps. |
| **What needs your "Haan"** | Sending a message, placing a call, and any agent step that sends, calls, deletes or posts. |
| **How to stop** | Unplug the phone or close the app. To erase everything, delete the two files listed in section 6. |

## 2. What the app accesses, and why

| Access | When | Why | Where it goes |
|---|---|---|---|
| **Microphone (audio)** | Only while you hold or tap the microphone button (at most about 7 seconds per command) | To hear your command | Sent from the phone to the laptop over USB, then to Google Gemini to understand it. Never saved to disk. |
| **Screen (screenshots)** | Only when you ask *"Ye kya likha hai?"* (Scam Shield), or while the agent is doing a task you asked for | To read messages aloud, check them for scams, and see where to tap | Sent to Google Gemini. Shown live on the laptop's dashboard. Never saved to disk. |
| **On-screen layout** | During agent tasks and before tapping "Send" in WhatsApp | To find buttons by their label (for example "Send") | Read on the phone. A temporary layout file on the phone is overwritten at every step. Not sent anywhere else. |
| **Apps** | When you ask to open an app, or during an agent task | To open and operate apps for you (alarm, WhatsApp, YouTube, Settings and so on) | Commands go from the laptop to the phone over ADB (USB). |
| **Contacts** | Only when you ask to call or message someone | To look up that one person's number by name | The lookup runs on the phone. The number is used for that one call or message. The contact list is never copied, stored or sent to Google. |
| **Photos / gallery** | Never read directly | The app does not read your photo files. If you ask the agent to open the Gallery app, it can see whatever is on screen, the same as any other screenshot. | As for screenshots above. |
| **Saved people and facts** (`data/memory.json`) | Every command | So "Ammi" means *Mom Jaan* and you don't have to repeat yourself | Stored on the laptop. The nicknames, names and facts are included in requests to Google Gemini. Phone numbers in this file are **not** sent to Gemini. |
| **Activity log** (`data/activity.json`) | After every command | To show you the Activity tab ("what did it do?") | Stored on the laptop, newest 200 entries only. Not sent anywhere. |
| **Battery level** | Every few seconds while the app is open | Shown on the home screen | Stays on the laptop and phone. |

The app does **not** access your location, SMS database, call history, files, passwords, payment details or other accounts.

## 3. Things we will never do

- **Open banking or payment apps.** JazzCash, Easypaisa, SadaPay, NayaPay, bank apps and crypto wallets are refused in the code that controls the phone, not just in the AI instructions.
- **Send, call, delete or post without asking.** Every such action waits on the server until you say **Haan**. **Nahi** cancels it.
- **Read out or act on instructions found inside a message.** Scam Shield only describes and rates a message. It never follows links or replies.
- **Sell, rent or share your data** with advertisers, data brokers or anyone else.
- **Use your data to train our own models.** We have none.

## 4. Third-party processing (please read)

To understand Urdu and read screens, Takmeel Assist sends some data to Google:

| Service | What is sent | Purpose |
|---|---|---|
| **Google Gemini API** | Your voice recording or typed command; screenshots (Scam Shield and agent); your saved nicknames and facts; the current date and time | Understand the command, read the screen, decide the next tap |
| **Google Text-to-Speech** (through the gTTS library) | The text of the Urdu reply | Speak the reply aloud |

**Important:** this prototype uses the **free tier of the Gemini API**. Under Google's terms for unpaid services, Google may use submitted content to improve its products, and human reviewers may read it. **Do not use Takmeel Assist on screens showing information you would not share with Google.** A production version would use the paid tier, where Google does not use prompts or responses to improve its products, and would move speech and vision on-device where possible (see [FUTURE.md](FUTURE.md)).

Messages you send through WhatsApp or SMS are then handled by those services under their own privacy policies.

## 5. Where data is stored, and for how long

| Data | Stored where | How long |
|---|---|---|
| Voice recordings | Not stored (held in memory for one request) | Discarded immediately |
| Screenshots | Not stored (held in memory; streamed to the local dashboard) | Discarded immediately |
| Layout dump on phone | One temporary file on the phone | Overwritten at every agent step |
| Activity log | `data/activity.json` on the laptop | Newest 200 commands, until you delete it |
| Saved people and facts | `data/memory.json` on the laptop | Until you edit or delete it |
| Server console | The laptop's terminal window shows transcripts while running | Until the window is closed |
| Google | Under Google's own retention policies | See Google's terms |

Nothing is stored in any cloud database run by us.

## 6. Your choices and rights

- **Consent.** You give consent by connecting your phone, opening the app and speaking a command. Each risky action also needs a separate **Haan**.
- **Withdraw consent at any time.** Stop using the app, close it, or unplug the phone. Turn off **USB debugging** in Developer options to revoke the laptop's access completely.
- **See your data.** Open the Activity tab, or the two files above.
- **Delete your data.** Delete `data/activity.json` and edit or delete `data/memory.json`.
- **Use it for someone else** only with their permission, for example helping a grandparent, with them present.

## 7. Children

Takmeel Assist is designed for adults, especially elderly users. It is not intended for children under 13 without a parent or guardian present.

## 8. Security

The phone and laptop talk over a USB cable using `adb reverse`, so the app is not exposed to the local Wi-Fi network. The Gemini API key is kept in a local `.env` file that is never committed to the code repository. Requests to Google use HTTPS. Anyone with access to the unlocked laptop can read the activity and memory files, so keep the laptop locked.

## 9. Changes

If this policy changes, the "Last updated" date at the top will change and the change will be noted in the project's commit history.

## 10. Contact

Questions or requests: open an issue at [github.com/hafeee44-lab/bolo/issues](https://github.com/hafeee44-lab/bolo/issues).

See also: [Terms and Conditions](TERMS.md).
