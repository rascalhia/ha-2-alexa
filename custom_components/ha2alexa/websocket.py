"""WebSocket API used by the panel."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.components.alexa.entities import (
    AlexaEntity,
    DisplayCategory,
    async_get_entities,
)
from homeassistant.const import CONF_NAME
from homeassistant.core import CoreState, HomeAssistant, callback
from homeassistant.helpers import (
    area_registry as ar,
    config_validation as cv,
    device_registry as dr,
    entity_registry as er,
)
from homeassistant.util import dt as dt_util

from .const import (
    CONF_CATEGORY,
    CONF_ENTITIES,
    CONF_EXPOSE,
    CONF_IGNORED,
    CONF_NEW_SINCE,
    DOMAIN,
    MAX_NAME_LENGTH,
    VOICE_DOMAINS,
)
from .exposure import ManagedAlexaConfig

CATEGORIES = sorted(
    value
    for key, value in vars(DisplayCategory).items()
    if key.isupper() and isinstance(value, str)
)

SYNC_STANDBY = "standby"


@callback
def async_setup(hass: HomeAssistant) -> None:
    """Register the commands."""
    websocket_api.async_register_command(hass, ws_list)
    websocket_api.async_register_command(hass, ws_status)
    websocket_api.async_register_command(hass, ws_connection)
    websocket_api.async_register_command(hass, ws_update)
    websocket_api.async_register_command(hass, ws_sync)


@callback
def _loaded_entry(hass: HomeAssistant, connection, msg):
    entries = hass.config_entries.async_loaded_entries(DOMAIN)
    if not entries:
        connection.send_error(msg["id"], "not_loaded", "HA2Alexa is not loaded")
        return None
    return entries[0]


@callback
def _has_invalid_range(entity: AlexaEntity) -> bool:
    """Return if Alexa would refuse the entity, such as a number with step 0."""
    for interface in entity.interfaces():
        if interface.name() != "Alexa.RangeController":
            continue
        interface.capability_resources()  # core only fills the range in after this
        if limits := (interface.configuration() or {}).get("supportedRange"):
            if (
                limits["precision"] <= 0
                or limits["minimumValue"] >= limits["maximumValue"]
            ):
                return True
    return False


@callback
def _is_gone(hass: HomeAssistant, entity_id: str) -> bool:
    """Return if Home Assistant has no trace of the entity, not even disabled.

    Entities without a unique ID, such as those from YAML, are only known once
    their integration has loaded, so nothing is gone while still starting.
    """
    return (
        hass.state is CoreState.running
        and hass.states.get(entity_id) is None
        and er.async_get(hass).async_get(entity_id) is None
    )


@callback
def _standby(hass: HomeAssistant) -> bool:
    from . import DATA_YAML_ACTIVE  # noqa: PLC0415 - avoid an import cycle

    return hass.data[DATA_YAML_ACTIVE]


@callback
def _status(hass: HomeAssistant, config: ManagedAlexaConfig) -> dict[str, Any]:
    """Return what can change by itself while the panel is open."""
    return {
        "standby": _standby(hass),
        "can_sync": config.can_sync,
        "needs_relink": config.needs_relink,
        "updates_stopped": config.updates_stopped,
        "pending": config.pending_count,
        "refused": sorted(config.refused),
    }


@websocket_api.websocket_command({vol.Required("type"): "ha2alexa/status"})
@websocket_api.require_admin
@callback
def ws_status(hass: HomeAssistant, connection, msg: dict[str, Any]) -> None:
    """Return only the status, which is cheap enough to ask for repeatedly."""
    if (entry := _loaded_entry(hass, connection, msg)) is not None:
        connection.send_result(msg["id"], _status(hass, entry.runtime_data))


@websocket_api.websocket_command({vol.Required("type"): "ha2alexa/connection"})
@websocket_api.require_admin
@callback
def ws_connection(hass: HomeAssistant, connection, msg: dict[str, Any]) -> None:
    """Return how each part of the connection is doing and the last commands."""
    if (entry := _loaded_entry(hass, connection, msg)) is None:
        return
    config = entry.runtime_data
    connection.send_result(
        msg["id"],
        {
            "standby": _standby(hass),
            **config.async_connection(),
            "commands": list(config.activity.commands),
        },
    )


@websocket_api.websocket_command({vol.Required("type"): "ha2alexa/list"})
@websocket_api.require_admin
@callback
def ws_list(hass: HomeAssistant, connection, msg: dict[str, Any]) -> None:
    """Return every entity Alexa supports, plus the saved settings."""
    if (entry := _loaded_entry(hass, connection, msg)) is None:
        return
    config = entry.runtime_data
    saved: dict[str, dict[str, Any]] = entry.options.get(CONF_ENTITIES, {})
    entity_reg, device_reg = er.async_get(hass), dr.async_get(hass)
    area_reg = ar.async_get(hass)
    since = dt_util.parse_datetime(entry.options.get(CONF_NEW_SINCE, ""))
    ignored = set(entry.options.get(CONF_IGNORED, []))

    def _row(entity_id: str) -> dict[str, Any]:
        reg = entity_reg.async_get(entity_id)
        device = (
            device_reg.async_get(reg.device_id) if reg and reg.device_id else None
        )
        area_id = (reg.area_id if reg else None) or (device.area_id if device else None)
        auxiliary = bool(reg and (reg.entity_category or reg.hidden_by))
        area = area_reg.async_get_area(area_id) if area_id else None
        settings = saved.get(entity_id, {})
        return {
            "entity_id": entity_id,
            "area": area.name if area else None,
            "auxiliary": auxiliary,
            "device": (device.name_by_user or device.name) if device else None,
            "created": reg.created_at.isoformat() if reg else None,
            # Anything saved before was already decided on
            "new": bool(
                reg
                and since
                and reg.created_at > since
                and reg.domain in VOICE_DOMAINS
                and not auxiliary
                and entity_id not in saved
                and reg.id not in ignored
            ),
            "expose": bool(settings.get(CONF_EXPOSE)),
            "refused": entity_id in config.refused,
            "name": settings.get(CONF_NAME) or "",
            "category": settings.get(CONF_CATEGORY) or "",
        }

    rows = {}
    unsupported = set()
    for entity in async_get_entities(hass, config):
        if _has_invalid_range(entity):
            unsupported.add(entity.entity_id)
            if not config.should_expose(entity.entity_id):
                continue  # not worth offering, Alexa never accepts it
        entity.entity_conf = {}  # what Alexa would use with nothing customized
        rows[entity.entity_id] = _row(entity.entity_id) | {
            "available": True,
            "default_name": entity.friendly_name(),
            "default_category": (entity.default_display_categories() or ["OTHER"])[0],
        }
        if entity.entity_id in unsupported:
            rows[entity.entity_id]["refused"] = True
    for entity_id in saved:
        if entity_id not in rows and entity_id not in unsupported:
            rows[entity_id] = _row(entity_id) | {
                "available": False,
                "gone": _is_gone(hass, entity_id),
                "default_name": entity_id,
                "default_category": "OTHER",
            }

    connection.send_result(
        msg["id"],
        {
            **_status(hass, config),
            "has_credentials": config.supports_auth,
            "categories": CATEGORIES,
            "entities": sorted(
                rows.values(), key=lambda r: (r["default_name"].lower(), r["entity_id"])
            ),
        },
    )


@websocket_api.websocket_command(
    {
        vol.Required("type"): "ha2alexa/update",
        vol.Required("changes"): {
            cv.entity_id: vol.Schema(
                {
                    vol.Optional(CONF_EXPOSE): bool,
                    vol.Optional(CONF_NAME): vol.All(
                        str, vol.Strip, vol.Length(max=MAX_NAME_LENGTH)
                    ),
                    vol.Optional(CONF_CATEGORY): vol.In(["", *CATEGORIES]),
                }
            )
        },
        vol.Optional("forget", default=[]): [cv.entity_id],
        vol.Optional("ignore", default=[]): [cv.entity_id],
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_update(hass: HomeAssistant, connection, msg: dict[str, Any]) -> None:
    """Save changes and push only what changed to Alexa.

    What to forget is only dropped if it is gone from Home Assistant. Otherwise it
    is kept and reported back.
    """
    if (entry := _loaded_entry(hass, connection, msg)) is None:
        return
    entities = {k: dict(v) for k, v in entry.options.get(CONF_ENTITIES, {}).items()}
    changed: list[str] = []

    for entity_id, change in msg["changes"].items():
        before = entities.get(entity_id, {CONF_EXPOSE: False})
        after = {k: v for k, v in (before | change).items() if v != ""}
        if after == before:
            continue
        entities[entity_id] = after
        if after[CONF_EXPOSE] or before[CONF_EXPOSE]:
            changed.append(entity_id)

    kept: list[str] = []
    for entity_id in msg["forget"]:
        if entity_id not in entities:
            continue
        if not _is_gone(hass, entity_id):
            kept.append(entity_id)
        elif entities.pop(entity_id).get(CONF_EXPOSE):
            changed.append(entity_id)

    options = {**entry.options, CONF_ENTITIES: entities}
    if msg["ignore"]:
        registry = er.async_get(hass)
        ignored = set(entry.options.get(CONF_IGNORED, []))
        ignored.update(
            reg.id for e in msg["ignore"] if (reg := registry.async_get(e)) is not None
        )
        existing = {reg.id for reg in registry.entities.values()}
        options[CONF_IGNORED] = sorted(ignored & existing)
    hass.config_entries.async_update_entry(entry, options=options)
    config = entry.runtime_data
    config.async_load_entities(entry)

    if _standby(hass):
        config.async_queue(changed)  # sent once YAML is out of the way
        sync = SYNC_STANDBY
    else:
        sync = await config.async_sync(changed)
    missing = config.async_missing([e for e in changed if config.should_expose(e)])
    connection.send_result(msg["id"], {"sync": sync, "missing": missing, "kept": kept})


@websocket_api.websocket_command({vol.Required("type"): "ha2alexa/sync"})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_sync(hass: HomeAssistant, connection, msg: dict[str, Any]) -> None:
    """Send every exposed device to Alexa again."""
    if (entry := _loaded_entry(hass, connection, msg)) is None:
        return
    config = entry.runtime_data
    exposed = config.exposed_entity_ids
    sync = SYNC_STANDBY if _standby(hass) else await config.async_sync(exposed)
    connection.send_result(
        msg["id"], {"sync": sync, "missing": config.async_missing(exposed)}
    )
