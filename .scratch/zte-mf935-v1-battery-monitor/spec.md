## Problem Statement

I own an MTN ZTE MF935 MiFi and I want to know when its battery is low without constantly opening the web panel. The device holds a single global authenticated session, so naive polling from multiple apps evicts whoever holds the session. The current code is an exploration script: it returns raw HTTP responses, runs modem calls at import time, has a broken `__main__` guard, no request timeouts, no structured errors, and cannot distinguish "logged out" from "0%". I need one small read-only monitor that polls safely, warns once when the battery is low and not charging, and exposes a stable status that a shell app — and later a dashboard or Firefox extension — can reuse.

## Solution

Ship a v1 read-only monitor with a single polling owner. A ZTE adapter module owns authentication, session recovery, and battery polling, and returns a normalized immutable battery status. A monitor loop detects low, charging, full-charge, and reachability transitions with in-memory deduplication. A console alert plus a CLI with one-shot status and long-running monitor commands expose the result. Secrets stay in `.env` as the inner password hash behind a provider interface, so keyring can replace it later without touching modem or monitor logic.

## User Stories

1. As a MiFi owner, I want a one-shot battery status read, so that I can check charge without opening the web panel.
2. As a MiFi owner, I want continuous monitoring at a configurable interval, so that I do not have to poll manually.
3. As a MiFi owner, I want a low-battery warning only when not charging, so that I am not nagged while plugged in.
4. As a MiFi owner, I want each low-battery condition to alert once until it clears, so that I am not spammed every minute.
5. As a MiFi owner, I want a charging-started notice, so that I know the charger connected.
6. As a MiFi owner, I want a charging-stopped notice, so that I catch an accidental unplug.
7. As a MiFi owner, I want a full-charge notice, so that I can unplug the MiFi.
8. As a MiFi owner, I want modem-unreachable and reachable-again notices, so that I know when polling is blind versus recovered.
9. As a MiFi owner, I want empty battery values treated as session-unavailable rather than 0%, so that I never panic over a false empty reading.
10. As a MiFi owner, I want automatic re-login after session expiry with bounded retries, so that monitoring recovers without hammering the 5-attempt lockout.
11. As a web-panel user, I want session contention handled politely with backoff, so that the monitor does not aggressively evict a manual session in a loop.
12. As a MiFi owner, I want one-shot status and continuous monitor documented as mutually exclusive in v1, so that I do not cause self-eviction by running two pollers.
13. As a CLI user, I want one-shot status to print safe JSON, so that scripts can consume percent, charging, and reachability without ZTE knowledge.
14. As a CLI user, I want a dry-run monitor mode, so that I can verify event detection without sending real notifications.
15. As a security-conscious owner, I want raw passwords never stored or logged, so that a leaked config file or log does not expose credentials.
16. As a security-conscious owner, I want a one-shot provisioning helper that prompts securely and stores only the inner hash, so that setup is safe and repeatable.
17. As a future keyring adopter, I want secrets behind a provider interface, so that swapping the config-file provider for keyring does not rewrite modem or monitor code.
18. As a frontend builder, I want an importable status function returning only safe fields, so that a shell app, dashboard, or extension never sees nonces, hashes, cookies, or full responses.
19. As an operator, I want configurable host, port, protocol, intervals, thresholds, timeout, and retry budget, so that v1 defaults can be tuned without code changes.
20. As an operator, I want request timeouts on every modem call, so that a hung MiFi does not hang the monitor forever.
21. As an operator, I want structured network, response, auth, and session errors instead of raw decode or key errors, so that failures are diagnosable and monitor logic can branch correctly.
22. As a maintainer, I want imports with no modem side effects and clean session close, so that tests and CLI startup are safe and leak-free.
23. As a maintainer, I want mocked tests covering hashes, login codes, malformed JSON, expiry recovery, and event transitions, so that v1 behavior is verified without hardware.

## Implementation Decisions

- Build a small flat v1 layout under one modem package: config loader, secret provider, ZTE adapter, battery and monitor logic, CLI entry point, plus a top-level inner-hash provisioning helper. Do not introduce a device factory, base modem abstraction, repository, or persistence layer in v1.
- The ZTE adapter is the sole modem speaker. It owns one shared HTTP session, default headers, timeouts, JSON validation, nonce fetch, login hash, single status poll, error mapping, believed session state, bounded re-authentication, contention backoff, and session cleanup via close and context-manager support.
- Status polling uses one combined read requesting battery value, voltage percent, charging flag, and login info together, preferring voltage percent with fallback to raw battery value.
- Normalize every poll into an immutable battery status. From the grilled-plan prototype, the decision-rich shape is:

