"""Tests against real Home Assistant, with Amazon's servers mocked."""

import asyncio
from datetime import timedelta
import json
from unittest.mock import patch

from homeassistant.components import alexa
from homeassistant.const import EntityCategory
from homeassistant.core import CoreState
from homeassistant.helpers import (
    device_registry as dr,
    entity_registry as er,
    issue_registry as ir,
)
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant.common import MockConfigEntry, async_fire_time_changed
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMockResponse

from custom_components.ha2alexa import DATA_VIEW_REGISTERED, DATA_YAML_ACTIVE
from custom_components.ha2alexa.diagnostics import async_get_config_entry_diagnostics

URL = "/api/alexa/smart_home"
EVENTS = "https://api.amazonalexa.com/v3/events"
YAML = {
    "locale": "pt-BR",
    "endpoint": EVENTS,
    "client_id": "amzn1.cid",
    "client_secret": "sec",
    "filter": {
        "include_entity_globs": [
            "switch.luz_*",
            "climate.ar_condicionado_*",
            "input_boolean.away_mode",
        ],
        "exclude_entities": ["switch.luz_corredor_aux"],
    },
    "entity_config": {
        "switch.luz_sacada": {"name": "Luz Sacada", "display_categories": "LIGHT"},
        "switch.luz_corredor_aux": {"name": "Nao"},
    },
}


@pytest.fixture(autouse=True)
def states(hass):
    for eid, name in {
        "switch.luz_sacada": "Sacada L1",
        "switch.luz_sala": "Sala",
        "switch.luz_corredor_aux": "Aux",
        "switch.bomba": "Bomba",
        "input_boolean.away_mode": "Ausente",
        "person.x": "X",
    }.items():
        hass.states.async_set(eid, "off", {"friendly_name": name})


def directive(namespace, name, endpoint=None):
    d = {
        "directive": {
            "header": {
                "namespace": namespace,
                "name": name,
                "payloadVersion": "3",
                "messageId": "1",
            },
            "payload": {},
        }
    }
    if endpoint:
        d["directive"]["endpoint"] = {
            "endpointId": endpoint,
            "scope": {"type": "BearerToken", "token": "t"},
        }
    return d


DISCOVER = directive("Alexa.Discovery", "Discover")


def entry_with(entities, creds=True):
    return MockConfigEntry(
        domain="ha2alexa",
        data={
            "locale": "pt-BR",
            "endpoint": EVENTS,
            "client_id": "amzn1.cid" if creds else None,
            "client_secret": "sec" if creds else None,
        },
        options={"entities": entities},
    )


def authorized(hass_storage):
    hass_storage["alexa"] = {
        "version": 1,
        "key": "alexa",
        "data": {"authorized": True, "entity_settings_version": 2},
    }
    hass_storage["alexa_auth"] = {
        "version": 1,
        "key": "alexa_auth",
        "data": {
            "access_token": "tok",
            "refresh_token": "ref",
            "expire_time": dt_util.utcnow().replace(year=2099).isoformat(),
        },
    }


async def start(hass, entry):
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def discover(client):
    r = await client.post(URL, json=DISCOVER)
    assert r.status == 200
    return {
        e["endpointId"]: e for e in (await r.json())["event"]["payload"]["endpoints"]
    }


async def import_yaml(hass, **changes):
    conf = {"alexa": {"smart_home": alexa.SMART_HOME_SCHEMA(YAML | changes)}}
    with patch(
        "custom_components.ha2alexa.config_flow.async_integration_yaml_config",
        return_value=conf,
    ):
        r = await hass.config_entries.flow.async_init(
            "ha2alexa", context={"source": "user"}
        )
        assert r["type"] == "menu"
        r = await hass.config_entries.flow.async_configure(
            r["flow_id"], {"next_step_id": "import_yaml"}
        )
        assert r["description_placeholders"]["count"] == "3"
        r = await hass.config_entries.flow.async_configure(r["flow_id"], {})
    await hass.async_block_till_done()
    if changes:
        return r
    assert r["type"] == "create_entry"
    return r["result"]


async def test_import_matches_core_exactly(hass, hass_client):
    """The discovery answer after migrating equals the one core gives with YAML."""
    assert await async_setup_component(hass, "alexa", {"alexa": {"smart_home": YAML}})
    assert await async_setup_component(hass, "panel_custom", {})
    # the test client freezes the router; real Home Assistant does not
    assert await async_setup_component(
        hass, "ha2alexa", {"alexa": {"smart_home": YAML}}
    )
    core = await discover(await hass_client())
    entry = await import_yaml(hass)
    assert entry.options["entities"]["switch.luz_corredor_aux"] == {
        "expose": False,
        "name": "Nao",
    }

    from homeassistant.components.alexa.smart_home import async_handle_message

    r = await async_handle_message(hass, entry.runtime_data, DISCOVER)
    assert {e["endpointId"]: e for e in r["event"]["payload"]["endpoints"]} == core
    assert set(core) == {
        "switch#luz_sacada",
        "switch#luz_sala",
        "input_boolean#away_mode",
    }
    assert core["switch#luz_sacada"]["displayCategories"] == ["LIGHT"]
    # Kept as text whatever core uses, so the panel can edit it
    assert type(entry.options["entities"]["switch.luz_sacada"]["category"]) is str


async def test_chosen_type_reaches_alexa_as_a_list(
    hass, hass_ws_client, hass_client, hass_storage, aioclient_mock
):
    """Core changed how it keeps types in 2027.1. Alexa must not notice."""
    authorized(hass_storage)
    aioclient_mock.post(EVENTS, status=202)
    hass.states.async_set("binary_sensor.porta", "off", {"friendly_name": "Porta"})
    entry = entry_with(
        {
            "switch.luz_sala": {"expose": True, "category": "LIGHT"},
            "switch.luz_sacada": {
                "expose": True,
                "category": "LIGHT, SWITCH",
            },  # from an old YAML
            "binary_sensor.porta": {"expose": True, "category": "MOTION_SENSOR"},
        }
    )
    await start(hass, entry)
    found = await discover(await hass_client())
    assert {k: v["displayCategories"] for k, v in found.items()} == {
        "switch#luz_sala": ["LIGHT"],
        "switch#luz_sacada": ["LIGHT"],
        "binary_sensor#porta": ["MOTION_SENSOR"],
    }
    # Core picks what a binary sensor can do from the chosen type
    assert "Alexa.MotionSensor" in {
        c["interface"] for c in found["binary_sensor#porta"]["capabilities"]
    }

    ws = await hass_ws_client(hass)
    await ws.send_json_auto_id(
        {
            "type": "ha2alexa/update",
            "changes": {"switch.bomba": {"expose": True, "category": "SMARTPLUG"}},
        }
    )
    assert (await ws.receive_json())["result"]["sync"] == "ok"
    sent = [
        e
        for c in aioclient_mock.mock_calls
        for e in c[2]["event"]["payload"].get("endpoints", [])
    ]
    assert [(e["endpointId"], e["displayCategories"]) for e in sent] == [
        ("switch#bomba", ["SMARTPLUG"])
    ]


