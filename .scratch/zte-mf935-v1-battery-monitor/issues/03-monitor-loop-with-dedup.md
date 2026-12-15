# 03: Monitor loop with dedup

**What to build:** a polling monitor loop that watches battery status and emits each v1 event exactly once until it clears, so the owner gets warned about low battery without spam.

**Blocked by:** 01: Stabilized status reader.

**Status:** ready-for-agent

- [ ] Polls at the configured interval and detects low-while-not-charging, charging started/stopped, full charge, and unreachable/reachable transitions.
- [ ] Low never fires while charging; each condition alerts once until its agreed clearing rule; dedup is in-memory only with restart re-alert documented.
- [ ] Session expiry triggers bounded re-authentication with contention backoff; recoverable errors never stop polling and never surface as 0%.
- [ ] Fake-sink tests with injected status sequences cover all events, clearing rules, suppression, recovery, and backoff without hardware or timers.
