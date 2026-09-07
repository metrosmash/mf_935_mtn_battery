# MTN-variant ZTE MF935 (MF93D) — Web API Reference (v1)

> **Scope:** This document is written explicitly for the **MTN Nigeria-branded variant** of the ZTE MF935 (internal device ID `ufi/mf93d`, WebUI title "MTN BROADBAND 4G MiFi MF935"). Every finding here was reverse-engineered from *this specific device's* own web admin panel JS, not from a generic ZTE reference or a different model's repo.
>
> **⚠️ Portability warning:** this may work, partially or fully, on other MF935 units (including non-MTN/unbranded variants) or related ZTE devices, since much of the core `goform` API convention is shared across ZTE's MiFi line. **Do not assume compatibility.** Carrier branding and device-specific config overrides (see the `config/<DEVICE>/config` layering noted below) have already been shown, in this project's own research, to change real behavior between otherwise-similar ZTE devices. If applying this to a different variant: re-verify the config flags (`WEB_ATTR_IF_SUPPORT_SHA256`, `ACCESSIBLE_ID_SUPPORT`, `MAX_LOGIN_COUNT`), the exact field names, and the auth flow against that device's own JS before trusting this document's specifics. Treat this as a strong starting point, not a guarantee.
>
> Base URL used in testing: `http://192.168.0.1` (confirmed-working, local IP, plain HTTP — see Connection note below). `https://mtnbroadband.ng` also observed working as a DNS alias for the same device in this setup — do not assume this hostname is shared/public infrastructure on a different network.