async def test_standby_while_yaml_present(hass, hass_ws_client, aioclient_mock):
    entry = entry_with({"switch.luz_sala": {"expose": True}})
    entry.add_to_hass(hass)
    assert await async_setup_component(hass, "alexa", {"alexa": {"smart_home": YAML}})
    assert await async_setup_component(
        hass, "ha2alexa", {"alexa": {"smart_home": YAML}}
    )
    await hass.async_block_till_done()
    assert ir.async_get(hass).async_get_issue("ha2alexa", "yaml_still_active")
    ws = await hass_ws_client(hass)
    await ws.send_json_auto_id(
        {"type": "ha2alexa/update", "changes": {"switch.bomba": {"expose": True}}}
    )
    assert (await ws.receive_json())["result"] == {
        "sync": "standby",
        "missing": [],
        "kept": [],
    }
    assert entry.options["entities"]["switch.bomba"]["expose"] is True
    assert not aioclient_mock.mock_calls


async def test_control_and_auth(hass, hass_client, hass_client_no_auth):
    calls = []
    hass.services.async_register(
        "switch", "turn_on", lambda c: calls.append(c.data["entity_id"])
    )
    entry = entry_with({"switch.luz_sala": {"expose": True}}, creds=False)
    await start(hass, entry)
    assert (await (await hass_client_no_auth()).post(URL, json=DISCOVER)).status == 401
    client = await hass_client()
    r = await client.post(
        URL, json=directive("Alexa.PowerController", "TurnOn", "switch#luz_sala")
    )
    assert (await r.json())["event"]["header"]["name"] == "Response"
    r = await client.post(
        URL, json=directive("Alexa.PowerController", "TurnOn", "switch#bomba")
    )
    assert (await r.json())["event"]["payload"]["type"] == "NO_SUCH_ENDPOINT"
    await hass.async_block_till_done()
    assert calls == ["switch.luz_sala"]
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert (await client.post(URL, json=DISCOVER)).status == 503
    assert await hass.config_entries.async_setup(entry.entry_id)
    assert set(await discover(client)) == {"switch#luz_sala"}


async def test_edit_syncs_only_changes(
    hass, hass_ws_client, hass_client, hass_storage, aioclient_mock
):
    authorized(hass_storage)
    aioclient_mock.post(EVENTS, status=202)
    entry = entry_with(
        {
            "switch.luz_sala": {"expose": True, "name": "Sala"},
            "switch.luz_sacada": {"expose": True},
        }
    )
    await start(hass, entry)
    ws = await hass_ws_client(hass)
    await ws.send_json_auto_id(
        {
            "type": "ha2alexa/update",
            "changes": {
                "switch.luz_sala": {"expose": False},
                "switch.bomba": {
                    "expose": True,
                    "name": " Bomba d'água ",
                    "category": "SMARTPLUG",
                },
                "switch.luz_sacada": {"expose": True, "name": ""},
            },
        }
    )
    assert (await ws.receive_json())["result"] == {
        "sync": "ok",
        "missing": [],
        "kept": [],
    }
    sent = {
        c[2]["event"]["header"]["name"]: [
            e["endpointId"] for e in c[2]["event"]["payload"]["endpoints"]
        ]
        for c in aioclient_mock.mock_calls
    }
    assert sent == {
        "DeleteReport": ["switch#luz_sala"],
        "AddOrUpdateReport": ["switch#bomba"],
    }
    found = await discover(await hass_client())
    assert set(found) == {"switch#bomba", "switch#luz_sacada"}
    assert found["switch#bomba"]["friendlyName"] == "Bomba d'água"
    # name survives being switched off
    assert entry.options["entities"]["switch.luz_sala"] == {
        "expose": False,
        "name": "Sala",
    }

    # state reports follow the new selection without a reload
    aioclient_mock.mock_calls.clear()
    hass.states.async_set("switch.luz_sala", "on")
    hass.states.async_set("switch.bomba", "on")
    await hass.async_block_till_done()
    assert [
        c[2]["event"]["endpoint"]["endpointId"] for c in aioclient_mock.mock_calls
    ] == ["switch#bomba"]

    await ws.send_json_auto_id(
        {"type": "ha2alexa/update", "changes": {"switch.bomba": {"category": "NOPE"}}}
    )
    assert not (await ws.receive_json())["success"]


async def test_amazon_failure_keeps_change(
    hass, hass_ws_client, hass_storage, aioclient_mock
):
    authorized(hass_storage)
    aioclient_mock.post(EVENTS, exc=TimeoutError)
    entry = entry_with({})
    await start(hass, entry)
    ws = await hass_ws_client(hass)
    await ws.send_json_auto_id(
        {"type": "ha2alexa/update", "changes": {"switch.bomba": {"expose": True}}}
    )
    assert (await ws.receive_json())["result"] == {
        "sync": "failed",
        "missing": [],
        "kept": [],
    }
    assert entry.options["entities"]["switch.bomba"] == {"expose": True}


async def test_list_and_admin_only(hass, hass_ws_client, hass_admin_user):
    await start(hass, entry_with({"switch.sumiu": {"expose": True}}, creds=False))
    ws = await hass_ws_client(hass)
    await ws.send_json_auto_id({"type": "ha2alexa/list"})
    res = (await ws.receive_json())["result"]
    rows = {e["entity_id"]: e for e in res["entities"]}
    assert "person.x" not in rows
    assert rows["switch.sumiu"]["available"] is False
    assert rows["switch.luz_sala"]["default_category"] == "SWITCH"
    assert "LIGHT" in res["categories"] and res["can_sync"] is False
    hass_admin_user.groups = []
    await ws.send_json_auto_id({"type": "ha2alexa/list"})
    assert (await ws.receive_json())["error"]["code"] == "unauthorized"


