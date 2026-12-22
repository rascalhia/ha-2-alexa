"""Forward Alexa Smart Home directives to Home Assistant.

Environment variables (Configuration > Environment variables):
  HA_URL    required: Home Assistant address, such as https://ha.example.com
  HA_TOKEN  optional: long-lived access token. Leave it out to use the token of
            the user who linked the skill, which Alexa sends with each request.
"""

import json
import os
import urllib.error
import urllib.request

HA_URL = os.environ["HA_URL"].strip().rstrip("/")
HA_TOKEN = os.environ.get("HA_TOKEN", "").strip()


def find_token(directive):
    """Return the Home Assistant token, whose place depends on the directive."""
    payload = directive.get("payload", {})
    scope = (
        directive.get("endpoint", {}).get("scope")
        or payload.get("grantee")  # AcceptGrant
        or payload.get("scope")  # Discover
        or {}
    )
    return scope.get("token")


def error(header, kind, message):
    """Build the error format that Alexa expects."""
    authorization = header["namespace"] == "Alexa.Authorization"
    return {
        "event": {
            "header": {
                "namespace": "Alexa.Authorization" if authorization else "Alexa",
                "name": "ErrorResponse",
                "payloadVersion": "3",
                "messageId": header["messageId"],
            },
            "payload": {
                "type": "ACCEPT_GRANT_FAILED" if authorization else kind,
                "message": message,
            },
        }
    }


def lambda_handler(event, context):
    directive = event["directive"]
    header = directive["header"]
    # Never print the event itself: it carries tokens
    label = f"{header['namespace']}/{header['name']}"

    token = HA_TOKEN or find_token(directive)
    if not token:
        print(f"{label}: no token in the directive")
        return error(header, "INVALID_AUTHORIZATION_CREDENTIAL", "No token")

    request = urllib.request.Request(
        f"{HA_URL}/api/alexa/smart_home",
        data=json.dumps(event).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=7) as response:
            result = json.loads(response.read())
    except urllib.error.HTTPError as err:
        print(f"{label}: Home Assistant answered HTTP {err.code}")
        kind = (
            "INVALID_AUTHORIZATION_CREDENTIAL"
            if err.code in (401, 403)
            else "INTERNAL_ERROR"
        )
        return error(header, kind, f"Home Assistant answered HTTP {err.code}")
    except (OSError, ValueError) as err:
        print(f"{label}: could not reach Home Assistant: {err}")
        return error(header, "BRIDGE_UNREACHABLE", "Could not reach Home Assistant")

    print(f"{label}: OK")
    return result
