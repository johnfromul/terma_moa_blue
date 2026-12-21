# Terma MOA Blue for Home Assistant

[![HACS](https://img.shields.io/badge/HACS-Integration-41BDF5)](https://my.home-assistant.io/redirect/hacs_repository/?owner=johnfromul&repository=terma_moa_blue&category=integration)
[![Latest release](https://img.shields.io/github/v/release/johnfromul/terma_moa_blue)](https://github.com/johnfromul/terma_moa_blue/releases/latest)
[![License](https://img.shields.io/github/license/johnfromul/terma_moa_blue)](LICENSE)

Control Terma MOA Blue towel radiator heating elements over local Bluetooth. Pair a heater from the Home Assistant integration page, then use a single thermostat for the bathroom or a separate card for each radiator.

[Český návod](QUICKSTART.md) · [Installation and upgrades](INSTALL.md) · [Pairing help](PAIRING_GUIDE.md) · [Examples](EXAMPLES.md) · [Release history](CHANGELOG.md)

<p align="center">
  <img src="https://raw.githubusercontent.com/johnfromul/terma_moa_blue/main/docs/thermostat.png" width="320" alt="Thermostat controlling two bathroom heaters with a room temperature sensor">
  <img src="https://raw.githubusercontent.com/johnfromul/terma_moa_blue/main/docs/thermostat-settings.png" width="320" alt="Element temperature and hysteresis settings with calculated switching thresholds">
</p>

*Example with simulated readings and a Czech dashboard.*

## Install and pair a heater

1. **Download** [Terma MOA Blue in HACS](https://my.home-assistant.io/redirect/hacs_repository/?owner=johnfromul&repository=terma_moa_blue&category=integration) and restart Home Assistant Core. Check that the Bluetooth integration sees a **local** adapter on the Linux host. The pairing wizard requires BlueZ and the system D-Bus. A Bluetooth proxy alone cannot pair a heater.
2. **Open Settings → Devices & services → Add integration → Terma MOA Blue** or accept a discovery notification. To add another radiator, open the existing Terma MOA Blue integration and add an entry. Pick the heater by name and Bluetooth address. The list excludes heaters already configured.
3. **Disconnect the phone app.** For a new pairing, hold the temperature button on the heater for about five seconds until the blue LED flashes, then immediately confirm in Home Assistant. For an existing pairing, just confirm.
4. **Wait for verification.** The integration supplies the PIN through a temporary BlueZ agent for the selected heater. It checks the pairing and reads the temperatures and operating mode before saving the entry. This can take more than a minute. No terminal commands, nRF app or manual PIN entry are needed.

Each heater gets two climate entities for room and element temperature, four temperature sensors for current and target readings, and one operating mode sensor. The thermostat card uses **Element Temperature** climate entities. The operating mode sensor keeps its original uppercase state for automations and exposes a translated mode in its attributes.

## Add the thermostat to your dashboard

The integration registers the card module automatically. Refresh the browser or reopen the app after the Core restart. In the dashboard editor, choose **Add card → Terma MOA Blue · Thermostat**. Enter a name, select one or more heaters and optionally select a room temperature sensor. Save the card. Saving or opening it does not start heating.

**New in 1.0.25** — Give each heater a short name on the card. Under **Heating elements**, enter a **Heater name (optional)** for each selected heater, such as **Door** or **Balcony**, then save. Clear the field to restore the default label. These names apply only to this card. Home Assistant entity names, IDs and automations stay the same. See the [YAML example](EXAMPLES.md#one-thermostat-for-two-heaters).

| Control | What it does |
| --- | --- |
| **Off** | Stops regulation and requests shutdown of every heater in the group. Check the individual confirmations. |
| **Auto** | Uses the selected room sensor and hysteresis. With a 24 °C target and 1 °C hysteresis, heating starts below 23 °C and stops at 24 °C. |
| **Manual** | Maintains the selected element temperature independently of the room sensor. There is no automatic timer. |
| **Circular slider** | Sets the element target from 30 to 60 °C. The handle shows this target. The warm glow appears when at least one heater reports heat mode. |
| **− / +** | Adjusts the room target from 15 to 30 °C in 0.5 °C steps with a room sensor in Auto or Off. In Manual or without a sensor, adjusts the element target. |
| **Settings** | Adjusts the element target and, with a sensor, hysteresis from 0.1 to 5 °C. The card displays both switching thresholds. |

With four heaters you can use one card for all four, four individual cards, or a group of three and a separate card for the fourth. Each group can have its own room sensor, targets and hysteresis. Two cards with the same heaters and sensor share a controller. **Turn off the original group before changing its members, changing the sensor or removing the card.** Active groups cannot share a heater.

Regulation runs in Home Assistant even when the dashboard is closed. No separate frontend installation, YAML helpers or switching automations are needed. For schedules and scripts, use the [thermostat action examples](EXAMPLES.md).

## Upgrading from an earlier release

- Back up Home Assistant. Turn off active heating and confirm the heaters are off before restarting. Update in HACS, restart Core and refresh the dashboard. **Keep your existing devices and pairings.** Entity IDs, unique IDs and raw operating mode values are preserved. Check templates that compare translated display names.
- The previous [standalone panel](HA_custom_thermostat_panel/README.md) remains available for existing installations. Its helpers and automations are not migrated or disabled automatically. Before using the bundled card, disable old rules that control the same heaters. A dashboard using the old card type must be edited once to use the new one.
- The controller remembers group settings. After a Core restart it requests shutdown of previously managed heaters and waits for you to start regulation again. It does not resume a heating schedule on its own.

## Bluetooth and status reporting

Pairing, polling and commands share a queue across all Terma heaters. The integration leaves at least five seconds between its Bluetooth sessions, including after failed connections. You can send one group command without adding delays to a Home Assistant automation. Individual heaters respond in sequence. A group command can partly succeed, so the card shows each heater’s last reading and confirmation.

The integration verifies writes by reading the device back and polls every five to six minutes. If a room reading is missing, invalid or more than 30 minutes old, Auto requests shutdown of the group. Restore the sensor and select Auto again. **If a stop command is unconfirmed, check the heater directly.** A disconnected adapter or unavailable Home Assistant cannot guarantee shutdown. Heat mode does not measure electrical power.

## Languages

English, Czech, Slovak, Polish, German, French, Italian and Spanish are included. The card and editor use English if the profile and server languages differ or the language is unsupported. Regional variants of the same language match. Home Assistant controls its own dialogs and generates default entity names in the system language. Custom names are preserved.

## Project

[Report an issue](https://github.com/johnfromul/terma_moa_blue/issues) with your Home Assistant version, adapter, symptoms and relevant logs. Remove private details first. See [installation and troubleshooting](INSTALL.md) and [contributor notes](docs/development.md).

Developed by [@johnfromul](https://github.com/johnfromul). Claude (Anthropic) assisted with protocol analysis and initial development. [MIT license](LICENSE). This unofficial community integration is independent of [Terma](https://www.terma.com/). All trademarks belong to their respective owners.
