# HA2Alexa

**English** | [Português](README.pt-BR.md)

[![Release](https://img.shields.io/github/v/release/rascalhia/ha-2-alexa)](https://github.com/rascalhia/ha-2-alexa/releases)
[![Validate](https://github.com/rascalhia/ha-2-alexa/actions/workflows/validate.yml/badge.svg?branch=main)](https://github.com/rascalhia/ha-2-alexa/actions/workflows/validate.yml)
[![HACS](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz)
[![License](https://img.shields.io/github/license/rascalhia/ha-2-alexa)](LICENSE)

**Choose what Alexa sees in your Home Assistant from a panel, not from YAML.** Turn entities on, give them the names you say out loud, pick a type and save.

![HA2Alexa panel with the exposed entities, their names in Alexa and their types](https://raw.githubusercontent.com/rascalhia/ha-2-alexa/main/images/panel.png)

HA2Alexa replaces the `alexa: smart_home:` section of `configuration.yaml` for people who run their **own Alexa skill with AWS Lambda**. If you use Home Assistant Cloud, you do not need it.

## Features

- **One panel for everything:** search, filter by type and expose several entities at once.
- **Your names and types:** "Relay living L1" becomes "Living room light", and "turn on the lights" includes it.
- **Alexa is updated when you save**, with no device discovery.
- **State changes are reported right away**, wherever they come from: a wall switch, an automation or Home Assistant itself.
- **Nothing is lost offline:** a change that does not reach Alexa is kept and sent again, even after a restart.
- **Points out what is new:** entities added to Home Assistant wait in their own tab until you expose or ignore them.
- **Cleans up on your terms:** entities deleted from Home Assistant are listed apart, for you to forget.
- **Imports your YAML**, including filters and globs, without changing the Lambda.
- **Tells you what is wrong:** missing authorization, refused devices and repeated names. What needs you also shows up in Home Assistant's **Repairs**.
- **Shows where the connection breaks:** requests from Alexa, authorization and updates to Alexa, each with what to do about it.

It works on the phone too:

<p>
  <img src="https://raw.githubusercontent.com/rascalhia/ha-2-alexa/main/images/phone-list.png" width="270" alt="Exposed entities on the phone">
  <img src="https://raw.githubusercontent.com/rascalhia/ha-2-alexa/main/images/phone-edit.png" width="270" alt="Exposing a smart plug as a printer">
</p>

## How it works

![Diagram: voice commands go from the Echo to Alexa, your skill, your Lambda and Home Assistant; state changes go from Home Assistant directly to Alexa](https://raw.githubusercontent.com/rascalhia/ha-2-alexa/main/images/how-it-works.svg)

The skill and the Lambda are yours, in your own Amazon accounts. The [setup guide](docs/setup.md) shows how to create both, and the [Lambda code](lambda/lambda_function.py) is in this repository.

## Requirements

- Home Assistant 2026.10 or later, reachable from the internet over HTTPS
- Your own Alexa Smart Home skill and AWS Lambda

## Installation

[![Open this repository in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=rascalhia&repository=ha-2-alexa&category=integration)

1. Use the button above, or in HACS open the menu → **Custom repositories**, paste `https://github.com/rascalhia/ha-2-alexa` and choose the type **Integration**.
2. Download HA2Alexa and restart Home Assistant.
3. Add the integration: **Settings → Devices & services → Add integration → HA2Alexa**, or

   [![Add the HA2Alexa integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=ha2alexa)

Without HACS, copy `custom_components/ha2alexa` to `/config/custom_components/`.

## When something changes

**Alexa cannot be reached.** The change is saved and waits. The integration tries again after 1, 2, 4 minutes and so on, up to once an hour, and also when you save something else. The panel says how many changes are waiting, and the notice goes away by itself.

**You added a device.** Its entities show up in the **New** tab, grouped by device, until you expose or ignore them. The tab has only what people usually control by voice: switches, lights, climate, fans, covers, media players, locks, vacuums, scenes, scripts and toggles. Everything else is still in **All**, and so is what you ignore. Entities without a unique ID and devices that you remove and add again are not shown as new.

**An entity was deleted from Home Assistant.** It goes to the **Not found** tab. **Forget** removes it from the list and from Alexa when you save, and can be undone until then.

If you use [Spook](https://spook.boo), it warns in Repairs that the integration uses entities that are gone. Forget them in the panel, save, and the warning goes away by itself.

**Alexa refuses a device or stops accepting updates.** A notice in **Settings → Repairs** says which device or what to do, so you do not have to open the panel to find out.

<p>
  <img src="https://raw.githubusercontent.com/rascalhia/ha-2-alexa/main/images/phone-new.png" width="270" alt="New tab, with one entity about to be exposed and another ignored">
  <img src="https://raw.githubusercontent.com/rascalhia/ha-2-alexa/main/images/phone-forget.png" width="270" alt="Not found tab, with one entity about to be forgotten">
  <img src="https://raw.githubusercontent.com/rascalhia/ha-2-alexa/main/images/phone-repairs.png" width="270" alt="Repairs notice listing a device that Alexa refused">
</p>

## Is it connected?

The **Connection** tab follows the path in both directions and says what to do when a part of it fails:

- **Alexa → Home Assistant:** when the last request arrived.
- **Alexa's authorization:** whether it arrived. A Lambda that does not forward it shows up here.
- **Home Assistant → Alexa:** whether every change has arrived, and which address may be blocked.

Below are the last 50 commands, with the reason when nothing happened, such as a device that was unavailable or is no longer exposed. A check mark means that Home Assistant accepted the command, not that the light came on.

<p>
  <img src="https://raw.githubusercontent.com/rascalhia/ha-2-alexa/main/images/phone-connection.png" width="270" alt="Connection tab with a blocked address and the last commands">
  <img src="https://raw.githubusercontent.com/rascalhia/ha-2-alexa/main/images/phone-no-authorization.png" width="270" alt="Connection tab saying that the authorization never arrived">
</p>

**Privacy:** commands tell when people are home and what they do. They stay in memory, are gone when Home Assistant restarts and are not part of the diagnostics file. Only administrators can see them.

## Moving from YAML

If your YAML has an `alexa: smart_home:` section, the integration offers to import it.

<img src="https://raw.githubusercontent.com/rascalhia/ha-2-alexa/main/images/import.png" width="560" alt="Import from YAML dialog, saying that 9 devices will be imported">

1. When adding the integration, choose **Import from YAML**. Globs become a list of entities, with names, types and credentials.
2. The integration stays **on standby** while the YAML section exists. Check the list in the **Alexa** panel.
3. Remove (or comment out) only the `smart_home:` section and restart.

The address (`/api/alexa/smart_home`), the device identifiers and the Alexa authorization stay the same: the Lambda does not change and nothing has to be rediscovered. To go back, restore the YAML and restart.

## Starting from scratch

You need your own Smart Home skill and Lambda first: the [setup guide](docs/setup.md) covers both, and the [Lambda code](lambda/lambda_function.py) is in this repository. If you already have them, in this order:

1. In the [Alexa developer console](https://developer.amazon.com/alexa/console/ask), open your skill, go to **Build → Permissions** and turn on **Send Alexa Events**. The client ID (`amzn1.application-oa2-client.…`) and secret appear under **Alexa Skill Messaging**. They are not the account linking values.
2. Add the HA2Alexa integration and paste both.
3. Choose the entities in the **Alexa** panel.
4. Last, enable the skill in the Alexa app and sign in to Home Assistant. If it was already enabled, disable it and enable it again: Alexa only authorizes updates at that moment. This can empty groups and routines.

**Tip:** sign in at step 4 with a Home Assistant user created just for Alexa, without administrator rights. Do not restrict it to the local network, since the Lambda comes from outside.

## Good to know

- With a client ID and secret, changes are sent to Alexa when you save, and "discover devices" finds nothing new because the device is already there. Without them, say "Alexa, discover devices".
- Turning a device off in the panel removes it from Alexa, including from groups and routines.
- There are no globs: a new entity has to be turned on in the panel.
- The type changes how Alexa presents and groups a device, not what it can do.
- Renaming an `entity_id` keeps the name and type, but Alexa treats it as a new device.
- Credentials are stored in `.storage`, as with other integrations.

The integration reuses internal classes from Home Assistant's `alexa` integration, which may change between releases. Tested on 2026.10.4 and 2026.12.3.

## Troubleshooting

Start with the **Connection** tab: it says which part is failing.

- **"Alexa has not authorized automatic updates yet"** (`INVALID_ACCESS_TOKEN_EXCEPTION`): disable and enable the skill in the Alexa app, then tap **Resend all**. If it comes back, your Lambda is probably not forwarding `AcceptGrant`: see the [setup guide](docs/setup.md#if-something-fails).
- **"Error calling LWA to get auth token"** in the log: usually a wrong client ID or secret. Copy both again, fix them under **Reconfigure** and enable the skill again. "Timeout calling LWA" is a network problem instead.
- **"Alexa stopped accepting updates"** in Repairs: tap **Resend all** in the panel first. Only if that fails, disable and enable the skill. It appears when Alexa refuses the authorization or after an hour without being able to renew it.
- **"N changes have not reached Alexa yet"**: Alexa could not be reached, and nothing needs to be done at first. If it lasts more than an hour, check that Home Assistant can reach `api.amazonalexa.com` and `api.amazon.com`, including in DNS blockers such as AdGuard Home or Pi-hole. **Resend all** tries at once.
- **"Alexa refused…"**, in the panel or in Repairs: the panel marks the device and the log shows what was sent about it. The others are not affected. Entities that Alexa never accepts, such as a number with step 0, are left out of the list.
- **Panel stays on standby**: `alexa: smart_home:` is still in the YAML, or Home Assistant was not restarted.

Still stuck? [Open an issue](https://github.com/rascalhia/ha-2-alexa/issues) with the log lines that mention `alexa`. Leave out tokens, secrets and your address.

## Tests

`tests/setup.sh && pytest` (Python 3.14). To test another Home Assistant, use `tests/setup.sh beta`, `dev` or a version, such as `2026.12.4`. All of them run every day on GitHub.

## License

[MIT](LICENSE). This project is not affiliated with Amazon or with Home Assistant.
