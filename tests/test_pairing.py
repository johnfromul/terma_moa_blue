"""Simulate BlueZ with real dbus-fast messages and a radio-free HA flow."""
import asyncio
import importlib
from pathlib import Path
import sys
import types
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, patch

from bleak.backends.device import BLEDevice
from bleak.exc import BleakError
from dbus_fast import Message, MessageType, Variant

pkg = types.ModuleType("terma_pair_test")
pkg.__path__ = [str(Path(__file__).resolve().parents[1] / "custom_components/terma_moa_blue")]
sys.modules[pkg.__name__] = pkg
pairing = importlib.import_module("terma_pair_test.pairing")
api = importlib.import_module("terma_pair_test.api")
ADDR = "AA:BB:CC:DD:EE:FF"
PATH = "/org/bluez/hci0/dev_AA_BB_CC_DD_EE_FF"
DEVICE = BLEDevice(ADDR, "Terma Wireless", {"path": PATH})


def request(member, path=PATH, sender=":1.42"):
    return Message(path=pairing._AGENT, interface="org.bluez.Agent1", member=member,
                   sender=sender, serial=3, signature="o", body=[path])


class Bus:
    def __init__(self):
        self.paired = False
        self.bonded = False
        self.save_bond = True
        self.expose_bonded = True
        self.calls = []
        self.failure = None
        self.closed = False
        self.handler = None

    async def connect(self):
        return self

    def disconnect(self):
        self.closed = True

    def add_message_handler(self, handler):
        self.handler = handler

    def remove_message_handler(self, handler):
        assert self.handler is handler
        self.handler = None

    async def call(self, msg):
        self.calls.append(msg.member)
        msg.serial = 9
        if msg.member == "GetAll":
            assert msg.path == PATH and msg.body == ["org.bluez.Device1"]
            props = {"Paired": Variant("b", self.paired), "Trusted": Variant("b", True)}
            if self.expose_bonded:
                props["Bonded"] = Variant("b", self.bonded)
            result = Message.new_method_return(msg, "a{sv}", [props])
            result.sender = ":1.42"
            return result
        if msg.member == "RegisterAgent":
            assert msg.body == [pairing._AGENT, "KeyboardOnly"]
        if msg.member == "Pair":
            assert msg.path == PATH
            assert self.handler(request("RequestPasskey")).body == [123456]
            if self.failure == "timeout":
                raise TimeoutError
            if self.failure == "cancel":
                raise asyncio.CancelledError
            if self.failure:
                return Message.new_error(msg, "org.bluez.Error.AuthenticationFailed", "rejected")
            self.paired = True
            self.bonded = self.save_bond
        return Message.new_method_return(msg)


class TestPairing(IsolatedAsyncioTestCase):
    def setUp(self):
        self.bus = Bus()
        self.gate = api.TermaBLEGate()
        self.enterContext(patch.object(pairing, "MessageBus", return_value=self.bus))
        self.read = self.enterContext(patch.object(api.TermaMoaBlueDevice, "update", new_callable=AsyncMock))

    async def test_pair_and_read(self):
        await pairing.pair_and_check(DEVICE, self.gate)
        self.assertEqual(self.bus.calls, ["GetAll", "RegisterAgent", "Pair", "GetAll", "UnregisterAgent"])
        self.assertTrue(self.bus.closed)
        self.assertIsNone(self.bus.handler)
        self.read.assert_awaited_once()

    async def test_pin_only_for_selected_path_and_daemon(self):
        handler = pairing._agent(":1.42", PATH)
        self.assertEqual(handler(request("RequestPinCode")).body, ["123456"])
        for msg in (request("RequestPasskey", PATH+"1"), request("RequestPinCode", sender=":1.56"),
                    request("RequestAuthorization"), request("RequestConfirmation")):
            self.assertEqual(handler(msg).message_type, MessageType.ERROR)

    async def test_paired_skip_agent(self):
        self.bus.paired = True
        self.bus.bonded = True
        await pairing.pair_and_check(DEVICE, self.gate)
        self.assertEqual(self.bus.calls, ["GetAll"])
        self.read.assert_awaited_once()

    async def test_unsaved_bond_after_pairing(self):
        self.bus.save_bond = False
        with patch.object(pairing.asyncio, "sleep", new_callable=AsyncMock):
            with self.assertRaisesRegex(pairing.PairingError, "bond_not_saved"):
                await pairing.pair_and_check(DEVICE, self.gate)
        self.assertEqual(self.bus.calls.count("Pair"), 1)
        self.assertEqual(self.bus.calls[-1], "UnregisterAgent")
        self.assertTrue(self.bus.closed)
        self.read.assert_not_awaited()

    async def test_existing_temporary_pairing_is_preserved(self):
        self.bus.paired = True
        with patch.object(pairing.asyncio, "sleep", new_callable=AsyncMock):
            with self.assertRaisesRegex(pairing.PairingError, "bond_not_saved"):
                await pairing.pair_and_check(DEVICE, self.gate)
        self.assertEqual(set(self.bus.calls), {"GetAll"})
        self.read.assert_not_awaited()

    async def test_delayed_bond(self):
        self.bus.save_bond = False
        async def settle(delay):
            self.bus.bonded = True
        with patch.object(pairing.asyncio, "sleep", side_effect=settle):
            await pairing.pair_and_check(DEVICE, self.gate)
        self.assertEqual(self.bus.calls.count("GetAll"), 3)
        self.read.assert_awaited_once()

    async def test_older_bluez_still_requires_pair_and_read(self):
        self.bus.expose_bonded = False
        await pairing.pair_and_check(DEVICE, self.gate)
        self.assertEqual(self.bus.calls.count("Pair"), 1)
        self.read.assert_awaited_once()

    async def test_failed_validation_preserves_bond(self):
        self.read.side_effect = BleakError("read failed")
        with self.assertRaisesRegex(pairing.PairingError, "verify_failed"):
            await pairing.pair_and_check(DEVICE, self.gate)
        self.assertTrue(self.bus.paired)
        self.assertNotIn("RemoveDevice", self.bus.calls)

    async def test_nonlocal_and_wrong_paths_rejected(self):
        for details in ({}, {"path": PATH+"1"}, {"path": "/proxy"}):
            with self.assertRaisesRegex(pairing.PairingError, "local_only"):
                await pairing.pair_and_check(BLEDevice(ADDR, "Test", details), self.gate)
        self.assertEqual(self.bus.calls, [])

    async def test_cancel_timeout_rejection(self):
        for reason, error in (("timeout", "pair_timeout"), ("cancel", None), ("reject", "pair_failed")):
            self.bus.calls.clear()
            self.bus.failure = reason
            ctx = (self.assertRaisesRegex(pairing.PairingError, error) if error
                   else self.assertRaises(asyncio.CancelledError))
            with ctx:
                await pairing.pair_and_check(DEVICE, api.TermaBLEGate())
            self.assertEqual("CancelPairing" in self.bus.calls, reason != "reject")
            self.assertEqual(self.bus.calls[-1], "UnregisterAgent")
            self.assertIsNone(self.bus.handler)
            self.assertTrue(self.bus.closed)
            self.read.assert_not_awaited()