async def test_rename_follows(hass):
    reg = er.async_get(hass)
    reg.async_get_or_create("switch", "t", "1", suggested_object_id="velho")
    entry = entry_with({"switch.velho": {"expose": True, "name": "N"}}, creds=False)
    await start(hass, entry)
    reg.async_update_entity("switch.velho", new_entity_id="switch.novo")
    await hass.async_block_till_done()
    assert entry.options["entities"] == {"switch.novo": {"expose": True, "name": "N"}}
    assert entry.runtime_data.should_expose("switch.novo")
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_manual_and_reconfigure(hass):
    r = await hass.config_entries.flow.async_init(
        "ha2alexa", context={"source": "user"}
    )
    assert r["step_id"] == "manual"
    base = {"locale": "pt-BR", "endpoint": "north_america"}
    r = await hass.config_entries.flow.async_configure(
        r["flow_id"], base | {"client_id": "amzn1.a"}
    )
    assert r["errors"] == {"base": "incomplete_credentials"}
    r = await hass.config_entries.flow.async_configure(
        r["flow_id"], base | {"client_id": "amzn1.a", "client_secret": "b"}
    )
    entry = r["result"]
    await hass.async_block_till_done()
    r = await hass.config_entries.flow.async_init(
        "ha2alexa", context={"source": "reconfigure", "entry_id": entry.entry_id}
    )
    r = await hass.config_entries.flow.async_configure(
        r["flow_id"], base | {"client_id": "amzn1.c", "endpoint": "europe"}
    )
    assert r["reason"] == "reconfigure_successful"
    await hass.async_block_till_done()
    assert entry.data["client_id"] == "amzn1.c" and entry.data["client_secret"] == "b"
    assert entry.data["endpoint"].startswith("https://api.eu.")


LWA = "https://api.amazon.com/auth/o2/token"
BAD_TOKEN = {"payload": {"code": "INVALID_ACCESS_TOKEN_EXCEPTION"}}


async def send(ws, **msg):
    await ws.send_json_auto_id(msg)
    return (await ws.receive_json())["result"]


async def test_rejects_account_linking_client_id(hass):
    r = await import_yaml(hass, client_id="https://pitangui.amazon.com/")
    assert (r["step_id"], r["errors"]) == ("manual", {"client_id": "invalid_client_id"})
    base = {"locale": "pt-BR", "endpoint": "north_america", "client_secret": "s"}
    r = await hass.config_entries.flow.async_configure(
        r["flow_id"], base | {"client_id": "https://pitangui.amazon.com/"}
    )
    assert r["errors"] == {"client_id": "invalid_client_id"}
    r = await hass.config_entries.flow.async_configure(
        r["flow_id"], base | {"client_id": "amzn1.ok"}
    )
    # imported devices survive the correction
    assert r["result"].options["entities"]["switch.luz_sacada"]["name"] == "Luz Sacada"


async def test_never_authorized_asks_to_relink(
    hass, hass_ws_client, hass_client, hass_storage, aioclient_mock
):
    authorized(hass_storage)
    del hass_storage["alexa_auth"]
    await start(hass, entry_with({"switch.luz_sala": {"expose": True}}))
    ws, client = await hass_ws_client(hass), await hass_client()
    assert (await send(ws, type="ha2alexa/sync"))["sync"] == "needs_relink"
    assert not aioclient_mock.mock_calls
    assert (await send(ws, type="ha2alexa/list"))["needs_relink"] is True

    aioclient_mock.post(
        LWA, json={"access_token": "new", "refresh_token": "r", "expires_in": 3600}
    )
    grant = directive("Alexa.Authorization", "AcceptGrant")
    grant["directive"]["payload"] = {
        "grant": {"type": "OAuth2.AuthorizationCode", "code": "x"},
        "grantee": {"type": "BearerToken", "token": "t"},
    }
    assert (await client.post(URL, json=grant)).status == 200
    assert (await send(ws, type="ha2alexa/list"))["needs_relink"] is False


async def test_rejected_token_is_renewed_once(
    hass, hass_ws_client, hass_storage, aioclient_mock
):
    authorized(hass_storage)
    aioclient_mock.post(EVENTS, status=401, json=BAD_TOKEN)
    aioclient_mock.post(
        LWA, json={"access_token": "new", "refresh_token": "r", "expires_in": 3600}
    )
    await start(hass, entry_with({"switch.luz_sala": {"expose": True}}))
    ws = await hass_ws_client(hass)
    assert (await send(ws, type="ha2alexa/sync"))["sync"] == "needs_relink"
    assert [str(c[1]) for c in aioclient_mock.mock_calls] == [EVENTS, LWA, EVENTS]
    aioclient_mock.clear_requests()
    aioclient_mock.post(EVENTS, status=202)
    assert (await send(ws, type="ha2alexa/sync"))["sync"] == "ok"
    assert (await send(ws, type="ha2alexa/list"))["needs_relink"] is False


async def test_network_error_does_not_ask_to_relink(
    hass, hass_ws_client, hass_storage, aioclient_mock
):
    authorized(hass_storage)
    hass_storage["alexa_auth"]["data"]["access_token"] = None
    aioclient_mock.post(LWA, exc=TimeoutError)
    await start(hass, entry_with({"switch.luz_sala": {"expose": True}}))
    ws = await hass_ws_client(hass)
    assert (await send(ws, type="ha2alexa/sync"))["sync"] == "failed"
    assert (await send(ws, type="ha2alexa/list"))["needs_relink"] is False


async def test_missing_entity_is_reported(
    hass, hass_ws_client, hass_storage, aioclient_mock
):
    authorized(hass_storage)
    aioclient_mock.post(EVENTS, status=202)
    await start(hass, entry_with({"switch.sumiu": {"expose": True}}))
    ws = await hass_ws_client(hass)
    r = await send(ws, type="ha2alexa/update", changes={"switch.sumiu": {"name": "X"}})
    assert r == {"sync": "not_needed", "missing": ["switch.sumiu"], "kept": []}
    assert not aioclient_mock.mock_calls
    r = await send(
        ws,
        type="ha2alexa/update",
        changes={"switch.sumiu": {"name": "Y"}, "switch.bomba": {"expose": True}},
    )
    assert r == {"sync": "ok", "missing": ["switch.sumiu"], "kept": []}


async def test_reports_recover_after_network_failure(
    hass, hass_ws_client, hass_storage, aioclient_mock
):
    """Core pauses reports on a failed renewal and never resumes them by itself."""
    authorized(hass_storage)
    hass_storage["alexa_auth"]["data"]["expire_time"] = "2020-01-01T00:00:00+00:00"
    bad = {"payload": BAD_TOKEN["payload"] | {"description": "x"}}
    aioclient_mock.post(LWA, exc=TimeoutError)
    aioclient_mock.post(EVENTS, status=401, json=bad)
    entry = entry_with({"switch.luz_sala": {"expose": True}})
    await start(hass, entry)
    ws = await hass_ws_client(hass)
    hass.states.async_set("switch.luz_sala", "on")
    await hass.async_block_till_done()
    assert not entry.runtime_data.is_reporting_states
    r = await send(ws, type="ha2alexa/list")
    assert (r["can_sync"], r["needs_relink"]) == (True, False)

    aioclient_mock.clear_requests()
    aioclient_mock.post(
        LWA, json={"access_token": "new", "refresh_token": "r", "expires_in": 3600}
    )
    aioclient_mock.post(EVENTS, status=202)
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=301))
    await hass.async_block_till_done()
    assert entry.runtime_data.is_reporting_states


