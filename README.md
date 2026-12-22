# HA2Alexa

**English** | [Português](README.pt-BR.md)

Choose from the Home Assistant UI what your self-hosted Alexa skill can see: which entities, under which name and as which type. It replaces the `alexa: smart_home:` section of `configuration.yaml`.

For people who have (or will create) their [own skill with AWS Lambda](https://www.home-assistant.io/integrations/alexa.smart_home/). The integration does not create the skill or the Lambda, and it is not for Home Assistant Cloud users.

## Installation

1. HACS → menu → **Custom repositories** → paste `https://github.com/rascalhia/ha-2-alexa`, type **Integration**. Or copy `custom_components/ha2alexa` to `/config/custom_components/`.
2. Restart Home Assistant.
3. **Settings → Devices & services → Add integration → HA2Alexa**.

## Moving from YAML

1. When adding the integration, choose **Import from YAML**. Globs become a list of entities, with names, types and credentials.
2. The integration stays **on standby** while the YAML section exists. Check the list in the **Alexa** panel.
3. Remove (or comment out) only the `smart_home:` section and restart.

The address (`/api/alexa/smart_home`), the device identifiers and the Alexa authorization stay the same: the Lambda does not change and nothing has to be rediscovered. To go back, restore the YAML and restart.

## Good to know

- With a client ID and secret, changes are sent to Alexa when you save. Without them, say "Alexa, discover devices".
- Turning a device off in the panel removes it from Alexa, including from groups and routines.
- There are no globs: a new entity has to be turned on in the panel.
- The type changes how Alexa presents and groups a device, not what it can do.
- Renaming an `entity_id` keeps the name and type, but Alexa treats it as a new device.
- Credentials are stored in `.storage`, as with other integrations.

The integration reuses internal classes from Home Assistant's `alexa` integration, which may change between releases. Tested on 2026.10.4 and 2026.12.3.

## Tests

`pip install pytest-homeassistant-custom-component home-assistant-frontend && pytest`

## License

[MIT](LICENSE)