class FakeFlow:
    def __init_subclass__(cls, domain):
        cls.domain = domain

    def _async_current_ids(self):
        return set()

    async def async_set_unique_id(self, address, **kwargs):
        self.unique_id = address

    def _abort_if_unique_id_configured(self):
        assert self.unique_id == ADDR

    def _result(self, **kwargs):
        return kwargs

    async_show_form = async_show_progress = async_show_progress_done = _result
    async_create_entry = async_abort = _result


class TestFlow(IsolatedAsyncioTestCase):
    def setUp(self):
        self.info = SimpleNamespace(address=ADDR, name="Terma Wireless", service_uuids=[])
        self.scanners = [SimpleNamespace(ble_device=DEVICE)]
        bt = SimpleNamespace(
            async_scanner_devices_by_address=lambda *a, **k: self.scanners,
            async_discovered_service_info=lambda *a, **k: [self.info],
        )
        pkg.get_gate = lambda hass: api.TermaBLEGate()
        modules = {
            "homeassistant": SimpleNamespace(config_entries=SimpleNamespace(ConfigFlow=FakeFlow)),
            "homeassistant.components": SimpleNamespace(bluetooth=bt),
            "homeassistant.const": SimpleNamespace(CONF_ADDRESS="address"),
            "homeassistant.data_entry_flow": SimpleNamespace(FlowResult=dict),
        }
        with patch.dict(sys.modules, modules):
            self.module = importlib.import_module("terma_pair_test.config_flow")
        self.pair = self.enterContext(patch.object(self.module, "pair_and_check", new_callable=AsyncMock))
        self.flow = self.module.ConfigFlow()
        self.flow.hass = SimpleNamespace(
            async_create_task=lambda coro, **kw: asyncio.create_task(coro)
        )
        self.flow.context = {}

    async def test_rescan_then_user_selects_and_confirms(self):
        self.scanners.clear()
        form = await self.flow.async_step_user()
        self.assertEqual(form["step_id"], "rescan")
        self.scanners.append(SimpleNamespace(ble_device=DEVICE))
        form = await self.flow.async_step_rescan({})
        selection = form["data_schema"]({"address": ADDR})
        self.assertEqual((await self.flow.async_step_user(selection))["step_id"], "bluetooth_confirm")
        self.pair.assert_not_awaited()
        task = (await self.flow.async_step_bluetooth_confirm({}))["progress_task"]
        await task
        self.assertEqual((await self.flow.async_step_pairing())["next_step_id"], "finish")
        self.assertEqual((await self.flow.async_step_finish())["data"], {"address": ADDR})
        self.pair.assert_awaited_once()

    async def test_auto_discovery_does_not_pair_until_confirmed_and_can_retry(self):
        form = await self.flow.async_step_bluetooth(self.info)
        self.assertEqual(form["step_id"], "bluetooth_confirm")
        self.pair.assert_not_awaited()
        self.pair.side_effect = [pairing.PairingError("verify_failed"), None]
        await (await self.flow.async_step_bluetooth_confirm({}))["progress_task"]
        self.assertEqual((await self.flow.async_step_pairing())["next_step_id"], "bluetooth_confirm")
        self.assertEqual((await self.flow.async_step_bluetooth_confirm())["errors"]["base"], "verify_failed")
        await (await self.flow.async_step_bluetooth_confirm({}))["progress_task"]
        self.assertEqual((await self.flow.async_step_pairing())["next_step_id"], "finish")
