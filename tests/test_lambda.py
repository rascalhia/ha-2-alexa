"""Tests for the AWS Lambda, without network."""

import importlib.util
import io
import json
from pathlib import Path
import urllib.error

import pytest

SOURCE = Path(__file__).parent.parent / "lambda" / "lambda_function.py"


def header(namespace, name):
    return {
        "namespace": namespace,
        "name": name,
        "payloadVersion": "3",
        "messageId": "m",
    }


GRANT = {
    "directive": {
        "header": header("Alexa.Authorization", "AcceptGrant"),
        "payload": {"grant": {"code": "c"}, "grantee": {"token": "G"}},
    }
}
DISCOVER = {
    "directive": {
        "header": header("Alexa.Discovery", "Discover"),
        "payload": {"scope": {"token": "D"}},
    }
}
TURN_ON = {
    "directive": {
        "header": header("Alexa.PowerController", "TurnOn"),
        "endpoint": {"endpointId": "x", "scope": {"token": "P"}},
        "payload": {},
    }
}


@pytest.fixture
def load(monkeypatch):
    def _load(answer=None, **env):
        monkeypatch.setenv("HA_URL", "https://ha.example.com/")
        monkeypatch.delenv("HA_TOKEN", raising=False)
        for key, value in env.items():
            monkeypatch.setenv(key, value)
        spec = importlib.util.spec_from_file_location("lambda_function", SOURCE)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        sent = []

        def urlopen(request, timeout):
            sent.append(
                (
                    request.full_url,
                    request.get_header("Authorization"),
                    json.loads(request.data),
                )
            )
            if answer:
                raise answer
            return io.BytesIO(b'{"event": 1}')

        monkeypatch.setattr(module.urllib.request, "urlopen", urlopen)
        return module.lambda_handler, sent

    return _load


@pytest.mark.parametrize(
    ("event", "token"), [(GRANT, "G"), (DISCOVER, "D"), (TURN_ON, "P")]
)
def test_forwards_everything_with_the_linked_user(load, event, token):
    handler, sent = load()
    assert handler(event, None) == {"event": 1}
    assert sent == [
        ("https://ha.example.com/api/alexa/smart_home", f"Bearer {token}", event)
    ]


def test_fixed_token_is_optional(load):
    handler, sent = load(HA_TOKEN="FIXED")
    handler(GRANT, None)
    assert sent[0][1] == "Bearer FIXED"


@pytest.mark.parametrize(
    ("answer", "event", "kind"),
    [
        (
            urllib.error.HTTPError("u", 401, "", {}, None),
            TURN_ON,
            "INVALID_AUTHORIZATION_CREDENTIAL",
        ),
        (urllib.error.HTTPError("u", 500, "", {}, None), TURN_ON, "INTERNAL_ERROR"),
        (urllib.error.URLError("down"), TURN_ON, "BRIDGE_UNREACHABLE"),
        (urllib.error.URLError("down"), GRANT, "ACCEPT_GRANT_FAILED"),
    ],
)
def test_errors_and_no_token_in_the_log(load, capsys, answer, event, kind):
    handler, _ = load(answer)
    assert handler(event, None)["event"]["payload"]["type"] == kind
    assert "Bearer" not in capsys.readouterr().out
