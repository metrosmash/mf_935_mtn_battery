# MTN MF935 (ZTE MF93D) — Web API Reference (v1)

> Reverse-engineered from the device's own web admin panel JS (`goform`-based API).
> Device identifies internally as `ufi/mf93d`. WebUI title: "MTN BROADBAND 4G MiFi MF935".
> Base URL used in testing: `https://mtnbroadband.ng` (verify this resolves to your local router IP — do not assume it is shared/public infrastructure).

**Status:** Auth flow and battery polling fully verified against source. Session timeout duration is NOT precisely pinned — see [Open Items](#open-items).

---

## Overview

All endpoints hang off two base paths:
- `GET /goform/goform_get_cmd_process` — read-only status queries
- `POST /goform/goform_set_cmd_process` — state-changing actions (**out of scope for this project** — avoid)

Session state is tracked via a `stok` cookie. No session (or an expired one) causes read endpoints to return empty-string field values rather than an HTTP error.

---

## 1. Get Login Nonce (`LD`)

```
GET /goform/goform_get_cmd_process?cmd=LD
```

**Response:**
```json
{ "LD": "<nonce string>" }
```

- Required before every login attempt.
- ⚠️ Not yet verified: exact validity window / whether it's single-use. Treat as short-lived — fetch immediately before use, don't cache.

---

## 2. Login

```
POST /goform/goform_set_cmd_process
Content-Type: application/x-www-form-urlencoded

isTest=false&goformId=LOGIN&password=<hashed_password>
```

### Password hashing (verified against the router's own SHA256 JS source)

```
inner = SHA256(raw_password)              // hex string, UPPERCASE
outer = SHA256(inner + LD)                // string concat, then hash again
hashed_password = outer                   // hex string, UPPERCASE — this is what you send
```

- Both hash passes use **plain, unsalted, standard SHA-256** — no vendor-specific modification to the algorithm itself.
- The concatenation in the second pass is on the **hex string** of the first hash, not raw bytes. This is the most likely place a reimplementation silently breaks.
- Config flag confirmed: `WEB_ATTR_IF_SUPPORT_SHA256: 2` (this mode = double hash w/ nonce). Confirmed NOT overridden by the device-specific config file.

### Response codes

| `result` | Meaning |
|---|---|
| `"0"` or `"4"` | Success |
| `"1"` | Generic login failure |
| `"2"` | `duplicateUser` — another session (e.g. the web panel) is already logged in |
| `"3"` | Bad password |
| `"5"` | Distinct failure state, sets logged-out but handled separately from `"1"`/`"3"` — cause not yet characterized |

### Session cookie behavior

- Response sets a new `stok` cookie value (`Set-Cookie`, `expires: 2050-01-01` — effectively non-expiring at the cookie level).
- The `stok` sent as a request cookie on the login POST is the **pre-auth** token (assigned on first unauthenticated page load); the response hands back a **new, authenticated** `stok`.
- All requests after login must use the new `stok`. Cookie-jar-based HTTP clients handle this automatically — do not hardcode/cache the pre-login token anywhere.
- `stok` does not change again on subsequent read (`GET`) requests — only changes on login (and presumably logout/re-login).

### Lockout

- `MAX_LOGIN_COUNT: 5` — 5 failed attempts triggers a lockout.
- Referenced lockout duration default: `300` seconds (5 min), via `login_lock_time` field.
- ⚠️ Verify wrong-password hash math **offline by hand** before testing live — don't burn attempts debugging the hash function against the real device.

---

## 3. Poll Battery (narrow — use this for frequent polling)

```
GET /goform/goform_get_cmd_process?cmd=battery_value
```

**Success:**
```json
{ "battery_value": "<number as string>" }
```

**Session expired / not logged in:**
```json
{ "battery_value": "" }
```
Empty string, not an HTTP error. Treat this as a distinct app state ("no session"), not a parse failure or "0%".

---

## 4. Poll Full Status (wide — use sparingly, not for tight polling loops)

```
GET /goform/goform_get_cmd_process?multi_data=1&cmd=<comma-separated field list>
```

Relevant battery-related fields to include:
- `battery_value` — raw value (separate meaning from the two below; same "" on session expiry)
- `battery_vol_percent` — voltage-derived percent
- `battery_pers` — "presentation" percent (likely smoothed/clamped; probably matches what the router's own UI displays)
- `battery_charging` — charging flag; **check this before firing low-battery alerts**, suppress while charging

Also useful from this endpoint: `loginfo` (`"ok"` = logged in, anything else = logged out — this is the authoritative session-state field, more direct than inferring from empty battery values).

### Vendor's own "time remaining" formula (for reference — not necessarily worth copying)

```
battery_time_seconds = round(10800 * (1 - battery_vol_percent/100))
```
Hardcoded 3-hour (10800s) assumption, linear scaling. A rate-of-drain-based estimate would likely be more accurate for this project's actual goal.

---

## Error / Session State Summary

| Situation | Signal |
|---|---|
| Logged in, battery read OK | `battery_value` populated |
| Session expired / logged out | `battery_value: ""` (empty string) — **re-authenticate** |
| `loginfo != "ok"` in multi_data response | Authoritative "not logged in" signal |
| Login result `"2"` | Another session is active (web panel or otherwise) — session contention, not your app's fault |
| 5 failed login attempts | Locked out, ~300s cooldown (unconfirmed exact value) |

---

## Security Notes (for README, not implementation)

- The `multi_data` endpoint returns LAN IP, station MAC address, SMS unread flags, and connected-device counts once authenticated — treat as sensitive, don't log/persist unnecessarily.
- `ACCESSIBLE_ID_SUPPORT: true` is confirmed active on this device — an additional `AD`-signed anti-replay layer exists for all **state-changing POSTs** (not GETs). This project deliberately avoids POST endpoints, so this mechanism is out of scope, but documented here for anyone extending this project into write operations.
- Store the router password in Android Keystore / EncryptedSharedPreferences — the vendor itself deliberately disabled password persistence in the web UI (`HAS_SAVE_LOGIN_PASSWORD: false`), which is a reasonable signal to follow.

---

## Open Items

**Session timeout — not fully pinned down. This needs to be checked/confirmed before considering the contract final.**
- Confirmed: sessions are NOT permanent; the panel logs out after some idle period.
- Rough observed range: alive past 5 minutes idle, dead by 15 minutes idle. Exact figure not determined.
- **Not yet tested:** whether this is an *idle* timeout (resets with activity) or an *absolute* timeout (fixed from login regardless of activity). This determines whether the app can just "poll often enough to never idle out" or needs to treat periodic forced re-auth as a normal, expected event.
- App design should assume the conservative case (absolute timeout / re-auth may be required at any time) regardless of the exact number, and treat re-authentication as a normal recoverable flow, not an edge case.

**Other unconfirmed details, lower priority:**
- Whether repeated re-auth (due to session expiry, not wrong passwords) counts against the 5-attempt lockout counter.
- Whether a `Referer` header is required/enforced on this specific device's firmware (some ZTE firmware rejects goform requests without it; untested here since browser sends it automatically).
- Exact validity window / reuse behavior of the `LD` nonce.
- Result code `"5"` on login — cause not characterized.

---

## Explicitly Out of Scope (by design)

- Any `goformId` other than `LOGIN` (e.g. `REBOOT_DEVICE`, `SHUTDOWN_DEVICE`, wifi/SMS/APN settings) — this project is strictly read-only monitoring.
- The `AD`/`RD` request-signing mechanism used by state-changing POSTs.