async def test_paused_reports_resume_on_restart(hass, hass_storage):
    authorized(hass_storage)
    hass_storage["alexa"]["data"]["authorized"] = False
    entry = entry_with({"switch.luz_sala": {"expose": True}})
    await start(hass, entry)
    assert entry.runtime_data.is_reporting_states
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_saving_resumes_reports(
    hass, hass_ws_client, hass_storage, aioclient_mock
):
    authorized(hass_storage)
    aioclient_mock.post(EVENTS, status=202)
    entry = entry_with({"switch.luz_sala": {"expose": True}})
    await start(hass, entry)
    await entry.runtime_data.set_authorized(False)
    ws = await hass_ws_client(hass)
    r = await send(
        ws, type="ha2alexa/update", changes={"switch.bomba": {"expose": True}}
    )
    assert r["sync"] == "ok"
    assert entry.runtime_data.is_reporting_states
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_one_bad_device_does_not_block_the_others(
    hass, hass_ws_client, hass_storage, aioclient_mock
):
    """Alexa refuses a whole message over one device and does not say which."""
    authorized(hass_storage)
    accepted, bad = [], "switch#luz_sala"

    async def gateway(method, url, data):
        ids = [e["endpointId"] for e in data["event"]["payload"]["endpoints"]]
        if bad in ids:
            return AiohttpClientMockResponse(
                method,
                url,
                status=400,
                json={"payload": {"code": "INVALID_REQUEST_EXCEPTION"}},
            )
        accepted.extend(ids)
        return AiohttpClientMockResponse(method, url, status=202)

    aioclient_mock.post(EVENTS, side_effect=gateway)
    ids = [
        "switch.luz_sacada",
        "switch.luz_sala",
        "switch.bomba",
        "switch.luz_corredor_aux",
        "input_boolean.away_mode",
    ]
    await start(hass, entry_with({i: {"expose": True} for i in ids}))
    ws = await hass_ws_client(hass)

    async def refused():
        return [
            e["entity_id"]
            for e in (await send(ws, type="ha2alexa/list"))["entities"]
            if e["refused"]
        ]

    assert (await send(ws, type="ha2alexa/sync"))["sync"] == "ok"
    assert sorted(accepted) == sorted(
        i.replace(".", "#") for i in ids if i != "switch.luz_sala"
    )
    assert await refused() == ["switch.luz_sala"]
    r = await send(
        ws, type="ha2alexa/update", changes={"switch.luz_sala": {"name": "Outra"}}
    )
    assert r["sync"] == "refused"
    bad = None
    r = await send(
        ws, type="ha2alexa/update", changes={"switch.luz_sala": {"name": "Boa"}}
    )
    assert r["sync"] == "ok"
    assert await refused() == []


async def test_number_without_step_is_not_offered(hass, hass_ws_client):
    limits = {"min": 0, "max": 100}
    hass.states.async_set("number.ok", "1", limits | {"step": 1})
    hass.states.async_set("number.off", "1", limits | {"step": 0})
    hass.states.async_set("number.on", "1", limits | {"step": 0})
    await start(
        hass,
        entry_with(
            {"number.off": {"expose": False}, "number.on": {"expose": True}},
            creds=False,
        ),
    )
    rows = {
        e["entity_id"]: e
        for e in (await send(await hass_ws_client(hass), type="ha2alexa/list"))[
            "entities"
        ]
    }
    assert "number.off" not in rows
    assert rows["number.ok"]["refused"] is False
    # still listed while exposed, so it can be switched off
    assert (rows["number.on"]["refused"], rows["number.on"]["available"]) == (
        True,
        True,
    )


def issue(hass, issue_id):
    return ir.async_get(hass).async_get_issue("ha2alexa", issue_id)


async def test_refused_devices_raise_a_repair(
    hass, hass_ws_client, hass_storage, aioclient_mock
):
    authorized(hass_storage)
    aioclient_mock.post(
        EVENTS, status=400, json={"payload": {"code": "INVALID_REQUEST_EXCEPTION"}}
    )
    entry = entry_with(
        {
            "switch.luz_sala": {"expose": True, "name": "Luz"},
            "switch.bomba": {"expose": True},
        }
    )
    await start(hass, entry)
    ws = await hass_ws_client(hass)
    await send(ws, type="ha2alexa/sync")
    assert issue(hass, "devices_refused").translation_placeholders == {
        "devices": "- Bomba (`switch.bomba`)\n- Luz (`switch.luz_sala`)"
    }
    assert not issue(hass, "updates_stopped")
    aioclient_mock.clear_requests()
    aioclient_mock.post(EVENTS, status=202)
    await send(ws, type="ha2alexa/update", changes={"switch.bomba": {"expose": False}})
    assert (
        "Bomba"
        not in issue(hass, "devices_refused").translation_placeholders["devices"]
    )
    await send(
        ws, type="ha2alexa/update", changes={"switch.luz_sala": {"name": "Outra"}}
    )
    assert not issue(hass, "devices_refused")


async def test_rejected_report_raises_a_repair_until_accepted(
    hass, hass_ws_client, hass_storage, aioclient_mock
):
    authorized(hass_storage)
    aioclient_mock.post(
        LWA, json={"access_token": "new", "refresh_token": "r", "expires_in": 3600}
    )
    aioclient_mock.post(
        EVENTS,
        status=401,
        json={"payload": BAD_TOKEN["payload"] | {"description": "x"}},
    )
    entry = entry_with({"switch.luz_sala": {"expose": True}})
    await start(hass, entry)
    assert not issue(hass, "updates_stopped")
    hass.states.async_set("switch.luz_sala", "on")
    await hass.async_block_till_done()
    assert issue(hass, "updates_stopped")
    ws = await hass_ws_client(hass)
    aioclient_mock.clear_requests()
    aioclient_mock.post(EVENTS, status=202)
    assert (await send(ws, type="ha2alexa/sync"))["sync"] == "ok"
    assert not issue(hass, "updates_stopped")
    # a new instance starts clean
    await entry.runtime_data.set_authorized(False)
    assert issue(hass, "updates_stopped")
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert not issue(hass, "updates_stopped")


