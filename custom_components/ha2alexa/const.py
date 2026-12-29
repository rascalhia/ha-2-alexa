"""Constants for HA2Alexa."""

from typing import Final

DOMAIN: Final = "ha2alexa"

# config_entry.options[CONF_ENTITIES] = {entity_id: {expose, name, category, description}}
CONF_ENTITIES: Final = "entities"
CONF_EXPOSE: Final = "expose"
CONF_CATEGORY: Final = "category"
# config_entry.options[CONF_REFUSED] = entity ids Alexa refused, kept over restarts
CONF_REFUSED: Final = "refused"
# config_entry.options[CONF_PENDING] = entity ids whose change Alexa has not confirmed
CONF_PENDING: Final = "pending"
# config_entry.options[CONF_ACTIVITY] = {what: when it last happened}
CONF_ACTIVITY: Final = "activity"

ENDPOINTS: Final = {
    "https://api.amazonalexa.com/v3/events": "north_america",
    "https://api.eu.amazonalexa.com/v3/events": "europe",
    "https://api.fe.amazonalexa.com/v3/events": "far_east",
}
DEFAULT_ENDPOINT: Final = "https://api.amazonalexa.com/v3/events"

ISSUE_YAML: Final = "yaml_still_active"
ISSUE_UPDATES: Final = "updates_stopped"
ISSUE_REFUSED: Final = "devices_refused"
# Every "Alexa Skill Messaging" client ID starts like this. The account linking
# client ID, easily mistaken for it, is a web address.
CLIENT_ID_PREFIX: Final = "amzn1."

MAX_NAME_LENGTH: Final = 128
PANEL_URL_PATH: Final = "ha2alexa"
PANEL_LINK: Final = f"homeassistant://{PANEL_URL_PATH}"
STATIC_URL: Final = "/ha2alexa_static"
