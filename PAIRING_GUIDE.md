# Pair from the integration page

[Český návod](QUICKSTART.md) · [Installation](INSTALL.md)

## Add one heater at a time

1. Power the heater and disconnect the manufacturer's app. In Home Assistant, open **Settings → Devices & services → Add integration → Terma MOA Blue**. If the integration is already configured, open it and add an entry. You can also confirm a discovered heater.
2. Select the heater by name and Bluetooth address. Only locally visible, unconfigured heaters appear. Use **Search again** if needed.
3. For an unpaired heater, hold its temperature button for about five seconds until the blue LED flashes, then immediately confirm the dialog. For an existing pairing, just confirm.
4. Wait for the wizard to finish. It may take over a minute. Repeat for the next heater.

## What happens during setup

Home Assistant listens for local Bluetooth advertisements. When you confirm a heater, the integration checks its BlueZ pairing state. For a new bond it registers a temporary agent on the same D-Bus connection that initiates pairing. The agent answers the PIN or passkey request for the selected device only. It does not replace the system default agent or change the device's Trusted flag.

The wizard checks Paired and, where available, Bonded. It then reads the room and element temperatures and operating mode before saving the entry. Setup does not issue a heating command. No manual PIN entry, terminal or phone pairing app is required.

## If setup stops

| Symptom | Next step |
| --- | --- |
| The list is empty | Check power, disconnect other clients and try again. Configured devices are hidden. |
| Only a proxy sees the heater | Bring the heater within range of the local Linux adapter. Check USB passthrough for a VM. |
| BlueZ is unavailable | Check that HA can reach the system D-Bus and register a pairing agent. |
| Pairing times out or the adapter is busy | Wait for other requests to finish. Restart pairing mode and confirm promptly. |
| Bond could not be saved | Wait for disconnection and repeat pairing. |
| Paired but verification failed | Improve reception and retry the read without removing the pairing. |

For a normal update, leave the existing entries and Bluetooth bonds in place. The former terminal procedure is no longer part of setup.