async def test_only_a_long_renewal_failure_raises_a_repair(
    hass, hass_storage, aioclient_mock, freezer
):
    authorized(hass_storage)
    hass_storage["alexa_auth"]["data"]["expire_time"] = "2020-01-01T00:00:00+00:00"
    aioclient_mock.post(LWA, exc=TimeoutError)
    aioclient_mock.post(
        EVENTS,
        status=401,
        json={"payload": BAD_TOKEN["payload"] | {"description": "x"}},
    )
    await start(hass, entry_with({"switch.luz_sala": {"expose": True}}))
    hass.states.async_set("switch.luz_sala", "on")
    await hass.async_block_till_done()

    async def later(minutes):
        for _ in range(minutes // 5):
            freezer.tick(301)
            async_fire_time_changed(hass)
            await hass.async_block_till_done()

    await later(50)
    assert not issue(hass, "updates_stopped")
    await later(15)
    assert issue(hass, "updates_stopped")
    aioclient_mock.clear_requests()
    aioclient_mock.post(
        LWA, json={"access_token": "new", "refresh_token": "r", "expires_in": 3600}
    )
    await later(5)
    assert not issue(hass, "updates_stopped")


async def test_never_authorized_is_not_a_repair(hass, hass_ws_client, hass_storage):
    authorized(hass_storage)
    del hass_storage["alexa_auth"]
    await start(hass, entry_with({"switch.luz_sala": {"expose": True}}))
    assert (await send(await hass_ws_client(hass), type="ha2alexa/sync"))[
        "sync"
    ] == "needs_relink"
    assert not issue(hass, "updates_stopped")


async def test_forget_only_what_is_gone(
    hass, hass_ws_client, hass_storage, aioclient_mock
):
    authorized(hass_storage)
    aioclient_mock.post(EVENTS, status=202)
    er.async_get(hass).async_get_or_create(
        "switch",
        "t",
        "1",
        suggested_object_id="desativado",
        disabled_by=er.RegistryEntryDisabler.USER,
    )
    entry = entry_with(
        {
            "switch.apagado": {"expose": True, "name": "A"},
            "switch.antigo": {"expose": False, "name": "B"},
            "switch.desativado": {"expose": True},
            "switch.luz_sala": {"expose": True},
        }
    )
    await start(hass, entry)
    ws = await hass_ws_client(hass)
    rows = (await send(ws, type="ha2alexa/list"))["entities"]
    assert {e["entity_id"] for e in rows if e.get("gone")} == {
        "switch.apagado",
        "switch.antigo",
    }
    r = await send(
        ws,
        type="ha2alexa/update",
        changes={},
        forget=[*entry.options["entities"], "switch.nunca"],
    )
    assert r == {
        "sync": "ok",
        "missing": [],
        "kept": ["switch.desativado", "switch.luz_sala"],
    }
    assert set(entry.options["entities"]) == {"switch.desativado", "switch.luz_sala"}
    [call] = aioclient_mock.mock_calls
    assert call[2]["event"]["header"]["name"] == "DeleteReport"
    assert [e["endpointId"] for e in call[2]["event"]["payload"]["endpoints"]] == [
        "switch#apagado"
    ]


async def test_forget_while_offline_is_sent_later(
    hass, hass_ws_client, hass_storage, aioclient_mock
):
    authorized(hass_storage)
    aioclient_mock.post(EVENTS, exc=TimeoutError)
    entry = entry_with(
        {
            "switch.apagado": {"expose": True, "name": "A"},
            "switch.antigo": {"expose": False},
        }
    )
    await start(hass, entry)
    r = await send(
        await hass_ws_client(hass),
        type="ha2alexa/update",
        changes={},
        forget=["switch.apagado", "switch.antigo"],
    )
    assert r == {"sync": "failed", "missing": [], "kept": []}
    assert entry.options["entities"] == {}
    assert await later(hass, aioclient_mock) == {"DeleteReport": ["switch#apagado"]}


async def test_nothing_is_gone_while_starting(hass, hass_ws_client):
    """YAML entities without a unique ID only show up late in the startup."""
    entry = entry_with(
        {"input_boolean.from_yaml": {"expose": True, "name": "Modo"}}, creds=False
    )
    await start(hass, entry)
    ws = await hass_ws_client(hass)

    async def gone():
        rows = (await send(ws, type="ha2alexa/list"))["entities"]
        return next(
            e["gone"] for e in rows if e["entity_id"] == "input_boolean.from_yaml"
        )

    hass.set_state(CoreState.starting)
    assert await gone() is False
    r = await send(
        ws, type="ha2alexa/update", changes={}, forget=["input_boolean.from_yaml"]
    )
    assert r["kept"] == ["input_boolean.from_yaml"]
    assert entry.options["entities"]["input_boolean.from_yaml"]["name"] == "Modo"
    hass.set_state(CoreState.running)
    assert await gone() is True


async def test_refusal_outlives_a_failed_resend_and_a_restart(
    hass, hass_ws_client, hass_storage, aioclient_mock
):
    authorized(hass_storage)
    aioclient_mock.post(
        EVENTS, status=400, json={"payload": {"code": "INVALID_REQUEST_EXCEPTION"}}
    )
    entry = entry_with({"switch.luz_sala": {"expose": True}})
    await start(hass, entry)
    ws = await hass_ws_client(hass)
    assert (await send(ws, type="ha2alexa/sync"))["sync"] == "refused"
    assert issue(hass, "devices_refused")

    aioclient_mock.clear_requests()
    aioclient_mock.post(EVENTS, exc=TimeoutError)
    assert (await send(ws, type="ha2alexa/sync"))["sync"] == "failed"
    assert issue(hass, "devices_refused")

    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert issue(hass, "devices_refused")

    # switched off, there is nothing left to warn about, even while offline
    await send(
        ws, type="ha2alexa/update", changes={"switch.luz_sala": {"expose": False}}
    )
    assert not issue(hass, "devices_refused")
    assert entry.options["refused"] == []


async def test_panel_agrees_with_the_repair(
    hass, hass_ws_client, hass_storage, aioclient_mock
):
    authorized(hass_storage)
    entry = entry_with({"switch.luz_sala": {"expose": True}})
    await start(hass, entry)
    ws = await hass_ws_client(hass)
    assert (await send(ws, type="ha2alexa/list"))["updates_stopped"] is False
    await entry.runtime_data.set_authorized(False)  # what core does after a refusal
    assert issue(hass, "updates_stopped")
    r = await send(ws, type="ha2alexa/list")
    assert (r["updates_stopped"], r["needs_relink"]) == (True, False)
    aioclient_mock.post(EVENTS, status=202)
    await send(ws, type="ha2alexa/sync")
    assert not issue(hass, "updates_stopped")
    assert (await send(ws, type="ha2alexa/list"))["updates_stopped"] is False
    assert await hass.config_entries.async_unload(entry.entry_id)


def reports(aioclient_mock):
    """Return the device updates sent, by kind."""
    sent = {}
    for call in aioclient_mock.mock_calls:
        event = (call[2] or {}).get("event") if isinstance(call[2], dict) else None
        if event and event["header"]["name"] != "ChangeReport":
            sent.setdefault(event["header"]["name"], []).extend(
                e["endpointId"] for e in event["payload"]["endpoints"]
            )
    return sent


async def later(hass, aioclient_mock, seconds=61):
    """Bring Alexa back, let the time pass and return what was sent."""
    aioclient_mock.clear_requests()
    aioclient_mock.post(EVENTS, status=202)
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=seconds))
    await hass.async_block_till_done()
    return reports(aioclient_mock)


