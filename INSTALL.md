# Installation and upgrades

[Česky](QUICKSTART.md) · [Pairing](PAIRING_GUIDE.md) · [Thermostat examples](EXAMPLES.md)

## Requirements

Use a Terma MOA Blue heater and a current Home Assistant installation with Bluetooth and the frontend enabled. For pairing, the local Linux Bluetooth adapter must see the heater and Home Assistant must be able to register a BlueZ agent on the system bus. On a virtual machine, attach the adapter to the guest. A remote Bluetooth proxy alone cannot complete this step.

## Install from HACS

1. Open [Terma MOA Blue in HACS](https://my.home-assistant.io/redirect/hacs_repository/?owner=johnfromul&repository=terma_moa_blue&category=integration) or search for **Terma MOA Blue** in HACS.
2. Select **Download** or update the installed integration. If the release is missing, refresh the repository information in HACS and check the available versions.
3. Restart Home Assistant Core. Refresh the browser or reopen the mobile app.
4. For a first installation, [add a heater](PAIRING_GUIDE.md). For an existing installation, keep the current entries.

## Upgrade without losing automations

Back up Home Assistant before upgrading. Stop active regulation, check that each heater is off and choose a time when no schedule will start heating during the restart. Existing addresses, entity IDs, raw modes and dashboard configuration for the bundled card are retained. The localized entity names may change. Check templates that rely on the exact text of a friendly name.

If you used the old example panel, save a copy of its configuration. Disable its switching and temperature synchronization automations before starting the new thermostat. Add the bundled card, select the same heater entities and room sensor, and verify operation. Remove old helpers only after checking other dashboards, schedules and scripts. Upgrading the integration does not delete your configuration.

If the heater was already paired, leave its Bluetooth bond intact. After restarting, confirm the status of each heater. The thermostat remembers set points and hysteresis but does not automatically resume regulation.

## Manual installation

Download **terma_moa_blue.zip** from the [latest release](https://github.com/johnfromul/terma_moa_blue/releases/latest). Extract it into the Home Assistant configuration directory. Check for `/config/custom_components/terma_moa_blue/manifest.json`. If you downloaded GitHub's source archive instead, copy only the `custom_components/terma_moa_blue` directory into `/config/custom_components/`. Restart Core.

## Dashboard

Open **Edit dashboard → Add card → Terma MOA Blue · Thermostat**. Select the heating elements and, for Auto mode, a room temperature sensor. The integration serves the card module. No HACS dashboard package or manual resource entry is required.

If the card is missing, verify that the integration loaded, refresh the dashboard and check the logs for `custom_components.terma_moa_blue`. If an older page still shows the previous layout, reload the frontend cache. See [examples](EXAMPLES.md) for YAML and actions.

## Rollback

Turn off the group and verify each heater directly. Restore your backup or select the previous version in HACS, then restart Core. When returning to a release without the bundled card, restore the matching dashboard and automation configuration from the same backup. Do not run both controllers for the same heaters.
