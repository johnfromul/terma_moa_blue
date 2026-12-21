"""Radio-free tests. Run with python -m unittest discover -s tests."""
import asyncio
import importlib
from pathlib import Path
import struct
import sys
import types
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from bleak.backends.device import BLEDevice
from bleak.exc import BleakError

# Load the actual BLE layer without running Home Assistant's integration setup.
pkg = types.ModuleType("terma_test")
pkg.__path__ = [str(Path(__file__).resolve().parents[1] / "custom_components/terma_moa_blue")]
sys.modules[pkg.__name__] = pkg
api = importlib.import_module("terma_test.api")
Mode = api.OperatingMode


class Radio:
    def __init__(self):
        self.events = []
        self.data = {}
        self.busy = False
        self.fail_once = False
        self.bad_read = False
        self.block = asyncio.Event()
        self.block.set()
        self.started = asyncio.Event()

    async def connect(self, cls, device, name, **kwargs):
        if self.busy:
            raise AssertionError("overlapping BLE sessions")
        self.events.append(("connect", device.address, api.monotonic()))
        if self.fail_once:
            self.fail_once = False
            raise BleakError("transient connection failure")
        self.busy = True
        self.started.set()
        return Client(self, device.address)


class Client:
    is_connected = True

    def __init__(self, radio, address):
        self.radio = radio
        self.address = address

    async def read_gatt_char(self, char):
        await self.radio.block.wait()
        if self.radio.bad_read:
            return b""
        default = b"\x20" if char == api.CHAR_MODE else struct.pack("<HH", 201, 230)
        return self.radio.data.get((self.address, char), default)

    async def write_gatt_char(self, char, data):
        await asyncio.sleep(0)
        self.radio.events.append(("write", self.address, char, data))
        self.radio.data[self.address, char] = data

    async def disconnect(self):
        await asyncio.sleep(0)
        self.radio.busy = False
        self.radio.events.append(("disconnect", self.address, api.monotonic()))


class TestTerma(IsolatedAsyncioTestCase):
    def setUp(self):
        self.radio = Radio()
        self.enterContext(patch.object(api, "establish_connection", self.radio.connect))
        self.enterContext(patch.object(api, "SETTLE_TIME", 0))
        self.enterContext(patch.object(api, "SESSION_GAP", 0.02))
        gate = api.TermaBLEGate()
        self.a, self.b = [
            api.TermaMoaBlueDevice(BLEDevice(key, "Terma", {}), gate)
            for key in ("A", "B")
        ]

    def connections(self):
        return [e[1] for e in self.radio.events if e[0] == "connect"]

    async def test_stop_after_setpoint_skips_power_on(self):
        checks = iter((True, False))
        await self.a.apply(room=False, temperature=45, mode=Mode.ON,
                           still_wanted=lambda: next(checks))
        self.assertEqual(self.a.target_element_temp, 45)
        self.assertNotIn(("A", api.CHAR_MODE), self.radio.data)

    async def test_dual_heat_and_poll(self):
        await asyncio.gather(
            self.a.apply(room=False, temperature=45, mode=Mode.ON),
            self.b.apply(room=False, temperature=50, mode=Mode.ON),
            self.a.update(),
        )
        self.assertEqual(self.connections(), ["A", "B", "A"])
        self.assertEqual((self.a.target_element_temp, self.b.target_element_temp), (45, 50))
        self.assertEqual((self.a.mode, self.b.mode), (Mode.ON, Mode.ON))
        ends = [e[2] for e in self.radio.events if e[0] == "disconnect"]
        starts = [e[2] for e in self.radio.events if e[0] == "connect"]
        for start, end in zip(starts[1:], ends):
            self.assertGreaterEqual(start - end, 0.019)

    async def test_retry_yields_to_other_heater_without_reordering_same_heater(self):
        self.radio.fail_once = True
        await asyncio.gather(
            self.a.apply(room=False, mode=Mode.ON),
            self.b.apply(room=False, mode=Mode.OFF),
            self.a.apply(room=False, mode=Mode.OFF),
        )
        self.assertEqual(self.connections(), ["A", "B", "A", "A"])
        self.assertEqual((self.a.mode, self.b.mode), (Mode.OFF, Mode.OFF))

    async def test_failed_readback_never_replays_or_starts_heat(self):
        self.radio.bad_read = True
        with self.assertRaises(BleakError):
            await self.a.apply(room=False, temperature=40, mode=Mode.ON)
        self.assertEqual(self.connections(), ["A"])
        self.assertEqual(self.radio.data, {("A", api.CHAR_ELEMENT_TEMP): b"\0\0\x90\x01"})
        self.assertIsNone(self.a.target_element_temp)
        self.assertFalse(self.radio.busy)

    async def test_cancellation_releases_adapter(self):
        self.radio.block.clear()
        task = asyncio.create_task(self.a.update())
        await self.radio.started.wait()
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.radio.block.set()
        await self.b.apply(room=False, mode=Mode.OFF)
        self.assertEqual(self.connections(), ["A", "B"])
        self.assertFalse(self.radio.busy)

    async def test_hung_write_verification_is_bounded(self):
        self.radio.block.clear()
        with patch.object(api, "SESSION_TIMEOUT", 0.03), self.assertRaises(TimeoutError):
            await self.a.apply(room=False, mode=Mode.OFF)
        self.assertFalse(self.radio.busy)
        self.assertEqual(self.connections(), ["A"])

    async def test_bad_temperature_does_not_connect(self):
        with self.assertRaises(ValueError):
            await self.a.apply(room=False, temperature=65, mode=Mode.ON)
        self.assertEqual(self.connections(), [])

    async def test_real_gap_between_two_concurrent_off_commands(self):
        with patch.object(api, "SESSION_GAP", 5.0):
            await asyncio.gather(
                self.a.apply(room=False, mode=Mode.OFF),
                self.b.apply(room=False, mode=Mode.OFF),
            )
        end = next(e[2] for e in self.radio.events if e[0] == "disconnect")
        start = next(e[2] for e in self.radio.events if e[:2] == ("connect", "B"))
        self.assertGreaterEqual(start - end, 4.999)
        self.assertEqual(self.connections(), ["A", "B"])
        self.assertEqual((self.a.mode, self.b.mode), (Mode.OFF, Mode.OFF))