async def test_failed_removal_is_retried_even_after_a_restart(
    hass, hass_ws_client, hass_storage, aioclient_mock
):
    authorized(hass_storage)
    aioclient_mock.post(EVENTS, exc=TimeoutError)
    entry = entry_with(
        {"switch.luz_sala": {"expose": True}, "switch.bomba": {"expose": True}}
    )
    await start(hass, entry)
    ws = await hass_ws_client(hass)
    r = await send(
        ws, type="ha2alexa/update", changes={"switch.luz_sala": {"expose": False}}
    )
    assert r["sync"] == "failed"
    assert (await send(ws, type="ha2alexa/list"))["pending"] == 1
    assert entry.options["pending"] == ["switch.luz_sala"]

    assert await hass.config_entries.async_reload(entry.entry_id)
    assert await later(hass, aioclient_mock) == {"DeleteReport": ["switch#luz_sala"]}
    assert entry.options["pending"] == []
    assert (await send(ws, type="ha2alexa/list"))["pending"] == 0
    # nothing left to send
    assert await later(hass, aioclient_mock, 7200) == {}


async def test_newest_choice_wins(hass, hass_ws_client, hass_storage, aioclient_mock):
    """Switched off and on again while offline: it must not be removed later."""
    authorized(hass_storage)
    aioclient_mock.post(EVENTS, exc=TimeoutError)
    await start(hass, entry_with({"switch.luz_sala": {"expose": True}}))
    ws = await hass_ws_client(hass)
    for expose in (False, True):
        await send(
            ws, type="ha2alexa/update", changes={"switch.luz_sala": {"expose": expose}}
        )
    assert await later(hass, aioclient_mock, 121) == {
        "AddOrUpdateReport": ["switch#luz_sala"]
    }


async def test_retries_slow_down(
    hass, hass_ws_client, hass_storage, aioclient_mock, freezer
):
    authorized(hass_storage)
    aioclient_mock.post(EVENTS, exc=TimeoutError)
    await start(hass, entry_with({"switch.luz_sala": {"expose": True}}))
    await send(
        await hass_ws_client(hass),
        type="ha2alexa/update",
        changes={"switch.luz_sala": {"expose": False}},
    )
    aioclient_mock.mock_calls.clear()
    for _ in range(4 * 60):
        freezer.tick(60)
        async_fire_time_changed(hass)
        await hass.async_block_till_done()
    # 1, 2, 4, 8, 16, 32 and 60 minutes apart, not once a minute
    assert 7 <= len(aioclient_mock.mock_calls) <= 10


async def test_change_during_a_send_is_not_lost(hass, hass_storage, aioclient_mock):
    authorized(hass_storage)
    entry = entry_with({"switch.luz_sala": {"expose": True}})
    await start(hass, entry)
    config, arrived, go = entry.runtime_data, asyncio.Event(), asyncio.Event()

    async def slow(method, url, data):
        arrived.set()
        await go.wait()
        return AiohttpClientMockResponse(method, url, status=202)

    aioclient_mock.post(EVENTS, side_effect=slow)
    first = hass.async_create_task(config.async_sync(["switch.luz_sala"]))
    await arrived.wait()
    hass.config_entries.async_update_entry(
        entry,
        options={**entry.options, "entities": {"switch.luz_sala": {"expose": False}}},
    )
    config.async_load_entities(entry)
    second = hass.async_create_task(config.async_sync(["switch.luz_sala"]))
    await asyncio.sleep(0)
    go.set()
    assert [await first, await second] == ["ok", "ok"]
    assert list(reports(aioclient_mock)) == ["AddOrUpdateReport", "DeleteReport"]
    assert config.pending == set()


async def test_entity_that_comes_back_is_sent(
    hass, hass_ws_client, hass_storage, aioclient_mock
):
    authorized(hass_storage)
    aioclient_mock.post(EVENTS, status=202)
    await start(hass, entry_with({}))
    ws = await hass_ws_client(hass)
    r = await send(
        ws, type="ha2alexa/update", changes={"switch.volta": {"expose": True}}
    )
    assert r == {"sync": "not_needed", "missing": ["switch.volta"], "kept": []}
    assert (await send(ws, type="ha2alexa/list"))[
        "pending"
    ] == 0  # not a sending problem
    hass.states.async_set("switch.volta", "on")
    assert await later(hass, aioclient_mock) == {"AddOrUpdateReport": ["switch#volta"]}


async def test_changes_on_standby_are_sent_after_the_takeover(
    hass, hass_ws_client, hass_storage, aioclient_mock
):
    authorized(hass_storage)
    entry = entry_with({"switch.luz_sala": {"expose": True}})
    entry.add_to_hass(hass)
    assert await async_setup_component(hass, "alexa", {"alexa": {"smart_home": YAML}})
    assert await async_setup_component(
        hass, "ha2alexa", {"alexa": {"smart_home": YAML}}
    )
    await hass.async_block_till_done()
    await send(
        await hass_ws_client(hass),
        type="ha2alexa/update",
        changes={"switch.luz_sala": {"expose": False}},
    )
    assert await later(hass, aioclient_mock) == {}
    hass.data[DATA_YAML_ACTIVE] = False  # what a restart without YAML does
    hass.data[DATA_VIEW_REGISTERED] = True  # the test client froze the router
    assert await hass.config_entries.async_reload(entry.entry_id)
    assert await later(hass, aioclient_mock) == {"DeleteReport": ["switch#luz_sala"]}


