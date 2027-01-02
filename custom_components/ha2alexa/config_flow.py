"""Config flow for HA2Alexa."""

from __future__ import annotations

from typing import Any

from homeassistant.components.alexa.const import (
    CONF_ENDPOINT,
    CONF_LOCALE,
    CONF_SUPPORTED_LOCALES,
)
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_CLIENT_ID, CONF_CLIENT_SECRET
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.reload import async_integration_yaml_config
from homeassistant.helpers.selector import (
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)
import voluptuous as vol

from .const import (
    CLIENT_ID_PREFIX,
    CONF_ENTITIES,
    CONF_EXPOSE,
    DEFAULT_ENDPOINT,
    DOMAIN,
    ENDPOINTS,
)
from .exposure import async_entities_from_yaml

REGIONS = {region: url for url, region in ENDPOINTS.items()}


def _clean(value: str | None) -> str | None:
    return (value or "").strip() or None


def _credential_errors(client_id: str | None, secret: str | None) -> dict[str, str]:
    if client_id and not client_id.startswith(CLIENT_ID_PREFIX):
        return {CONF_CLIENT_ID: "invalid_client_id"}
    if bool(client_id) != bool(secret):
        return {"base": "incomplete_credentials"}
    return {}


class HA2AlexaConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle the config flow."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize."""
        self._yaml: dict[str, Any] | None = None
        self._entities: dict[str, dict[str, Any]] = {}

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Offer to import the YAML section when there is one."""
        try:
            config = await async_integration_yaml_config(self.hass, "alexa")
        except FileNotFoundError:
            config = None
        except HomeAssistantError:
            return self.async_abort(reason="invalid_yaml")
        alexa = (config or {}).get("alexa") or {}
        if alexa.get("smart_home"):
            self._yaml = alexa["smart_home"]
            return self.async_show_menu(
                step_id="user", menu_options=["import_yaml", "manual"]
            )
        return await self.async_step_manual()

    async def async_step_import_yaml(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Copy credentials, exposed entities, names and types from YAML."""
        assert self._yaml is not None
        entities = async_entities_from_yaml(self.hass, self._yaml)
        if user_input is None:
            return self.async_show_form(
                step_id="import_yaml",
                data_schema=vol.Schema({}),
                description_placeholders={
                    "count": str(sum(e[CONF_EXPOSE] for e in entities.values()))
                },
            )
        if errors := _credential_errors(
            self._yaml.get(CONF_CLIENT_ID), self._yaml.get(CONF_CLIENT_SECRET)
        ):
            # Keep the devices and only ask for the credentials again
            self._entities = entities
            return self._form(
                "manual",
                {k: v for k, v in self._yaml.items() if "client" not in k},
                errors,
            )
        return self.async_create_entry(
            title="Alexa",
            data={
                CONF_CLIENT_ID: self._yaml.get(CONF_CLIENT_ID),
                CONF_CLIENT_SECRET: self._yaml.get(CONF_CLIENT_SECRET),
                CONF_ENDPOINT: self._yaml.get(CONF_ENDPOINT),
                CONF_LOCALE: self._yaml[CONF_LOCALE],
            },
            options={CONF_ENTITIES: entities},
        )

    def _form(
        self, step_id: str, current: dict[str, Any], errors: dict[str, str]
    ) -> ConfigFlowResult:
        endpoint = current.get(CONF_ENDPOINT) or DEFAULT_ENDPOINT
        return self.async_show_form(
            step_id=step_id,
            errors=errors,
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_LOCALE, default=current[CONF_LOCALE]): (
                        SelectSelector(
                            SelectSelectorConfig(
                                options=list(CONF_SUPPORTED_LOCALES),
                                mode=SelectSelectorMode.DROPDOWN,
                            )
                        )
                    ),
                    vol.Required(CONF_ENDPOINT, default=ENDPOINTS[endpoint]): (
                        SelectSelector(
                            SelectSelectorConfig(
                                options=list(REGIONS), translation_key="endpoint"
                            )
                        )
                    ),
                    vol.Optional(
                        CONF_CLIENT_ID,
                        description={"suggested_value": current.get(CONF_CLIENT_ID)},
                    ): TextSelector(),
                    vol.Optional(CONF_CLIENT_SECRET): TextSelector(
                        TextSelectorConfig(type=TextSelectorType.PASSWORD)
                    ),
                }
            ),
        )

    async def async_step_manual(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the skill settings."""
        locale = f"{self.hass.config.language}-{self.hass.config.country}"
        current: dict[str, Any] = {
            CONF_LOCALE: {"pt": "pt-BR"}.get(
                self.hass.config.language,
                next(
                    (
                        loc
                        for loc in (self.hass.config.language, locale)
                        if loc in CONF_SUPPORTED_LOCALES
                    ),
                    "en-US",
                ),
            )
        }
        errors: dict[str, str] = {}
        if user_input is not None:
            client_id = _clean(user_input.get(CONF_CLIENT_ID))
            secret = _clean(user_input.get(CONF_CLIENT_SECRET))
            errors = _credential_errors(client_id, secret)
            if not errors:
                return self.async_create_entry(
                    title="Alexa",
                    data={
                        CONF_CLIENT_ID: client_id,
                        CONF_CLIENT_SECRET: secret,
                        CONF_ENDPOINT: REGIONS[user_input[CONF_ENDPOINT]],
                        CONF_LOCALE: user_input[CONF_LOCALE],
                    },
                    options={CONF_ENTITIES: self._entities},
                )
            current = user_input | {CONF_ENDPOINT: REGIONS[user_input[CONF_ENDPOINT]]}
        return self._form("manual", current, errors)

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change the skill settings. A blank secret keeps the saved one."""
        entry = self._get_reconfigure_entry()
        current: dict[str, Any] = dict(entry.data)
        errors: dict[str, str] = {}
        if user_input is not None:
            client_id = _clean(user_input.get(CONF_CLIENT_ID))
            secret = _clean(user_input.get(CONF_CLIENT_SECRET))
            if client_id and not secret:
                secret = entry.data.get(CONF_CLIENT_SECRET)
            errors = _credential_errors(client_id, secret)
            if not errors:
                return self.async_update_reload_and_abort(
                    entry,
                    data={
                        CONF_CLIENT_ID: client_id,
                        CONF_CLIENT_SECRET: secret,
                        CONF_ENDPOINT: REGIONS[user_input[CONF_ENDPOINT]],
                        CONF_LOCALE: user_input[CONF_LOCALE],
                    },
                )
            current = user_input | {CONF_ENDPOINT: REGIONS[user_input[CONF_ENDPOINT]]}
        return self._form("reconfigure", current, errors)
