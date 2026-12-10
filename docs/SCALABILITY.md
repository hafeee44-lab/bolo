# Scalability

How **Takmeel Assist** grows from one phone on a laptop to millions of phones, and what changes at each step.

---

## 1. Where we are today

```text
Phone (PWA) --USB / adb reverse--> Laptop (FastAPI) --HTTPS--> Google Gemini
                                      |
                                      +--ADB--> Phone acts
```

- **One laptop per phone.** Phone control goes over USB with ADB.
- **Stateless request handling.** Each command is a single request: understand → act → reply. The only state is a pending "Haan / Nahi" action and two small JSON files.
- **AI usage is already tiered:**
  1. **Instant local rules** handle the common commands (alarm, call, WhatsApp, battery, YouTube, volume, brightness, banking refusal) with **no AI call**.
  2. A **lite model** handles everything else.
  3. **Automatic fallback** switches to the next model when one hits a quota limit.

The design already separates **understanding** (the AI), **acting** (phone control) and **talking** (the UI), so each part can scale on its own.

## 2. The key scaling step: remove the laptop

The laptop is the only part that does not scale. The plan moves phone control **onto the phone**:

| Today | Next |
|---|---|
| ADB commands from a laptop | Android **AccessibilityService** inside a native app |
| `uiautomator dump` over USB | Live accessibility tree on the device (faster, no USB) |
| Screenshots pulled over USB | `MediaProjection` / accessibility screenshots on the device |

After this step, **every phone runs its own agent**. Adding a user adds **no server-side phone-control load**. Only the AI calls remain shared.

## 3. Growth stages

| Stage | Users | Architecture | What changes |
|---|---|---|---|
| **Pilot** | 10–100 | Today's setup, or the native app talking directly to the Gemini API | Real-usage data; tune the local rules |
| **City** | ~10,000 | Native app plus a thin cloud API (stateless FastAPI containers behind a load balancer) | API keys move to the server; per-user rate limits; usage dashboards |
| **National** | ~1,000,000 | Autoscaled containers in a Pakistan / Middle East region, Redis for short-lived confirm state, object storage only for opt-in scam reports | Multi-model routing, on-device models for common cases, regional caching |

The cloud API is **stateless**, so scaling it means adding containers. Its only short-lived state is the pending confirmation, which fits naturally in Redis with a timeout of about 60 seconds.

## 4. Keeping AI cost per user low

| Lever | Effect |
|---|---|
| **Local rules first** | Everyday commands cost nothing, because they never reach the AI |
| **Model routing** | Lite model by default; a stronger model only for hard multi-step screens |
| **On-device speech and intent** (roadmap) | Moves the most frequent call (speech → intent) onto the phone |
| **Agent step cap** | Each agent task is capped (8 steps today), so a confused agent cannot run up cost |
| **TTS caching** | Common replies ("Ho gaya", "Bhej doon?") are cached and served instantly |
| **Small screenshots** | Downscaled JPEG frames (about 80–150 KB) instead of full-resolution PNG (about 3 MB) |

The aim is that a typical user's **daily AI cost stays a small fraction of a rupee-level budget**, so free-for-individuals stays possible. Exact figures depend on provider pricing at the time and will be measured in the pilot.

## 5. Latency at scale

| Today | At scale |
|---|---|
| Local rules: under 1 s | Same, on-device |
| AI intent: about 2–5 s (more on poor venue Wi-Fi) | Regional endpoint plus streaming responses; on-device intent for common phrases |
| Screenshot capture: under 1 s (raw capture, frame reuse) | On-device capture, no USB transfer |
| Agent: about 10 s per step | Fewer steps through better local knowledge of common apps (for example, a direct shortcut to "WhatsApp → chat") |

## 6. Reliability

- **Model fallback chain.** When one model is rate-limited or retired, the next one is used automatically. This is already built.
- **Timeouts everywhere.** AI calls fail fast (20 s) instead of hanging.
- **Offline core.** On the roadmap, alarms, calls, reminders and app opening keep working with no internet.
- **Health checks.** `/status` already reports phone connection and battery; the same endpoint feeds load-balancer health checks.

## 7. Privacy at scale

Scale must not mean collecting more data:

- No central storage of voice or screenshots. They are processed and discarded.
- Screenshot redaction (CNIC, OTP, amounts) on the phone before upload.
- Activity history stays on the phone by default; caregiver sharing is opt-in.
- Paid-tier AI APIs, where prompts are not used to improve the provider's products.

See the [Privacy Policy](PRIVACY.md).

## 8. Languages scale without retraining

Language support comes from the AI model and the prompts, not from custom training. Adding **Punjabi, Pashto, Sindhi or Saraiki** means adding prompt examples, local-rule phrases and a text-to-speech voice. It does not mean building a new model.

## 9. Summary for the slide

> **One phone today → every phone tomorrow.** Move phone control onto the device, keep the cloud stateless, answer most commands without AI, and route the rest to the cheapest model that works.