```python
@dataclass(frozen=True)
class BatteryStatus:
    percent: int | None
    charging: bool | None
    reachable: bool
    session_available: bool
    updated_at: datetime
```

Absent percent and charging is distinct from zero or not-charging and means the modem is unreachable or the session is unavailable.

- Authentication uses the device-verified double SHA-256 flow: the inner hash is `SHA256(raw password)` upper-hex stored as `INNER_HASH`; the login password is `SHA256(inner hash + LD)` upper-hex computed in memory per login. The raw password exists only transiently inside the provisioning helper.
- Config defaults agreed during grilling: host `192.168.0.1`, port `80`, protocol `http`, poll interval 60 seconds, low threshold 20%, full threshold 95%, request timeout 10 seconds, max login retries 3 with backoff.
- Error taxonomy is four types: network, response, auth, and session-expired. Only session-expired triggers bounded re-login; contention is treated as polite backoff with unavailable status, not an auth failure or battery failure.
- Event set is fixed for v1 with explicit clearing rules: low clears on charging or rising above threshold; full clears on falling below threshold; charging and reachability clear on the opposite transition. Deduplication is in-memory only; restart re-alert is accepted and documented.
- Alerting is a small send-event-with-status interface with a console and desktop notification implementation first. Dry-run mode evaluates and logs without delivering.
- Safe logging rule: logs and CLI output may contain percent, charging, reachability, session availability, event names, and timestamps only. Never log or return raw password, inner hash, nonces, cookies, or full device responses.
- CLI contract is a one-shot status command printing safe status JSON and a monitor command running the loop with optional dry-run, both sharing the same layer and monitor code.
- V1 runs a single poller at a time because of the single global session slot; concurrent polling or frontends logging in independently are explicitly unsupported in v1.

## Testing Decisions

- A good test asserts external behavior and emitted events, not implementation details: given a mocked transport or poll sequence, the monitor emits the right event once, maps errors to the right taxonomy, and recovers or backs off as specified.
- Test the ZTE adapter boundary via mocked HTTP transport: login success, failure, contention, lockout, and unknown codes; empty battery values; logged-out indicators; malformed JSON and HTML; timeout behavior; bounded retries; session cleanup.
- Test hash derivation against known vectors for both the inner password hash and the nonce-bound login hash.
- Test the monitor loop via injected status sequences and a fake alert sink: low battery with charging on and off, charging start and stop, full-charge threshold and clearing, unreachable and recovery, repeated low suppression, and restart-state acceptance.
- Prior art is currently absent — no test suite exists — so establish mocked-transport tests as the pattern; no live-modem tests are required for v1.

## Out of Scope

- SQLite or file persistence, restart recovery, CSV export.
- Local HTTP or IPC status service.
- Shell dashboard beyond the CLI, web dashboard, Firefox extension.
- Email, Telegram, webhook, or push adapters.
- Second modem support, device factory, base modem abstraction, repository layer.
- Automatic logout during normal monitoring.
- Keyring implementation itself — only the provider interface plus the config-file provider and provisioning helper are v1.
- Precise session idle-versus-absolute timeout characterization, nonce reuse window, retry-versus-lockout counter behavior, Referer enforcement proof, and login result 5 root cause.

## Further Notes

- Current code has a syntax error in the main guard, executes modem calls at import scope in the prototype, returns raw responses instead of normalized status, lacks timeouts and structured errors, and treats some login outcomes as generic failures. This spec replaces that behavior rather than patching it in place.
- The single global session slot is the dominant constraint: it justifies the single-poller rule, the contention backoff, and deferring multi-frontend direct modem access until a shared local status service exists.
- Keep the monitor read-only: no reboot, Wi-Fi, SMS, APN, or other state-changing operations beyond login for reads and optional manual logout.
- No GLOSSARY.md or ADRs exist yet, so domain vocabulary follows the grilled todo plan and API.md; a future domain-modeling pass can record terms lazily when genuinely resolved.