async def test_pending_is_sent_once_the_skill_is_linked(
    hass, hass_ws_client, hass_client, hass_storage, aioclient_mock
):
    authorized(hass_storage)
    del hass_storage["alexa_auth"]
    await start(hass, entry_with({"switch.luz_sala": {"expose": True}}))
    ws, client = await hass_ws_client(hass), await hass_client()
    r = await send(
        ws, type="ha2alexa/update", changes={"switch.luz_sala": {"expose": False}}
    )
    assert r["sync"] == "needs_relink"
    assert await later(hass, aioclient_mock, 7200) == {}
    aioclient_mock.post(
        LWA, json={"access_token": "new", "refresh_token": "r", "expires_in": 36000}
    )
    grant = directive("Alexa.Authorization", "AcceptGrant")
    grant["directive"]["payload"] = {
        "grant": {"type": "OAuth2.AuthorizationCode", "code": "x"},
        "grantee": {"type": "BearerToken", "token": "t"},
    }
    assert (await client.post(URL, json=grant)).status == 200
    assert await later(hass, aioclient_mock, 11) == {
        "DeleteReport": ["switch#luz_sala"]
    }


async def test_rename_swaps_the_device_in_alexa(hass, hass_storage, aioclient_mock):
    authorized(hass_storage)
    aioclient_mock.post(EVENTS, status=202)
    reg = er.async_get(hass)
    reg.async_get_or_create("switch", "t", "1", suggested_object_id="velho")
    await start(hass, entry_with({"switch.velho": {"expose": True}}))
    reg.async_update_entity("switch.velho", new_entity_id="switch.novo")
    await hass.async_block_till_done()
    hass.states.async_set("switch.novo", "on")
    assert await later(hass, aioclient_mock, 11) == {
        "DeleteReport": ["switch#velho"],
        "AddOrUpdateReport": ["switch#novo"],
    }


async def test_status_follows_the_retry(
    hass, hass_ws_client, hass_storage, hass_admin_user, aioclient_mock
):
    authorized(hass_storage)
    aioclient_mock.post(EVENTS, exc=TimeoutError)
    await start(hass, entry_with({"switch.luz_sala": {"expose": True}}))
    ws = await hass_ws_client(hass)
    ok = {
        "standby": False,
        "can_sync": True,
        "needs_relink": False,
        "updates_stopped": False,
        "pending": 0,
        "refused": [],
    }
    assert await send(ws, type="ha2alexa/status") == ok
    await send(
        ws, type="ha2alexa/update", changes={"switch.luz_sala": {"expose": False}}
    )
    assert await send(ws, type="ha2alexa/status") == ok | {"pending": 1}
    assert ok.keys() <= (await send(ws, type="ha2alexa/list")).keys()
    await later(hass, aioclient_mock)
    assert await send(ws, type="ha2alexa/status") == ok
    hass_admin_user.groups = []
    await ws.send_json_auto_id({"type": "ha2alexa/status"})
    assert (await ws.receive_json())["error"]["code"] == "unauthorized"


GRANT = directive("Alexa.Authorization", "AcceptGrant")
GRANT["directive"]["payload"] = {
    "grant": {"type": "OAuth2.AuthorizationCode", "code": "x"},
    "grantee": {"type": "BearerToken", "token": "secret-token"},
}


def parts(info):
    return [info[part]["state"] for part in ("incoming", "authorization", "outgoing")]


async def test_connection_tells_a_lambda_that_swallows_the_grant(
    hass, hass_ws_client, hass_client, hass_storage, aioclient_mock
):
    """What took an afternoon to find out by hand."""
    authorized(hass_storage)
    del hass_storage["alexa_auth"]
    entry = entry_with({"switch.luz_sala": {"expose": True}})
    await start(hass, entry)
    ws, client = await hass_ws_client(hass), await hass_client()

    async def info():
        return await send(ws, type="ha2alexa/connection")

    assert parts(await info()) == ["never", "never", "waiting"]
    await discover(client)
    assert parts(await info()) == ["ok", "not_received", "waiting"]

    # it is forwarded now, but with wrong credentials: core still answers that it worked
    aioclient_mock.post(LWA, status=400, json={"error": "invalid_client"})
    r = await client.post(URL, json=GRANT)
    assert (await r.json())["event"]["header"]["name"] == "AcceptGrant.Response"
    assert parts(await info()) == ["ok", "exchange_failed", "waiting"]
    assert (await info())["commands"][0]["result"] == "grant_failed"
    # and that is still known after a restart
    assert await hass.config_entries.async_reload(entry.entry_id)
    assert parts(await info()) == ["ok", "exchange_failed", "waiting"]

    aioclient_mock.clear_requests()
    aioclient_mock.post(
        LWA, json={"access_token": "new", "refresh_token": "r", "expires_in": 36000}
    )
    aioclient_mock.post(EVENTS, status=202)
    await client.post(URL, json=GRANT)
    last = await info()
    assert parts(last) == ["ok", "ok", "idle"]
    assert last["authorization"]["at"]
    assert (await send(ws, type="ha2alexa/sync"))["sync"] == "ok"
    last = await info()
    assert parts(last) == ["ok", "ok", "ok"]
    assert last["outgoing"]["at"]


async def test_connection_tells_which_address_is_blocked(
    hass, hass_ws_client, hass_storage, aioclient_mock
):
    authorized(hass_storage)
    aioclient_mock.post(EVENTS, exc=TimeoutError)
    entry = entry_with({"switch.luz_sala": {"expose": True}})
    await start(hass, entry)
    ws = await hass_ws_client(hass)
    await send(
        ws, type="ha2alexa/update", changes={"switch.luz_sala": {"expose": False}}
    )
    info = await send(ws, type="ha2alexa/connection")
    assert info["outgoing"] == {"state": "unreachable", "at": None, "pending": 1}

    entry.runtime_data.async_invalidate_access_token()
    aioclient_mock.post(LWA, exc=TimeoutError)
    await send(ws, type="ha2alexa/sync")
    assert (await send(ws, type="ha2alexa/connection"))["outgoing"][
        "state"
    ] == "no_token"


