# 03: Tray packaging and docs

**What to build:** dependency, entrypoint, and run documentation for the tray
frontend, so the owner can install and autostart it on Windows.

**Blocked by:** 02 (needs the working app).

**Status:** resolved

## Answer

Added `pillow==13.0.0` and `pystray==0.19.5` to `requirements.txt`,
`python -m tray.app` entrypoint verified import-clean, and Readme documents
the tray launch plus single-poller rule. Full suite: 32 passed.

- [ ] Add `pystray` + `Pillow` to `requirements.txt`; keep modem deps pinned.
- [ ] `python -m tray.app` works with `src/` on the path; smoke-tested import
  without touching the modem.
- [ ] `Readme.md` documents install, `.env` provisioning, tray launch,
  single-poller rule (tray OR `cli monitor`, never both), and Startup-folder
  autostart steps.
- [ ] Full mocked test suite passes; no live-modem tests added.
