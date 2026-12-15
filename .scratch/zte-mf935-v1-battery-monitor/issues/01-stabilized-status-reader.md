# 01: Stabilized status reader

**What to build:** an import-safe ZTE connection layer that polls the MiFi once and returns a normalized immutable battery status, so a one-shot read never hangs, never leaks secrets, and never reports "logged out" as 0%.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

- [ ] Module imports with no modem side effects; broken main guard fixed; session cleanup via close and context manager.
- [ ] Every modem request has a 10s timeout; HTTP errors raise before JSON parsing; malformed JSON/HTML maps to a response error, never a raw decode or key error.
- [ ] One combined status poll preferring voltage percent with raw-value fallback; empty values and logged-out indicator produce session-unavailable status, not 0%.
- [ ] Four error types (network, response, auth, session-expired); login result codes handled explicitly with contention backed off politely; re-login bounded with backoff.
- [ ] Config loader with v1 defaults and secret-provider interface reading only the stored inner hash; safe logging rule holds (no password material, nonces, cookies, or full responses).
- [ ] Mocked-transport tests cover login codes, empty values, malformed shapes, timeout, bounded retries, and cleanup; all tests run without hardware.
