"""Alexa configuration whose exposed entities come from the UI, not from YAML."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from datetime import datetime, timedelta
from http import HTTPStatus
import logging
from typing import Any

from homeassistant.components.alexa import ALEXA_ENTITY_SCHEMA
from homeassistant.components.alexa.const import (
    CONF_DISPLAY_CATEGORIES,
    CONF_ENDPOINT,
    CONF_ENTITY_CONFIG,
    CONF_FILTER,
    CONF_LOCALE,
    STORAGE_REFRESH_TOKEN,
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
from homeassistant.core import CALLBACK_TYPE, CoreState, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er, issue_registry as ir
from homeassistant.helpers.entityfilter import FILTER_SCHEMA
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.json import json_dumps
from homeassistant.util import dt as dt_util

from .activity import ACCEPTED, GRANT, GRANT_FAILED, REQUEST, Activity
from .const import (
    CONF_CATEGORY,
    CONF_ENTITIES,
    CONF_EXPOSE,
    CONF_PENDING,
    CONF_REFUSED,
    DOMAIN,
    ISSUE_REFUSED,
    ISSUE_UPDATES,
    PANEL_LINK,
)

_LOGGER = logging.getLogger(__name__)

SYNC_CHUNK = 50
RECOVER_INTERVAL = 300
RETRY_FIRST = 60
RETRY_MAX = 3600
RETRY_AFTER_LINK = 10
# Core does not tell a network failure from a refused renewal, so only a long
# one is worth telling the user about.
RENEWAL_GRACE = timedelta(hours=1)
MAX_LISTED = 10
# Alexa asks for states every now and then, so a longer silence is suspicious
QUIET_AFTER = timedelta(days=1)

SYNC_OK = "ok"
SYNC_FAILED = "failed"
SYNC_UNAVAILABLE = "unavailable"
SYNC_NOT_NEEDED = "not_needed"
SYNC_NEEDS_RELINK = "needs_relink"
SYNC_REFUSED = "refused"

INVALID_TOKEN = "INVALID_ACCESS_TOKEN_EXCEPTION"
INVALID_REQUEST = "INVALID_REQUEST_EXCEPTION"

# Core keeps the type of a device as text up to 2026.12 and as a list from 2027.1
# on. Its own schema tells which one the running version expects.
CATEGORIES_ARE_LISTS = isinstance(
    ALEXA_ENTITY_SCHEMA({CONF_DISPLAY_CATEGORIES: "LIGHT"})[CONF_DISPLAY_CATEGORIES],
    list,
)


def _main_category(value: str | list[str]) -> str:
    """Return the first type as text, which is how the settings keep it."""
    categories = value.split(",") if isinstance(value, str) else value
    return str(categories[0]).strip()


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
        self._entry = entry
        self.activity = Activity(hass, entry)
        self._unreachable = False
        self._entities: dict[str, dict[str, Any]] = {}
        self._entity_config: dict[str, dict[str, Any]] = {}
        self.refused: set[str] = set(entry.options.get(CONF_REFUSED, []))
        self.pending: set[str] = set(entry.options.get(CONF_PENDING, []))
        self._retries = 0
        self._cancel_retry: CALLBACK_TYPE | None = None
        self._sync_lock = asyncio.Lock()
        self._rejected = False
        self._reports_rejected = False
        self._renewal_failing_since: datetime | None = None
        self._cancel_recover: CALLBACK_TYPE | None = None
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
                category = _main_category(category)
                conf[CONF_DISPLAY_CATEGORIES] = (
                    [category] if CATEGORIES_ARE_LISTS else category
                )
            if description := settings.get(CONF_DESCRIPTION):
                conf[CONF_DESCRIPTION] = description
            self._entity_config[entity_id] = conf
        self.refused.intersection_update(self.exposed_entity_ids)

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
        return bool(self.supports_auth and self.endpoint)

    @property
    def _has_authorization(self) -> bool:
        """Return if Alexa ever gave this skill a renewable authorization."""
        prefs = getattr(self._auth, "_prefs", None) or {}
        return bool(prefs.get(STORAGE_REFRESH_TOKEN))

    @property
    def needs_relink(self) -> bool:
        """Return if only linking the skill again can enable updates."""
        return self.can_sync and (self._rejected or not self._has_authorization)

    async def async_initialize(self) -> None:
        """Load the stored state, including Alexa's authorization."""
        await super().async_initialize()
        if self._auth:
            await self._auth.async_load_preferences()

    @callback
    def async_deinitialize(self) -> None:
        """Stop the pending retries."""
        self.activity.async_save()
        self._async_cancel_recover()
        self._async_cancel_retry()
        for issue_id in (ISSUE_UPDATES, ISSUE_REFUSED):
            ir.async_delete_issue(self.hass, DOMAIN, issue_id)
        super().async_deinitialize()

    async def async_get_access_token(self) -> str | None:
        """Get an access token, keeping track of how long renewals have failed."""
        token = await super().async_get_access_token()
        if token:
            self._renewal_failing_since = None
        elif self._has_authorization and not self._renewal_failing_since:
            self._renewal_failing_since = dt_util.utcnow()
        self._async_update_updates_issue()
        return token

    @callback
    def _async_note_accepted(self) -> None:
        """Remember that Alexa takes the authorization."""
        self._rejected = self._reports_rejected = False
        self._async_update_updates_issue()

    @property
    def updates_stopped(self) -> bool:
        """Return if Alexa stopped accepting updates that it used to accept.

        Never having been authorized is part of the setup, which the panel covers.
        """
        since = self._renewal_failing_since
        return self._has_authorization and bool(
            self._rejected
            or self._reports_rejected
            or (since and dt_util.utcnow() - since >= RENEWAL_GRACE)
        )

    @callback
    def _async_update_updates_issue(self) -> None:
        """Warn outside the panel when Alexa stops accepting updates."""
        if self.updates_stopped:
            self._async_create_issue(ISSUE_UPDATES)
        else:
            ir.async_delete_issue(self.hass, DOMAIN, ISSUE_UPDATES)

    @callback
    def async_update_refused_issue(self) -> None:
        """Warn outside the panel about the devices Alexa refuses."""
        if not self.refused:
            ir.async_delete_issue(self.hass, DOMAIN, ISSUE_REFUSED)
            return
        lines = []
        for entity_id in sorted(self.refused):
            state = self.hass.states.get(entity_id)
            name = self._entity_config.get(entity_id, {}).get(CONF_NAME) or (
                state.name if state else entity_id
            )
            lines.append(f"- {name} (`{entity_id}`)")
        if len(lines) > MAX_LISTED:
            lines[MAX_LISTED:] = [f"- … (+{len(lines) - MAX_LISTED})"]
        self._async_create_issue(ISSUE_REFUSED, {"devices": "\n".join(lines)})

    @callback
    def _async_create_issue(
        self, issue_id: str, placeholders: dict[str, str] | None = None
    ) -> None:
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            issue_id,
            is_fixable=False,
            learn_more_url=PANEL_LINK,
            severity=ir.IssueSeverity.WARNING,
            translation_key=issue_id,
            translation_placeholders=placeholders,
        )

    async def set_authorized(self, authorized: bool) -> None:
        """Pause or resume state reports.

        Core pauses them on any token problem, a short network failure included,
        and only resumes when Alexa happens to send a request. As long as the
        authorization is still there, try to resume without waiting for that.
        """
        if not authorized and self._auth and self._auth.is_token_valid():
            # Core gives up here only after Alexa refused a token just renewed
            self._reports_rejected = True
            self._async_update_updates_issue()
        await super().set_authorized(authorized)
        if authorized:
            self._async_cancel_recover()
        elif self._has_authorization and not self._cancel_recover:
            _LOGGER.info("State reports to Alexa are paused, trying again shortly")
            self._cancel_recover = async_call_later(
                self.hass, RECOVER_INTERVAL, self._async_recover_later
            )

    async def _async_recover_later(self, _: datetime) -> None:
        self._cancel_recover = None
        await self.async_recover()

    async def async_recover(self) -> None:
        """Resume state reports if Alexa still accepts the authorization."""
        if self._has_authorization:
            await self.set_authorized(bool(await self.async_get_access_token()))

    @callback
    def _async_cancel_recover(self) -> None:
        if self._cancel_recover:
            self._cancel_recover()
            self._cancel_recover = None

    async def async_accept_grant(self, code: str) -> str | None:
        """Accept the authorization Alexa sends when the skill is linked."""
        token = await super().async_accept_grant(code)
        if not token:
            self.activity.async_note(GRANT_FAILED)
        else:
            self.activity.async_note(GRANT)
            self.activity.async_forget(GRANT_FAILED)
            self._renewal_failing_since = None
            self._async_note_accepted()
            self._retries = 0
            self.async_schedule_retry(RETRY_AFTER_LINK)
        return token

    @callback
    def async_missing(self, entity_ids: list[str]) -> list[str]:
        """Return the entities that cannot be described to Alexa right now."""
        return [e for e in entity_ids if self.hass.states.get(e) is None]

    @property
    def pending_count(self) -> int:
        """Return how many changes could be sent to Alexa but were not yet."""
        return len(self.pending) - len(self._async_pending_missing())

    @callback
    def _async_pending_missing(self) -> list[str]:
        return self.async_missing([e for e in self.pending if self.should_expose(e)])

    @callback
    def async_queue(self, entity_ids: list[str]) -> None:
        """Remember changes until Alexa confirms them, even over a restart.

        Only the entity is kept. Whether it is added or removed is decided when
        sending, so that an old change never undoes a newer one.
        """
        if self.can_sync:
            self.pending.update(entity_ids)
            self._async_save_status()

    @callback
    def _async_save_status(self) -> None:
        """Keep what Alexa refused or has not confirmed with the config entry."""
        options = {
            **self._entry.options,
            CONF_REFUSED: sorted(self.refused),
            CONF_PENDING: sorted(self.pending),
        }
        if options != {CONF_REFUSED: [], CONF_PENDING: [], **self._entry.options}:
            self.hass.config_entries.async_update_entry(self._entry, options=options)

    async def async_sync(self, entity_ids: list[str]) -> str:
        """Tell Alexa about these entities and about everything still pending."""
        if not self.can_sync:
            return SYNC_UNAVAILABLE if entity_ids else SYNC_NOT_NEEDED
        self.async_queue(entity_ids)
        async with self._sync_lock:
            # A send that was under way may have confirmed an older version of these
            self.pending.update(entity_ids)
            self._async_cancel_retry()
            missing = self._async_pending_missing()
            upsert = sorted(
                e for e in self.pending if self.should_expose(e) and e not in missing
            )
            remove = sorted(e for e in self.pending if not self.should_expose(e))
            if upsert or remove:
                result = await self._async_send(upsert, remove)
            else:
                result = SYNC_NOT_NEEDED
            if result in (SYNC_OK, SYNC_REFUSED):  # either way, the token is good
                self._async_note_accepted()
                if not self.authorized:
                    await self.set_authorized(True)
            elif result == SYNC_NEEDS_RELINK:
                self._rejected = True
                self._async_update_updates_issue()
            self._async_save_status()
            self.async_update_refused_issue()
            self._retries = self._retries + 1 if self.pending else 0
            self.async_schedule_retry()
        return result

    @callback
    def async_schedule_retry(self, delay: float | None = None) -> None:
        """Send what is pending later, waiting longer after each attempt.

        Without an authorization there is nothing to try until Alexa gives one.
        """
        self._async_cancel_retry()
        if self.pending and self._has_authorization:
            if delay is None:
                delay = min(RETRY_FIRST * 2 ** max(self._retries - 1, 0), RETRY_MAX)
            self._cancel_retry = async_call_later(self.hass, delay, self._async_retry)

    async def _async_retry(self, _: datetime) -> None:
        self._cancel_retry = None
        if self.hass.state is CoreState.running:
            await self.async_sync([])
        else:  # entities may still be loading
            self.async_schedule_retry()

    @callback
    def _async_cancel_retry(self) -> None:
        if self._cancel_retry:
            self._cancel_retry()
            self._cancel_retry = None

    async def _async_send(self, upsert: list[str], remove: list[str]) -> str:
        results = set()
        self._unreachable = False
        try:
            for send, ids in (
                (async_send_delete_message, remove),
                (async_send_add_or_update_message, upsert),
            ):
                for start in range(0, len(ids), SYNC_CHUNK):
                    result = await self._async_send_chunk(
                        send, ids[start : start + SYNC_CHUNK]
                    )
                    if result not in (SYNC_OK, SYNC_REFUSED):
                        return result
                    results.add(result)
        except Exception:  # noqa: BLE001 - never lose a saved change to a network error
            _LOGGER.exception("Could not send the device update to Alexa")
            self._unreachable = True
            return SYNC_FAILED
        return SYNC_OK if SYNC_OK in results else SYNC_REFUSED

    async def _async_send_chunk(self, send: Callable, ids: list[str]) -> str:
        """Send devices together, splitting the group when Alexa refuses its content.

        One device that Alexa cannot parse makes it refuse the whole message and
        the answer does not say which one it was.
        """
        for last_try in (False, True):
            if not await self.async_get_access_token():
                return self._async_no_token_reason()
            response = await send(self.hass, self, ids)
            if response.status == HTTPStatus.ACCEPTED:
                self.refused.difference_update(ids)
                self.pending.difference_update(ids)
                self.activity.async_note(ACCEPTED)
                return SYNC_OK
            error = await response.text()
            if INVALID_TOKEN not in error or last_try:
                break
            # Expired early or revoked: ask for a fresh one once
            self.async_invalidate_access_token()

        if INVALID_REQUEST in error:
            if len(ids) == 1:
                self._async_note_refused(ids[0], error)
                self.pending.discard(ids[0])  # sending the same again is no use
                return SYNC_REFUSED
            results = set()
            for half in (ids[: len(ids) // 2], ids[len(ids) // 2 :]):
                result = await self._async_send_chunk(send, half)
                if result not in (SYNC_OK, SYNC_REFUSED):
                    return result
                results.add(result)
            return SYNC_OK if SYNC_OK in results else SYNC_REFUSED

        _LOGGER.error(
            "Alexa refused the device update (HTTP %s): %s", response.status, error
        )
        return SYNC_NEEDS_RELINK if INVALID_TOKEN in error else SYNC_FAILED

    @callback
    def _async_note_refused(self, entity_id: str, error: str) -> None:
        """Remember a device Alexa refuses and log what was sent about it."""
        state = self.hass.states.get(entity_id)
        sent = None
        if state and self.should_expose(entity_id):
            self.refused.add(entity_id)
            sent = ENTITY_ADAPTERS[state.domain](self.hass, self, state)
            sent = json_dumps(sent.serialize_discovery())
        _LOGGER.error("Alexa refused %s: %s. Sent: %s", entity_id, error, sent)

    @callback
    def async_connection(self) -> dict[str, dict[str, Any]]:
        """Return the state of each part of the connection, to find what is wrong."""
        now = dt_util.utcnow()
        requested = self.activity.at(REQUEST)
        if not requested:
            incoming = "never"
        else:
            incoming = "quiet" if now - requested >= QUIET_AFTER else "ok"

        if not self.can_sync:
            authorization = "no_credentials"
        elif self.updates_stopped:
            authorization = "stopped"
        elif self._has_authorization:
            authorization = "ok"
        elif self.activity.at(GRANT_FAILED):
            authorization = "exchange_failed"
        else:
            authorization = "not_received" if requested else "never"

        if not self.can_sync:
            outgoing = "no_credentials"
        elif self.needs_relink:
            outgoing = "waiting"
        elif self.pending_count:
            if self._unreachable:
                outgoing = "unreachable"
            else:
                outgoing = "no_token" if self._renewal_failing_since else "pending"
        else:
            outgoing = "ok" if self.activity.at(ACCEPTED) else "idle"

        def _at(what: str) -> str | None:
            return when.isoformat() if (when := self.activity.at(what)) else None

        return {
            "incoming": {"state": incoming, "at": _at(REQUEST)},
            "authorization": {"state": authorization, "at": _at(GRANT)},
            "outgoing": {
                "state": outgoing,
                "at": _at(ACCEPTED),
                "pending": self.pending_count,
            },
        }

    @callback
    def _async_no_token_reason(self) -> str:
        """Tell a missing authorization from a failed renewal.

        Linking again can empty the user's Alexa groups, so it is only suggested
        when Alexa never authorized this skill, not on a network error.
        """
        if self._has_authorization:
            return SYNC_FAILED  # core already logged the reason
        _LOGGER.warning(
            "Alexa has not authorized updates yet: disable and enable the skill in "
            "the Alexa app"
        )
        return SYNC_NEEDS_RELINK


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
            settings[CONF_CATEGORY] = _main_category(category)
        if description := conf.get(CONF_DESCRIPTION):
            settings[CONF_DESCRIPTION] = description
        entities[entity_id] = settings
    return entities
