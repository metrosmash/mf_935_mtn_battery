# 04: CLI plus console alert

**What to build:** a one-shot status command and a loop monitor command sharing the same layer and monitor code, so scripts and the owner get safe battery status with no ZTE knowledge.

**Blocked by:** 02: Hash provisioning helper, 03: Monitor loop with dedup.

**Status:** ready-for-agent

- [ ] One-shot status prints safe JSON with only percent, charging, reachability, session availability, and timestamp.
- [ ] Monitor command runs the loop with optional dry-run that evaluates and logs without delivering.
- [ ] Console/desktop alert sits behind the small send interface and is replaceable without touching monitor logic.
- [ ] Single-poller-only operation is documented; tests assert safe output fields and dry-run no-delivery.
