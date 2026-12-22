"""Diagnostics for HA2Alexa."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_CLIENT_ID, CONF_CLIENT_SECRET
from homeassistant.core import HomeAssistant


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ConfigEntry
) -> dict[str, Any]:
    """Return the settings without credentials."""
    return {
        "data": async_redact_data(entry.data, {CONF_CLIENT_ID, CONF_CLIENT_SECRET}),
        "options": dict(entry.options),
        "can_sync": entry.runtime_data.can_sync,
        "reporting_states": entry.runtime_data.is_reporting_states,
    }
