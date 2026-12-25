import logging
from datetime import datetime, timezone

import requests

from .battery import BatteryStatus
from .errors import ModemAuthError, ModemNetworkError, ModemResponseError, SessionExpiredError
from .password_utils import calculate_ad, hash_password

logger = logging.getLogger(__name__)


class ZteMf935:
    def __init__(self, protocol: str, host: str, port: str, inner_hash: str, timeout_seconds: int = 10,
                 max_login_retries: int = 3):
        self.url = f"{protocol}://{host}:{port}"
        self.inner_hash = inner_hash
        self.timeout_seconds = timeout_seconds
        self.max_login_retries = max_login_retries
        self.session_logged_in = False
        self.session = requests.Session()
        self.session.headers.update(
            {
                "Referer": f"{self.url}/index.html",
                "Host": f"{host}:{port}",
                "Accept": "Application/json,text/javascript, */*; q=0.01",
            }
        )

    def close(self):
        self.session.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()
        return False

    def _get_json(self, path: str, params: dict):
        try:
            response = self.session.get(self.url + path, params=params, timeout=self.timeout_seconds)
        except requests.HTTPError as exc:
            raise ModemResponseError("bad modem response") from exc
        except requests.RequestException as exc:
            raise ModemNetworkError("modem unreachable") from exc
        try:
            response.raise_for_status()
        except requests.RequestException as exc:
            raise ModemResponseError("bad modem response") from exc
        try:
            data = response.json()
        except ValueError as exc:
            raise ModemResponseError("bad modem response") from exc
        if not isinstance(data, dict):
            raise ModemResponseError("bad modem response")
        return data

    def _post_json(self, path: str, data: dict, extra_headers: dict | None = None):
        try:
            response = self.session.post(
                self.url + path, data=data, headers=extra_headers, timeout=self.timeout_seconds
            )
        except requests.HTTPError as exc:
            raise ModemResponseError("bad modem response") from exc
        except requests.RequestException as exc:
            raise ModemNetworkError("modem unreachable") from exc
        try:
            response.raise_for_status()
        except requests.RequestException as exc:
            raise ModemResponseError("bad modem response") from exc
        try:
            payload = response.json()
        except ValueError as exc:
            raise ModemResponseError("bad modem response") from exc
        if not isinstance(payload, dict):
            raise ModemResponseError("bad modem response")
        return payload

    def login(self) -> None:
        ld_data = self._get_json("/goform/goform_get_cmd_process", {"isTest": "false", "cmd": "LD"})
        ld = ld_data.get("LD")
        if not ld or not isinstance(ld, str):
            raise ModemResponseError("bad modem response")
        result = self._post_json(
            "/goform/goform_set_cmd_process",
            {"isTest": "false", "goformId": "LOGIN", "password": hash_password(self.inner_hash, ld)},
            extra_headers={"Origin": self.url},
        ).get("result")
        if result in ("0", "4"):
            self.session_logged_in = True
            logger.info("modem login succeeded")
            return
        if result == "2":
            logger.info("modem session held elsewhere; backing off")
            raise SessionExpiredError("session held elsewhere")
        raise ModemAuthError("modem login failed")

    def logout(self) -> bool:
        versions = self._get_json(
            "/goform/goform_get_cmd_process",
            {"isTest": "false", "multi_data": "1", "cmd": "Language,cr_version,wa_inner_version"},
        )
        cr_version = versions.get("cr_version")
        wa_inner_version = versions.get("wa_inner_version")
        rd = self._get_json("/goform/goform_get_cmd_process", {"isTest": "false", "cmd": "RD"}).get("RD")
        if not cr_version or not wa_inner_version or not rd:
            raise ModemResponseError("bad modem response")
        ad = calculate_ad(cr_version, wa_inner_version, rd)
        self._post_json(
            "/goform/goform_set_cmd_process",
            {"isTest": "false", "goformId": "LOGOUT", "AD": ad},
            extra_headers={"Origin": self.url},
        )
        status = self._get_json("/goform/goform_get_cmd_process", {"cmd": "loginfo"})
        logged_out = status.get("loginfo") != "ok"
        self.session_logged_in = not logged_out and self.session_logged_in
        if logged_out:
            logger.info("modem logout succeeded")
        return logged_out

    def get_battery_status(self) -> BatteryStatus:
        attempts = 0
        while True:
            data = self._get_json(
                "/goform/goform_get_cmd_process",
                {"isTest": "false", "multi_data": "1", "cmd": "battery_value,battery_vol_percent,battery_charging,loginfo"},
            )
            if data.get("loginfo") == "ok":
                percent = self._parse_percent(data.get("battery_vol_percent") or data.get("battery_value"))
                charging = self._parse_charging(data.get("battery_charging"))
                if percent is None:
                    return BatteryStatus(None, charging, True, False, datetime.now(timezone.utc))
                return BatteryStatus(percent, charging, True, True, datetime.now(timezone.utc))
            attempts += 1
            if attempts > self.max_login_retries:
                logger.info("session unavailable after bounded retries")
                return BatteryStatus(None, None, True, False, datetime.now(timezone.utc))
            try:
                self.login()
            except SessionExpiredError:
                logger.info("session contention; backing off")
                return BatteryStatus(None, None, True, False, datetime.now(timezone.utc))

    @staticmethod
    def _parse_percent(value) -> int | None:
        if value is None or value == "":
            return None
        try:
            percent = int(str(value))
        except (TypeError, ValueError):
            raise ModemResponseError("bad modem response")
        if not 0 <= percent <= 100:
            raise ModemResponseError("bad modem response")
        return percent

    @staticmethod
    def _parse_charging(value):
        if value is None or value == "":
            return None
        text = str(value)
        if text == "1":
            return True
        if text == "0":
            return False
        raise ModemResponseError("bad modem response")
