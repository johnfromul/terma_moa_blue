# Development

The integration lives in `custom_components/terma_moa_blue`. The config flow calls the local BlueZ pairing module. The coordinator and thermostat share the BLE queue in `api.py`. The frontend module is served from the integration directory with a versioned URL.

## Tests

Use Python 3.14 with bleak, bleak-retry-connector, dbus-fast, voluptuous and PyYAML. For frontend tests, install Playwright for Node and Chrome. To use another Chromium browser, set `CHROMIUM_PATH` to its executable. Run these commands from the repository root.

```sh
python -m unittest discover -s tests
node tests/card.cjs
node tests/languages.cjs
node tests/touch.cjs
```

These tests use simulated devices, BLE messages and dashboard states. They do not operate real heaters. For hardware testing, start with the group off, verify every device individually and keep a way to turn each heater off directly.

The bundled icons and logos match the [Home Assistant Brands entry](https://github.com/home-assistant/brands/tree/master/custom_integrations/terma_moa_blue).

## Technical Details

### Protocol Reverse Engineering

This integration was developed through reverse engineering of the Terma BlueLine Next mobile app using Frida instrumentation.

**Key findings:**
- Device uses Bluetooth Low Energy (BLE) GATT protocol
- Service UUID: `d97352b0-d19e-11e2-9e96-0800200c9a66`
- Operating modes: `0x20` (OFF), `0x21` (ON)
- Temperature format: Little-endian 16-bit integer (value × 10)
- Requires Bluetooth pairing with PIN `123456`

### BLE Characteristics

| UUID | Function | Format |
|------|----------|--------|
| `d97352b1` | Room temperature | `[current_low, current_high, target_low, target_high]` |
| `d97352b2` | Element temperature | `[current_low, current_high, target_low, target_high]` |
| `d97352b3` | Operating mode | `[mode, 0x00, 0x00, 0x00]` |

### Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

### Reverse Engineering Process

The protocol was reverse-engineered using:
- Frida instrumentation framework
- Android app decompilation (JADX)
- BLE packet capture (Wireshark)
- Runtime hooking of Bluetooth GATT operations
