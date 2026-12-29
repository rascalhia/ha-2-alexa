"""HTTP endpoint called by the AWS Lambda (same URL as core's YAML setup)."""

from __future__ import annotations

from http import HTTPStatus

from aiohttp import web

from homeassistant.components.alexa.smart_home import (
    SMART_HOME_HTTP_ENDPOINT,
    async_handle_message,
)
from homeassistant.components.http import KEY_HASS, HomeAssistantView
from homeassistant.core import Context

from .const import DOMAIN


class ManagedSmartHomeView(HomeAssistantView):
    """Handle Alexa directives using the loaded config entry."""

    url = SMART_HOME_HTTP_ENDPOINT
    name = "api:ha2alexa:smart_home"

    async def post(self, request: web.Request) -> web.Response | bytes:
        """Handle a directive. Requires a Home Assistant token, like core."""
        hass = request.app[KEY_HASS]
        entries = hass.config_entries.async_loaded_entries(DOMAIN)
        if not entries:
            return self.json_message(
                "HA2Alexa is not loaded", HTTPStatus.SERVICE_UNAVAILABLE
            )
        config = entries[0].runtime_data
        message = await request.json()
        response = await async_handle_message(
            hass,
            config,
            message,
            context=Context(user_id=request["hass_user"].id),
        )
        config.activity.async_record(message, response or {})
        return b"" if response is None else self.json(response)
