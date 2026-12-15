# 01: Stabilized status reader

**What to build:** an import-safe ZTE connection layer that polls the MiFi once and returns a normalized immutable battery status, so a one-shot read never hangs, never leaks secrets, and never reports "logged out" as 0%.

**Blocked by:** None (can start immediately).

**Status:** resolved

- [x] Module imports with no modem side effects; broken main guard fixed; session cleanup via close and context manager.
- [x] Every modem request has a 10s timeout; HTTP errors raise before JSON parsing; malformed JSON/HTML maps to a response error, never a raw decode or key error.
- [x] One combined status poll preferring voltage percent with raw-value fallback; empty values and logged-out indicator produce session-unavailable status, not 0%.
- [x] Four error types (network, response, auth, session-expired); login result codes handled explicitly with contention backed off politely; re-login bounded with backoff.
- [x] Config loader with v1 defaults and secret-provider interface reading only the stored inner hash; safe logging rule holds (no password material, nonces, cookies, or full responses).
- [x] Mocked-transport tests cover login codes, empty values, malformed shapes, timeout, bounded retries, and cleanup; all tests run without hardware.

## Answer

Implemented in `src/modem/` as `battery.py` (frozen `BatteryStatus`), `errors.py` (four error types), `config.py` (v1 defaults + env loader), `secrets.py` (`SecretProvider` + `EnvSecretProvider`), `zte_mf935.py` (`ZteMf935` with safe transport, login, logout, bounded session recovery, normalization, close/context), and trimmed `password_utils.py` (only the two live SHA-256 hash functions). 13 mocked tests pass. Key decision during implementation: wrong-password results fail fast with `ModemAuthError` instead of retrying, to avoid burning the 5-attempt lockout; only session-expiry triggers bounded re-login, and contention backs off immediately. Legacy `modem_connection_layer.py` prototype and scratch `test.py` removed after porting the logout flow (`device-version → RD → AD → LOGOUT → status check`) into `ZteMf935.logout()`; Readme run instructions updated to the test suite.
