# 02: Hash provisioning helper

**What to build:** a one-shot secure provisioning helper that turns the owner's raw MiFi password into the stored inner hash, so setup is safe and the raw password never persists.

**Blocked by:** 01: Stabilized status reader.

**Status:** ready-for-agent

- [ ] Helper prompts securely with no echo and writes only the derived inner hash to config; raw password is never stored, logged, or retained.
- [ ] Known-vector hash tests cover both the inner password hash and the nonce-bound login hash.
- [ ] Reader from 01 consumes the provisioned value with no changes to modem or monitor callers.