async def test_commands_say_why_nothing_happened(hass, hass_ws_client, hass_client):
    for name in ("turn_on", "turn_off"):
        hass.services.async_register("switch", name, lambda c: None)
    hass.states.async_set("switch.bomba", "unavailable", {"friendly_name": "Bomba"})
    await start(
        hass,
        entry_with(
            {
                "switch.luz_sala": {"expose": True, "name": "Luz da sala"},
                "switch.bomba": {"expose": True},
                "switch.sumiu": {"expose": True},
                "climate.ar": {"expose": True},
            },
            creds=False,
        ),
    )
    hass.states.async_set(
        "climate.ar",
        "cool",
        {
            "min_temp": 16,
            "max_temp": 30,
            "temperature": 20,
            "temperature_unit": "°C",
            "hvac_modes": ["cool"],
            "supported_features": 1,
        },
    )
    ws, client = await hass_ws_client(hass), await hass_client()
    for entity in ("luz_sala", "bomba", "sumiu", "luz_sacada"):
        await client.post(
            URL, json=directive("Alexa.PowerController", "TurnOn", f"switch#{entity}")
        )
    hot = directive("Alexa.ThermostatController", "SetTargetTemperature", "climate#ar")
    hot["directive"]["payload"] = {"targetSetpoint": {"value": 50, "scale": "CELSIUS"}}
    await client.post(URL, json=hot)
    await client.post(URL, json=directive("Alexa", "ReportState", "switch#luz_sala"))
    await discover(client)
    info = await send(ws, type="ha2alexa/connection")
    rows = info["commands"][::-1]
    assert [(r.get("name"), r["action"], r["result"]) for r in rows] == [
        ("Luz da sala", "TurnOn", "ok"),
        ("Bomba", "TurnOn", "unavailable"),
        ("switch.sumiu", "TurnOn", "missing"),
        ("Sacada L1", "TurnOn", "not_exposed"),
        ("ar", "SetTargetTemperature", "error"),
        (None, "Discover", "ok"),
    ]
    assert "50" in rows[4]["detail"]
    assert rows[5]["count"] == 3
    assert parts(info) == ["ok", "no_credentials", "no_credentials"]


async def test_commands_never_leave_the_memory(
    hass, hass_ws_client, hass_client, hass_storage, hass_admin_user, caplog
):
    hass.services.async_register("switch", "turn_on", lambda c: None)
    entry = entry_with(
        {"switch.luz_sala": {"expose": True, "name": "Rotina"}}, creds=False
    )
    await start(hass, entry)
    ws, client = await hass_ws_client(hass), await hass_client()
    before = json.dumps(dict(entry.options))
    for _ in range(60):
        await client.post(
            URL, json=directive("Alexa.PowerController", "TurnOn", "switch#luz_sala")
        )
    assert len((await send(ws, type="ha2alexa/connection"))["commands"]) == 50

    entry.runtime_data.activity.async_save()
    assert set(entry.options["activity"]) == {"request"}
    rest = {k: v for k, v in entry.options.items() if k != "activity"}
    assert json.dumps(rest) == before
    diagnostics = json.dumps(await async_get_config_entry_diagnostics(hass, entry))
    ours = [r.getMessage() for r in caplog.records if "ha2alexa" in r.name]
    assert "TurnOn" not in diagnostics + "".join(ours)

    assert await hass.config_entries.async_reload(entry.entry_id)
    info = await send(ws, type="ha2alexa/connection")
    assert info["commands"] == []
    assert info["incoming"]["at"]  # the time is kept
    hass_admin_user.groups = []
    await ws.send_json_auto_id({"type": "ha2alexa/connection"})
    assert (await ws.receive_json())["error"]["code"] == "unauthorized"


async def test_silence_and_few_writes(hass, hass_ws_client, hass_client, freezer):
    entry = entry_with({"switch.luz_sala": {"expose": True}}, creds=False)
    await start(hass, entry)
    await hass_ws_client(hass)
    client = await hass_client()
    config = entry.runtime_data
    report = directive("Alexa", "ReportState", "switch#luz_sala")
    await client.post(URL, json=report)
    first = entry.options["activity"]["request"]
    freezer.tick(600)
    config.activity.async_note("request")
    assert entry.options["activity"]["request"] == first  # too soon for another write
    freezer.tick(3600)
    config.activity.async_note("request")
    assert entry.options["activity"]["request"] != first
    assert config.async_connection()["incoming"]["state"] == "ok"
    freezer.tick(86400)
    assert config.async_connection()["incoming"]["state"] == "quiet"


async def test_new_entities(hass, hass_ws_client, freezer):
    registry, devices = er.async_get(hass), dr.async_get(hass)

    def add(domain, key, **kw):
        return registry.async_get_or_create(
            domain, "t", key, suggested_object_id=key, **kw
        )

    add("switch", "before")
    freezer.tick(60)
    entry = entry_with({}, creds=False)
    await start(hass, entry)
    ws = await hass_ws_client(hass)

    async def new():
        return {
            e["entity_id"]
            for e in (await send(ws, type="ha2alexa/list"))["entities"]
            if e["new"]
        }

    # Installing or updating the integration announces nothing
    assert await new() == set()

    freezer.tick(60)
    owner = MockConfigEntry(domain="t")
    owner.add_to_hass(hass)
    device = devices.async_get_or_create(
        config_entry_id=owner.entry_id, identifiers={("t", "1")}, name="Tomada nova"
    )
    add("switch", "plug", device_id=device.id, config_entry=owner)
    add("light", "led")
    add("script", "exposed")
    add("sensor", "power")
    add("button", "restart")
    add("switch", "child_lock", entity_category=EntityCategory.CONFIG)
    add("switch", "hidden", hidden_by=er.RegistryEntryHider.USER)
    for eid in (
        "switch.before",
        "switch.plug",
        "light.led",
        "script.exposed",
        "sensor.power",
        "button.restart",
        "switch.child_lock",
        "switch.hidden",
    ):
        hass.states.async_set(eid, "off")
    assert await new() == {"switch.plug", "light.led", "script.exposed"}
    rows = {
        e["entity_id"]: e for e in (await send(ws, type="ha2alexa/list"))["entities"]
    }
    assert rows["switch.plug"]["device"] == "Tomada nova"
    assert rows["light.led"]["device"] is None

    # They wait for a decision, even across a reload
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert len(await new()) == 3

    await send(
        ws,
        type="ha2alexa/update",
        changes={"script.exposed": {"expose": True}},
        ignore=["light.led", "switch.never_existed"],
    )
    assert await new() == {"switch.plug"}
    assert "light.led" not in entry.options["entities"]
    assert registry.async_get("light.led")

    # Ignoring outlives a rename and other saves, and does not stop it from being exposed
    registry.async_update_entity("light.led", new_entity_id="light.strip")
    hass.states.async_set("light.strip", "off")
    await hass.async_block_till_done()
    await send(ws, type="ha2alexa/update", changes={})
    assert await new() == {"switch.plug"}
    await send(ws, type="ha2alexa/update", changes={"light.strip": {"expose": True}})
    assert entry.options["entities"]["light.strip"]["expose"]

    # Switched off again, it was already decided on
    await send(
        ws, type="ha2alexa/update", changes={"script.exposed": {"expose": False}}
    )
    assert await new() == {"switch.plug"}