**Status:** Auth flow (including logout/`AD` signing) and battery polling fully verified against source, for the device described above. Session timeout duration is NOT precisely pinned — see [Open Items](#open-items).

---

## Overview

All endpoints hang off two base paths:
- `GET /goform/goform_get_cmd_process` — read-only status queries
- `POST /goform/goform_set_cmd_process` — state-changing actions (**out of scope for this project** — avoid)

**Connection:** use plain `http://` on port `80` against the router's local IP (e.g. `192.168.0.1`) — this is the confirmed-working combination. The `https://mtnbroadband.ng` hostname (likely a DNS alias for the same device) may serve a self-signed/weak certificate; attempting `https://` on the raw local IP has failed with `CERTIFICATE_VERIFY_FAILED` ("EE certificate key too weak") in testing. Don't reach for `verify=False` reflexively to work around this — confirm you actually need HTTPS at all before disabling cert validation.

Session state is tracked via a `stok` cookie — but **critically, this is not per-client authentication**. Verified (see below): the device holds **exactly one authenticated session slot, globally** — not per device, not per client. Any client's read succeeds as long as the slot is occupied by *someone*, regardless of who's asking or whether the request carries any cookie at all. Logging in from a new client **evicts** whoever currently holds the slot (this is what login result `"2"` / `duplicateUser` represents). No active session (slot empty, or evicted) causes read endpoints to return empty-string field values rather than an HTTP error, for everyone, regardless of who's asking.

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

## 2b. Logout (optional — confirmed via source, not a core feature of this project)

```
POST /goform/goform_set_cmd_process
Content-Type: application/x-www-form-urlencoded

isTest=false&goformId=LOGOUT&AD=<computed AD value>
```

Unlike `LOGIN`, `LOGOUT` is **not** exempt from the router's `AD` request-signing requirement — it must be computed and attached, or the request will very likely be rejected/ignored.

### `AD` computation, fully traced to source

```
rd0 = wa_inner_version   (from the getLanguage / device-version endpoint response)
rd1 = cr_version         (from the same response — note the order: rd0/rd1 are swapped relative to how the two fields are usually named together)

inner = SHA256(rd0 + rd1)
AD    = SHA256(inner + RD)
```

Where `RD` is a **separate** nonce (not `LD`) fetched the same way LD is: `GET /goform/goform_get_cmd_process?cmd=RD`.

**Origin chain of `rd0`/`rd1` (documented in full since it is genuinely non-obvious):**
1. Declared as global JS variables, initialized to empty strings, in the app's bootstrap file (`main.js`).
2. Normally populated on every page load by `language.js`'s init routine, which calls the device-version endpoint and maps `rd0 = wa_inner_version`, `rd1 = cr_version`.
3. Defensively re-populated by the login page's own login handler if still empty at click-time (same source, same mapping) — a page-load-timing safeguard that this project's own request sequencing doesn't need to replicate, since we control call order deterministically.
4. **`rd0`/`rd1` are NOT cookies**, despite the naming — this was an incorrect assumption made mid-project and corrected against source. They are ordinary response fields threaded through as JS globals.

Reimplementation just needs: call the device-version endpoint fresh, take `wa_inner_version` and `cr_version` from it, fetch a fresh `RD`, and compute the hash in the order above — no need to wait for or replicate any client-side global-variable timing.

Successful logout response: `{"result": "success"}`.

This project has no functional need for logout (sessions can be left to idle-timeout, or will be evicted by the next login per the single-slot behavior below) — implemented here for completeness/optional use, not because the app depends on it.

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

### ⚠️ Confirmed: authentication is a single global slot, not per-client

Verified in two directions:
1. A bare `requests.get()` call (zero cookies, no prior login in-script) returned real battery data while a browser tab elsewhere was logged in.
2. A script-initiated login was picked up by an unrelated browser tab on simple page reload — no re-login needed there.
3. **Correction to the above:** logging in from a *second device* while a first device's browser session was active immediately invalidated the first device's session — confirming this is not "shared/coexisting" access but a **single contested slot**. Whoever logs in most recently evicts whoever held it before (`result: "2"` / `duplicateUser` is the signal for this contention on the losing side's next login attempt).

**This means:** the router isn't checking "is *this* request's `stok` valid" — it's checking "is the device's one global session slot currently occupied." Practical implications:
- A read-only client (this app) doesn't strictly need to authenticate itself if it's willing to rely on someone else (e.g. the user, via the web panel) periodically logging in — but it will get evicted the moment anyone else logs in, including this app's own next restart-and-relogin.
- This app authenticating itself (via the LD/hash flow above) will **kick out** anyone currently using the web panel, and vice versa. This is a real UX collision to design around (e.g. don't auto-login aggressively if the user might be using the panel themselves), not just a footnote.
- Security note: any device on the same network can read status data (SSID, connected devices, LAN IP, SMS unread count, battery) with zero credentials of its own, for as long as *anyone's* session occupies the slot. Worth stating plainly in the README as a property of this firmware.
- ⚠️ Not yet tested: whether eviction is immediate (old session dead on its very next request) or the old session lingers briefly. Worth confirming if precise collision behavior matters to the UX.

**Design decision made:** this app will self-authenticate (fallback/primary) rather than only piggybacking on an externally-created session, to guarantee autonomous operation — accepting the trade-off that it may occasionally evict a manual web-panel session, and vice versa.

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
- `ACCESSIBLE_ID_SUPPORT: true` is confirmed active on this device. Confirmed from source: the `RD`/`AD` request-signing mechanism **is used by this router** — specifically for every `goform_set_cmd_process` POST *except* `LOGIN` and `SET_WEB_LANGUAGE` (this includes `LOGOUT` — see [section 2b](#2b-logout-optional--confirmed-via-source-not-a-core-feature-of-this-project) for the fully-traced formula). It is never used for GET requests. This project's core request surface (LD fetch, login, battery reads) falls entirely outside where RD/AD applies. Relevant to any *other* write operation this project might be extended into (reboot, wifi/SMS/APN settings, etc.) — those remain unimplemented and unverified here.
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

## Implementation Notes (Python/requests-specific, but generalizable)

- Don't manually percent-encode characters (e.g. `%2C` for commas) inside a `params` dict passed to `requests` — it encodes the dict's values itself, so manual encoding gets double-encoded (`%2C` → `%252C`) and silently breaks the `cmd` field parsing. Pass raw values (`"Language,cr_version"`), not pre-encoded ones.
- Send a `Referer` header matching `{base_url}/index.html` on requests — some ZTE firmware is known to reject `goform` requests missing it; browsers send this automatically and invisibly, so it's easy to omit by accident in a script.
- Prefer `requests.Session()` over manually tracking a `stok` string — it handles cookie storage and attachment across requests automatically, removing a whole class of "forgot to attach the cookie" bugs.

---

## Credits / Prior Work

- [teixeluis/zte-lte-modem](https://github.com/teixeluis/zte-lte-modem) — a Home Assistant integration for a different ZTE MiFi model (MF266), documenting the shared `goform` API convention (including the `LD` nonce and `battery_*` field names). Used in this project as an early cross-reference to validate findings before they were confirmed directly against this device's own JS source. Where this document and that repo differ (e.g. device-specific config flags, hash mode), this document's findings take precedence, since they are sourced from the MTN MF935/MF93D's own code rather than the MF266's.

---

## Explicitly Out of Scope (by design)

- Any `goformId` other than `LOGIN` and (optionally) `LOGOUT` (e.g. `REBOOT_DEVICE`, `SHUTDOWN_DEVICE`, wifi/SMS/APN settings) — this project is strictly read-only monitoring, with logout implemented only for completeness.
- The `AD`/`RD` request-signing mechanism as it applies to any write operation *other than* `LOGOUT` (which is documented above) — not implemented or verified for other state-changing POSTs.
