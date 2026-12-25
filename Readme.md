# ZTE MF935 Battery Monitor

A small read-only monitor for the MTN Nigeria variant of the ZTE MF935/MF93D MiFi.
It will periodically connect to the MiFi, read its battery status, remember the
previous state, and notify me when something important changes.

This project is based on the device-specific API research in [API.md](API.md).
Credits to [teixeluis/zte-lte-modem](https://github.com/teixeluis/zte-lte-modem)
for the related ZTE API reference that helped with the initial investigation.

## Project goals

The first useful version should:

1. Log in to the MiFi using the `LD` nonce and the device's double-SHA256 login flow.
2. Poll the battery percentage and charging state at a configurable interval.
3. Persist the last known reading and alert history so a restart does not lose context.
4. Detect useful events, such as:
	 - battery becoming low while the MiFi is not charging;
	 - charging starting or stopping;
	 - the battery reaching a configurable full-charge threshold;
	 - the MiFi becoming unreachable or the login session expiring.
5. Send notifications through a replaceable alert channel chosen by the user.
6. Keep the monitor read-only: it must not reboot the MiFi or change Wi-Fi, SMS,
	 APN, or other device settings.

## Proposed design

```text
Configuration and credentials
						|
						v
MiFi connection layer -> battery status snapshot -> persistence
																			|
																			v
															event detection
																			|
																			v
															alert adapter(s)
```

The connection layer is responsible for authentication, session recovery, and
reading the device. The monitor should turn each response into a small normalized
snapshot, for example:

```text
timestamp, battery_percent, charging, reachable, session_ok
```

Persistence can start with SQLite because it is built into Python and is enough
for one MiFi. A later version could add a CSV export or another storage backend
without changing the polling logic.

Alerts should use an adapter interface so the first channel can be replaced easily.
Possible channels include desktop notifications, email, Telegram, or a webhook.
The initial implementation should choose one channel and keep the others as
follow-up options.

## Current status

- The MF935 API endpoints and authentication flow are documented in [API.md](API.md).
- The Python modem connection layer can request device data, fetch login nonces,
	calculate the login hash, and read battery fields.
- The monitor loop, event detection, and console and desktop alerts are
	implemented; persistent reading and alert history are not.
- Development credentials currently use `.env` and a stored password hash. Move
	secrets to [keyring](https://pypi.org/project/keyring/) before treating this as
	a long-running or shared installation.

## Important device limitations

- This documentation targets the MTN-branded MF935/MF93D. Other MF935 variants
	may use different fields or authentication settings.
- The router exposes one global authenticated session. Logging in from this
	monitor can evict a session currently open in the web panel, and the reverse
	can also happen.
- Battery reads return an empty value when the session has expired. That must be
	handled as a session error, not as zero percent.
- The monitor should avoid logging passwords, hashes, cookies, or the full status
	response because the API can expose other sensitive network information.

## Suggested configuration

The eventual configuration should make these values explicit:

```text
MIFI_HOST=192.168.0.1
MIFI_PORT=80
POLL_INTERVAL_SECONDS=60
LOW_BATTERY_PERCENT=20
FULL_BATTERY_PERCENT=95
STATE_DATABASE=./data/mifi-monitor.sqlite3
ALERT_CHANNEL=desktop   # desktop, email, telegram, or webhook
```

The MiFi password should come from a secret store or environment variable and
should never be committed to the repository.

## Roadmap

1. Refactor the connection layer to use one `requests.Session` and structured
	 response handling.
2. Add a `BatterySnapshot` model and a polling loop with timeout/retry behavior.
3. Add SQLite persistence for readings and emitted events.
4. Add threshold and state-transition detection with duplicate-alert suppression.
5. Implement one notification adapter and a dry-run mode for testing.
6. Add tests using mocked API responses, including expired sessions and a charging
	 battery that should not trigger a low-battery alert.

## Running the current code

From the repo root, with the virtual environment active:

```powershell
pip install -r requirements.txt
python -m pytest -q
```

The shared modem implementation is in `packages/mifi-core`, with product
sources and their focused tests in `products/terminal` and `products/desktop`.

Provision the inner hash once (prompts securely, never stores the password):

```powershell
python tools\provision_inner_hash.py
```

The repository is organized as a shared modem core plus separate terminal and
desktop products. Set the source paths before running either product. Do not
run `status` and `monitor` at the same time — the MiFi holds one global session
and concurrent pollers evict each other:

```powershell
$env:PYTHONPATH = "packages\mifi-core\src;products\terminal\src"
python -m mifi_terminal.cli status
python -m mifi_terminal.cli monitor --dry-run
```

## Desktop product

A small floating pill window shows the battery percent at a glance, with a
tray icon alongside it. Both share one poller. Toasts fire on low battery,
full charge, and unreachable/reachable transitions.

```powershell
$env:PYTHONPATH = "packages\mifi-core\src;products\desktop\src"
b_alert_env\Scripts\python.exe -m mifi_desktop.app
```

The pill is a normal window: drag it anywhere and leave it visible while you
work (scrolling included). Colors: green charging, amber low and not charging,
grey unreachable or no session. Close the window (X), Quit from the tray
menu, or `Ctrl+C` in the terminal — all three stop the poller and close
everything.

Run this app **or** `python -m mifi_terminal.cli monitor`, never both — the MiFi
holds one global session and concurrent pollers evict each other. `status`
one-shots are fine for debugging but do not loop them alongside the app.
Stop either one with `Ctrl+C`, or quit from the tray menu.

Menu: Refresh now, Pause 30 min, Quit. Thresholds stay in `.env`
(`LOW_BATTERY_PERCENT`, `FULL_BATTERY_PERCENT`). To autostart on Windows, drop
a shortcut launching `python -m mifi_desktop.app` into the Startup folder.