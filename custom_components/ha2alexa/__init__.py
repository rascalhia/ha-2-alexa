"""HA2Alexa: choose in the UI what a self-hosted Alexa skill can see."""

from __future__ import annotations

import logging
from pathlib import Path

from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_HOMEASSISTANT_STOP
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers import (
    config_validation as cv,
    entity_registry as er,
    issue_registry as ir,
)
from homeassistant.helpers.typing import ConfigType
from homeassistant.util import dt as dt_util
from homeassistant.util.hass_dict import HassKey

from . import websocket
from .const import (
    CONF_ENTITIES,
    CONF_NEW_SINCE,
    DOMAIN,
    ISSUE_YAML,
    PANEL_URL_PATH,
    STATIC_URL,
)
from .exposure import ManagedAlexaConfig
from .http import ManagedSmartHomeView

_LOGGER = logging.getLogger(__name__)

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

type HA2AlexaConfigEntry = ConfigEntry[ManagedAlexaConfig]

# True while core's own `alexa: smart_home:` answers the Lambda. Only a restart
# changes that, so it is read once.
DATA_YAML_ACTIVE: HassKey[bool] = HassKey(f"{DOMAIN}_yaml_active")
DATA_VIEW_REGISTERED: HassKey[bool] = HassKey(f"{DOMAIN}_view_registered")

PANEL_FILE = "ha2alexa-panel.js"
RENAME_SYNC_DELAY = 10


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Set up what lives as long as Home Assistant runs."""
    hass.data[DATA_YAML_ACTIVE] = "smart_home" in (config.get("alexa") or {})
    websocket.async_setup(hass)
    await hass.http.async_register_static_paths(
        [
            StaticPathConfig(
                STATIC_URL, str(Path(__file__).parent / "frontend"), cache_headers=False
            )
        ]
    )
    return True


async def async_setup_entry(hass: HomeAssistant, entry: HA2AlexaConfigEntry) -> bool:
    """Set up from a config entry."""
    if CONF_NEW_SINCE not in entry.options:
        # What is already there when this starts counting is not new
        hass.config_entries.async_update_entry(
            entry,
            options={**entry.options, CONF_NEW_SINCE: dt_util.utcnow().isoformat()},
        )
    alexa_config = ManagedAlexaConfig(hass, entry)
    await alexa_config.async_initialize()
    entry.runtime_data = alexa_config

    if hass.data[DATA_YAML_ACTIVE]:
        # Two owners of one URL would be ambiguous: stay on standby until the
        # YAML section is gone, and tell the user what to do.
        ir.async_create_issue(
            hass,
            DOMAIN,
            ISSUE_YAML,
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key=ISSUE_YAML,
        )
    else:
        ir.async_delete_issue(hass, DOMAIN, ISSUE_YAML)
        if not hass.data.get(DATA_VIEW_REGISTERED):
            hass.http.register_view(ManagedSmartHomeView())
            hass.data[DATA_VIEW_REGISTERED] = True
        alexa_config.async_update_refused_issue()
        alexa_config.async_schedule_retry()
        if alexa_config.can_sync:
            try:
                if alexa_config.should_report_state:
                    await alexa_config.async_enable_proactive_mode()
                else:
                    await alexa_config.async_recover()
            except Exception:  # noqa: BLE001 - voice control works without it
                _LOGGER.exception("Could not enable state reporting to Alexa")

    # Changes with the file, so browsers never keep an old panel after an update
    panel = Path(__file__).parent / "frontend" / PANEL_FILE
    stamp = int((await hass.async_add_executor_job(panel.stat)).st_mtime)
    await panel_custom.async_register_panel(
        hass,
        frontend_url_path=PANEL_URL_PATH,
        webcomponent_name="ha2alexa-panel",
        sidebar_title="Alexa",
        sidebar_icon="mdi:account-voice",
        module_url=f"{STATIC_URL}/{PANEL_FILE}?v={stamp}",
        require_admin=True,
        config_panel_domain=DOMAIN,
    )

    @callback
    def _stopping(_: Event) -> None:
        alexa_config.activity.async_save()

    entry.async_on_unload(
        hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, _stopping)
    )

    @callback
    def _entity_renamed(event: Event[er.EventEntityRegistryUpdatedData]) -> None:
        """Keep name and type when an exposed entity gets a new entity_id."""
        old_id = event.data.get("old_entity_id")
        new_id = event.data["entity_id"]
        entities = dict(entry.options.get(CONF_ENTITIES, {}))
        if not old_id or old_id not in entities:
            return
        entities[new_id] = entities.pop(old_id)
        exposed = alexa_config.should_expose(old_id)
        hass.config_entries.async_update_entry(
            entry, options={**entry.options, CONF_ENTITIES: entities}
        )
        alexa_config.async_load_entities(entry)
        if exposed:
            # Alexa derives the device id from entity_id, so this is a swap
            alexa_config.async_queue([old_id, new_id])
            if not hass.data[DATA_YAML_ACTIVE]:
                # The new state only shows up a moment after the registry change
                alexa_config.async_schedule_retry(RENAME_SYNC_DELAY)

    entry.async_on_unload(
        hass.bus.async_listen(er.EVENT_ENTITY_REGISTRY_UPDATED, _entity_renamed)
    )
    return True


async def async_unload_entry(hass: HomeAssistant, entry: HA2AlexaConfigEntry) -> bool:
    """Unload the config entry."""
    await entry.runtime_data.async_disable_proactive_mode()
    entry.runtime_data.async_deinitialize()
    frontend.async_remove_panel(hass, PANEL_URL_PATH)
    return True


async def async_remove_entry(hass: HomeAssistant, entry: HA2AlexaConfigEntry) -> None:
    """Clear the repair issue with the entry."""
    ir.async_delete_issue(hass, DOMAIN, ISSUE_YAML)
