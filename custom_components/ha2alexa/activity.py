"""What went through the connection with Alexa, to help finding problems."""

from __future__ import annotations

from collections import deque
from datetime import datetime, timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_NAME, STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant, callback
from homeassistant.util import dt as dt_util

from .const import CONF_ACTIVITY, CONF_ENTITIES, CONF_EXPOSE

MAX_COMMANDS = 50
SAVE_INTERVAL = timedelta(hours=1)

# When the last of each happened. Kept over restarts, unlike the commands.
REQUEST = "request"
GRANT = "grant"
GRANT_FAILED = "grant_failed"
ACCEPTED = "accepted"


class Activity:
    """Remember when each part of the connection last worked.

    The commands say when people are home and what they do, so they only live in
    memory. They must not be saved, logged or added to the diagnostics.
    """

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Initialize."""
        self._hass = hass
        self._entry = entry
        self._times: dict[str, str] = dict(entry.options.get(CONF_ACTIVITY, {}))
        self.commands: deque[dict[str, Any]] = deque(maxlen=MAX_COMMANDS)

    def at(self, what: str) -> datetime | None:
        """Return when something last happened."""
        return dt_util.parse_datetime(self._times.get(what, ""))

    @callback
    def async_note(self, what: str) -> None:
        """Remember that something just happened."""
        self._times[what] = dt_util.utcnow().isoformat()
        saved = self._entry.options.get(CONF_ACTIVITY, {}).get(what)
        last = dt_util.parse_datetime(saved or "")
        # Alexa asks for states all the time, which is not worth a write each
        if what != REQUEST or not last or dt_util.utcnow() - last >= SAVE_INTERVAL:
            self.async_save()

    @callback
    def async_forget(self, what: str) -> None:
        """Forget something that no longer matters."""
        if self._times.pop(what, None):
            self.async_save()

    @callback
    def async_save(self) -> None:
        """Keep the times, never the commands, with the config entry."""
        if self._times != self._entry.options.get(CONF_ACTIVITY, {}):
            self._hass.config_entries.async_update_entry(
                self._entry,
                options={**self._entry.options, CONF_ACTIVITY: dict(self._times)},
            )

    @callback
    def async_record(self, request: dict[str, Any], response: dict[str, Any]) -> None:
        """Remember a request from Alexa and how it was answered."""
        self.async_note(REQUEST)
        directive = request.get("directive", {})
        header = directive.get("header", {})
        if header.get("name") == "ReportState":
            return  # Alexa checking on a device, not someone asking for something

        event = response.get("event", {})
        payload = event.get("payload", {})
        command: dict[str, Any] = {
            "at": dt_util.utcnow().isoformat(),
            "action": header.get("name"),
            "result": "ok",
        }
        if endpoint_id := directive.get("endpoint", {}).get("endpointId"):
            entity_id = endpoint_id.replace("#", ".")
            settings = self._entry.options.get(CONF_ENTITIES, {}).get(entity_id, {})
            state = self._hass.states.get(entity_id)
            command["entity_id"] = entity_id
            command["name"] = settings.get(CONF_NAME) or (
                state.name if state else entity_id
            )
            if not settings.get(CONF_EXPOSE):
                command["result"] = "not_exposed"
            elif state is None:
                command["result"] = "missing"
            elif state.state == STATE_UNAVAILABLE:
                # Home Assistant answers that it worked, but nothing happens
                command["result"] = "unavailable"
        elif "endpoints" in payload:
            command["count"] = len(payload["endpoints"])
        elif header.get("name") == "AcceptGrant" and GRANT_FAILED in self._times:
            # Core answers that it worked even when Amazon refused the exchange
            command["result"] = "grant_failed"

        if (
            command["result"] == "ok"
            and event.get("header", {}).get("name") == "ErrorResponse"
        ):
            command["result"] = "error"
            command["detail"] = payload.get("message") or payload.get("type")
        self.commands.appendleft(command)
