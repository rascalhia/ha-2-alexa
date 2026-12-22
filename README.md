# HA2Alexa

**English** | [Português](README.pt-BR.md)

Choose from the Home Assistant UI what your self-hosted Alexa skill can see: which entities, under which name and as which type. It replaces the `alexa: smart_home:` section of `configuration.yaml`.

For people who have (or will create) their [own skill with AWS Lambda](https://www.home-assistant.io/integrations/alexa.smart_home/). The integration does not create the skill or the Lambda, and it is not for Home Assistant Cloud users.

## Installation

1. HACS → menu → **Custom repositories** → paste `https://github.com/rascalhia/ha-2-alexa`, type **Integration**. Or copy `custom_components/ha2alexa` to `/config/custom_components/`.
2. Restart Home Assistant.
3. **Settings → Devices & services → Add integration → HA2Alexa**.

## Starting from scratch

You need your own Smart Home skill and Lambda first: the [setup guide](docs/setup.md) covers both, and the [Lambda code](lambda/lambda_function.py) is in this repository. If you already have them, in this order:

1. In the [Alexa developer console](https://developer.amazon.com/alexa/console/ask), open your skill, go to **Build → Permissions** and turn on **Send Alexa Events**. The client ID (`amzn1.application-oa2-client.…`) and secret appear under **Alexa Skill Messaging**. They are not the account linking values.
2. Add the HA2Alexa integration and paste both.
3. Choose the entities in the **Alexa** panel.
4. Last, enable the skill in the Alexa app and sign in to Home Assistant. If it was already enabled, disable it and enable it again: Alexa only authorizes updates at that moment. This can empty groups and routines.

**Tip:** sign in at step 4 with a Home Assistant user created just for Alexa, without administrator rights. Do not restrict it to the local network, since the Lambda comes from outside.

## Moving from YAML

1. When adding the integration, choose **Import from YAML**. Globs become a list of entities, with names, types and credentials.
2. The integration stays **on standby** while the YAML section exists. Check the list in the **Alexa** panel.
3. Remove (or comment out) only the `smart_home:` section and restart.

The address (`/api/alexa/smart_home`), the device identifiers and the Alexa authorization stay the same: the Lambda does not change and nothing has to be rediscovered. To go back, restore the YAML and restart.

## Good to know

- With a client ID and secret, changes are sent to Alexa when you save, and "discover devices" finds nothing new because the device is already there. Without them, say "Alexa, discover devices".
- Turning a device off in the panel removes it from Alexa, including from groups and routines.
- There are no globs: a new entity has to be turned on in the panel.
- The type changes how Alexa presents and groups a device, not what it can do.
- Renaming an `entity_id` keeps the name and type, but Alexa treats it as a new device.
- Credentials are stored in `.storage`, as with other integrations.

The integration reuses internal classes from Home Assistant's `alexa` integration, which may change between releases. Tested on 2026.10.4 and 2026.12.3.

## Troubleshooting

- **"Alexa has not authorized automatic updates yet"** (`INVALID_ACCESS_TOKEN_EXCEPTION`): disable and enable the skill in the Alexa app, then tap **Resend all**. If it comes back, your Lambda is probably not forwarding `AcceptGrant`: see the [setup guide](docs/setup.md#if-something-fails).
- **"Error calling LWA to get auth token"** in the log: usually a wrong client ID or secret. Copy both again, fix them under **Reconfigure** and enable the skill again. "Timeout calling LWA" is a network problem instead.
- **"Alexa refused…"**: the panel marks the device and the log shows what was sent about it. The others are not affected. Entities that Alexa never accepts, such as a number with step 0, are left out of the list.
- **Panel stays on standby**: `alexa: smart_home:` is still in the YAML, or Home Assistant was not restarted.

## Tests

`tests/setup.sh && pytest` (Python 3.14)

## License

[MIT](LICENSE)
