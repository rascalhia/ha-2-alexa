"""Alexa configuration whose exposed entities come from the UI, not from YAML."""

from __future__ import annotations

from http import HTTPStatus
import logging
from typing import Any

from homeassistant.components.alexa.const import (
    CONF_DISPLAY_CATEGORIES,
    CONF_ENDPOINT,
    CONF_ENTITY_CONFIG,
    CONF_FILTER,
    CONF_LOCALE,
)
from homeassistant.components.alexa.entities import ENTITY_ADAPTERS
from homeassistant.components.alexa.smart_home import AlexaConfig
from homeassistant.components.alexa.state_report import (
    async_send_add_or_update_message,
    async_send_delete_message,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    CONF_CLIENT_ID,
    CONF_CLIENT_SECRET,
    CONF_DESCRIPTION,
    CONF_NAME,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entityfilter import FILTER_SCHEMA

from .const import CONF_CATEGORY, CONF_ENTITIES, CONF_EXPOSE

_LOGGER = logging.getLogger(__name__)

SYNC_CHUNK = 50

SYNC_OK = "ok"
SYNC_FAILED = "failed"
SYNC_UNAVAILABLE = "unavailable"


class ManagedAlexaConfig(AlexaConfig):
    """Core Alexa config with exposure, names and types read from the config entry."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Initialize."""
        super().__init__(
            hass,
            {
                CONF_CLIENT_ID: entry.data.get(CONF_CLIENT_ID),
                CONF_CLIENT_SECRET: entry.data.get(CONF_CLIENT_SECRET),
                CONF_ENDPOINT: entry.data.get(CONF_ENDPOINT),
                CONF_LOCALE: entry.data[CONF_LOCALE],
                CONF_FILTER: FILTER_SCHEMA({}),
            },
        )
        self._entities: dict[str, dict[str, Any]] = {}
        self._entity_config: dict[str, dict[str, Any]] = {}
        self.async_load_entities(entry)

    @callback
    def async_load_entities(self, entry: ConfigEntry) -> None:
        """(Re)load the entity settings from the config entry."""
        self._entities = dict(entry.options.get(CONF_ENTITIES, {}))
        self._entity_config = {}
        for entity_id, settings in self._entities.items():
            conf = {}
            if name := settings.get(CONF_NAME):
                conf[CONF_NAME] = name
            if category := settings.get(CONF_CATEGORY):
                conf[CONF_DISPLAY_CATEGORIES] = category
            if description := settings.get(CONF_DESCRIPTION):
                conf[CONF_DESCRIPTION] = description
            self._entity_config[entity_id] = conf

    @property
    def entity_config(self) -> dict[str, Any]:
        """Return names and types per entity."""
        return self._entity_config

    @callback
    def should_expose(self, entity_id: str) -> bool:
        """Expose only what was explicitly selected."""
        return bool(self._entities.get(entity_id, {}).get(CONF_EXPOSE))

    @property
    def exposed_entity_ids(self) -> list[str]:
        """Return the selected entity ids."""
        return [e for e in self._entities if self.should_expose(e)]

    @property
    def can_sync(self) -> bool:
        """Return if Alexa can be told about changes proactively."""
        return bool(self.should_report_state and self.endpoint)

    async def async_sync(self, upsert: list[str], remove: list[str]) -> str:
        """Push added, changed and removed devices to Alexa."""
        if not self.can_sync:
            return SYNC_UNAVAILABLE
        try:
            for send, ids in (
                (async_send_delete_message, remove),
                (async_send_add_or_update_message, upsert),
            ):
                for start in range(0, len(ids), SYNC_CHUNK):
                    response = await send(
                        self.hass, self, ids[start : start + SYNC_CHUNK]
                    )
                    if response.status != HTTPStatus.ACCEPTED:
                        _LOGGER.error(
                            "Alexa refused the device update (HTTP %s): %s",
                            response.status,
                            await response.text(),
                        )
                        return SYNC_FAILED
        except Exception:  # noqa: BLE001 - never lose a saved change to a network error
            _LOGGER.exception("Could not send the device update to Alexa")
            return SYNC_FAILED
        return SYNC_OK


@callback
def async_entities_from_yaml(
    hass: HomeAssistant, smart_home: dict[str, Any]
) -> dict[str, dict[str, Any]]:
    """Turn a validated `alexa: smart_home:` section into entity settings.

    Filters and globs are evaluated by core itself, against what exists now.
    """
    yaml_config = AlexaConfig(hass, smart_home)
    entity_config: dict[str, dict[str, Any]] = smart_home.get(CONF_ENTITY_CONFIG) or {}
    registry = er.async_get(hass)

    candidates = set(hass.states.async_entity_ids())
    candidates.update(e.entity_id for e in registry.entities.values() if not e.disabled)
    candidates.update(entity_config)

    entities: dict[str, dict[str, Any]] = {}
    for entity_id in sorted(candidates):
        if entity_id.split(".", 1)[0] not in ENTITY_ADAPTERS:
            continue
        expose = yaml_config.should_expose(entity_id)
        conf = entity_config.get(entity_id, {})
        if not expose and not conf:
            continue
        settings: dict[str, Any] = {CONF_EXPOSE: expose}
        if name := conf.get(CONF_NAME):
            settings[CONF_NAME] = name
        if category := conf.get(CONF_DISPLAY_CATEGORIES):
            settings[CONF_CATEGORY] = category
        if description := conf.get(CONF_DESCRIPTION):
            settings[CONF_DESCRIPTION] = description
        entities[entity_id] = settings
    return entities
