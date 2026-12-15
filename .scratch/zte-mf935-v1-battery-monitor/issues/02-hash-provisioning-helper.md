# 02: Hash provisioning helper

**What to build:** a one-shot secure provisioning helper that turns the owner's raw MiFi password into the stored inner hash, so setup is safe and the raw password never persists.

**Blocked by:** 01: Stabilized status reader.

**Status:** resolved

- [x] Helper prompts securely with no echo and writes only the derived inner hash to config; raw password is never stored, logged, or retained.
- [x] Known-vector hash tests cover both the inner password hash and the nonce-bound login hash.
- [x] Reader from 01 consumes the provisioned value with no changes to modem or monitor callers.

## Answer

Added `derive_inner_hash()` to `password_utils.py` as a named, tested seam; added `src/modem/provision.py` with `provision()` (getpass prompt, hash-only write, password cleared in `finally`); added repo-root `provision_inner_hash.py` thin entrypoint. Tests: `test_hash_vectors.py` (NIST `abc` vector, login-hash binding, distinctness) and `test_provisioning.py` (getpass prompt asserted, raw password absent from file and stdout, hash written). 17 tests pass total.
