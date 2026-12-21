"""Simulated HA event loop and entities. No live HA or Bluetooth writes."""
import asyncio
from datetime import datetime, timedelta, UTC
import importlib
from pathlib import Path
import sys
import types
from types import SimpleNamespace as NS
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, Mock, patch

pkg = types.ModuleType("terma_room_test")
pkg.__path__ = [str(Path(__file__).resolve().parents[1] / "custom_components/terma_moa_blue")]
sys.modules[pkg.__name__] = pkg


class ValidationError(ValueError):
    def __init__(self, *, translation_domain, translation_key):
        self.translation_domain = translation_domain
        self.translation_key = translation_key
        super().__init__(translation_key)


class Memory:
    def __init__(self, *args):
        self.data = {}

    async def async_save(self, data):
        self.data = data

    async def async_load(self):
        return self.data

    def async_delay_save(self, func, delay):
        self.data = func()


def subscribe(hass, sensor, fn):
    hass.listener = fn
    return lambda: setattr(hass, "listener", None)


with patch.dict(sys.modules, {
    "homeassistant.auth.permissions.const": NS(POLICY_CONTROL="control", POLICY_READ="read"),
    "homeassistant.core": NS(callback=lambda f: f),
    "homeassistant.exceptions": NS(ServiceValidationError=ValidationError),
    "homeassistant.helpers.event": NS(async_track_state_change_event=subscribe,
                                      async_track_time_interval=Mock()),
    "homeassistant.helpers.start": NS(async_at_started=lambda h, f: f(h)),
    "homeassistant.helpers.storage": NS(Store=Memory),
}):
    module = importlib.import_module("terma_room_test.thermostat")

IDS = ["climate.first", "climate.second"]
SENSOR = "sensor.bathroom"


class Element:
    available = True
    target_temperature = None
    hvac_mode = "off"
    fail_off = False
    fail_on = False

    def __init__(self, eid, calls):
        self.unique_id = eid + "_element_climate"
        self.coordinator = object()
        self.entity_id = eid
        self.calls = calls
        self.async_write_ha_state = Mock()

    async def async_thermostat_heat(self, target, wanted):
        if wanted():
            self.calls.append((self.entity_id, target))
            self.hvac_mode = "heat"
            if self.fail_on:
                raise TimeoutError
            self.target_temperature = target

    async def async_thermostat_off(self):
        mode = "off"
        self.calls.append((self.entity_id, mode))
        if self.fail_off:
            raise TimeoutError
        self.hvac_mode = mode


class ThermostatTest(IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.calls = []
        self.sensor = NS(state="21.5", attributes={"unit_of_measurement":"°C"},
                         last_reported=datetime.now(UTC))
        self.hass = NS(states={SENSOR:self.sensor}, services=Mock(), listener=None,
                       loop=asyncio.get_running_loop(),
                       async_create_task=lambda coro, **kw: asyncio.create_task(coro))
        self.ctrl = module.Thermostats(self.hass)
        self.a, self.b = [Element(eid, self.calls) for eid in IDS]
        self.ctrl.add(self.a)
        self.ctrl.add(self.b)
        await self.ctrl.setup()

    async def send(self, mode, ids=IDS, user=None, **options):
        data = {"mode":mode, "heaters":ids, "sensor":SENSOR, **options}
        await self.ctrl.command(NS(data=data, context=NS(user_id=user)))

    async def done(self):
        for task in {g.worker for g in self.ctrl.groups.values() if g.worker}:
            await task

    async def change(self, value):
        self.sensor.state = value
        self.hass.listener(None)
        await self.done()

    async def test_hysteresis_and_adjust(self):
        self.assertEqual(self.calls, [])
        await self.send("auto")
        await self.done()
        self.assertEqual(self.calls, [(i,45) for i in IDS])
        await self.change("23.9")
        self.assertEqual(len(self.calls), 2)
        await self.send("adjust", element=50)
        await self.done()
        self.assertEqual(self.calls[2:], [(i,50) for i in IDS])
        await self.change("24")
        await self.change("23")
        self.assertEqual(self.calls[4:], [(i,"off") for i in IDS])
        await self.change("22.9")
        self.assertEqual(self.calls[6:], [(i,50) for i in IDS])

    async def test_no_sensor_requires_manual(self):
        with self.assertRaises(ValueError):
            await self.send("auto",sensor="")
        await self.send("manual", [IDS[0]], sensor="")
        await self.done()
        self.assertEqual(self.calls, [(IDS[0],45)])
        self.assertIsNone(self.hass.listener)
        await self.send("off",[IDS[0]])
        await self.done()
        self.assertEqual(self.ctrl.store.data, {})

    async def test_four_independent_then_four_together_then_three_plus_one(self):
        ids = IDS + ["climate.third", "climate.fourth"]
        for eid in ids[2:]:
            self.ctrl.add(Element(eid, self.calls))
        for index, eid in enumerate(ids):
            await self.send("manual", [eid], element=40+index, hysteresis=0.5+index)
        await self.done()
        self.assertEqual(len({id(g) for g in self.ctrl.groups.values()}), 4)
        self.assertCountEqual(self.calls, [(i, 40+j) for j,i in enumerate(ids)])
        with self.assertRaises(ValueError):
            await self.send("auto", ids)
        await self.send("off", ids)
        await self.done()
        self.assertFalse(self.ctrl.groups)
        self.calls.clear()
        await self.send("auto", ids, element=47)
        await self.done()
        self.assertEqual(self.calls, [(i,47) for i in ids])
        self.assertEqual(len({id(g) for g in self.ctrl.groups.values()}), 1)
        await self.send("off", ids)
        await self.done()
        remembered = self.ctrl.status(ids[2])["presets"]
        self.assertEqual([p["element"] for p in remembered], [47,42])
        await self.send("auto", ids[:3], element=46)
        await self.send("manual", ids[3:], element=38)
        await self.done()
        self.assertEqual(len({id(g) for g in self.ctrl.groups.values()}), 2)
        await self.change("25")
        self.assertEqual(self.calls[-3:],[(i,"off") for i in ids[:3]])
        last=self.ctrl.entities[ids[3]]
        self.assertEqual((last.hvac_mode,last.target_temperature),("heat",38))

    async def test_hysteresis_persists_without_heating(self):
        await self.send("preset", hysteresis=0.4)
        self.assertEqual(self.calls, [])
        self.assertFalse(self.ctrl.groups)
        ctrl=module.Thermostats(self.hass)
        ctrl.settings_store=self.ctrl.settings_store
        ctrl.add(self.a)
        ctrl.add(self.b)
        self.ctrl=ctrl
        await ctrl.setup()
        self.assertEqual(ctrl.status(IDS[0])["presets"][0]["hysteresis"],0.4)
        self.sensor.state="23.6"
        await self.send("auto", hysteresis=0.4)
        await self.done()
        self.assertFalse(self.calls)
        await self.change("23.5")
        self.assertEqual(self.calls, [(i,45) for i in IDS])
        await self.send("off")
        await self.done()
        self.assertEqual(ctrl.status(IDS[1])["presets"][0]["hysteresis"],0.4)

    async def test_loss_of_sensor_stops_and_does_not_restart(self):
        await self.send("auto")
        await self.done()
        await self.change("unavailable")
        self.assertEqual(self.calls[-2:], [(i,"off") for i in IDS])
        self.assertIsNone(self.hass.listener)
        self.assertEqual(self.ctrl.status(IDS[0])["issue"], "sensor")
        self.assertFalse(self.ctrl.groups)

    async def test_invalid_fahrenheit_and_old_reading(self):
        for v in ("unknown","NaN","inf",""):
            self.sensor.state = v
            with self.assertRaises(ValueError):
                await self.send("auto")
        self.sensor.state="68"
        self.sensor.attributes["unit_of_measurement"]="°F"
        self.assertAlmostEqual(module.temperature(self.sensor),20)
        await self.send("auto")
        await self.done()
        self.sensor.last_reported -= timedelta(minutes=31)
        self.ctrl._tick(None)
        await self.done()
        self.assertEqual(self.calls[-2:], [(i,"off") for i in IDS])

    async def test_stop_during_first_command(self):
        first = asyncio.Event()
        resume = asyncio.Event()
        async def hold(target, wanted):
            first.set()
            await resume.wait()
            self.assertFalse(wanted())
        self.a.async_thermostat_heat=hold
        await self.send("manual")
        await first.wait()
        await self.send("off")
        resume.set()
        await self.done()
        self.assertEqual(self.calls, [(i,"off") for i in IDS])

    async def test_off_failure_does_not_skip_second(self):
        self.a.fail_off=True
        with self.assertLogs(module._LOGGER, "ERROR"):
            await self.send("off")
            await self.done()
        self.assertEqual(self.calls,[(i,"off") for i in IDS])
        self.assertEqual(self.ctrl.status(IDS[0])["failed"],[IDS[0]])
        self.a.fail_off=False
        self.ctrl._tick(None)
        await self.done()
        self.assertEqual(self.calls[2:],[(IDS[0],"off")])
        self.assertFalse(self.ctrl.groups)

    async def test_unconfirmed_start_stops_group(self):
        self.b.fail_on=True
        with self.assertLogs(module._LOGGER, "ERROR"):
            await self.send("manual")
            await self.done()
        self.assertEqual(self.calls[-2:],[(i,"off") for i in IDS])
        self.assertFalse(self.ctrl.groups)

    async def test_external_stop_releases_group(self):
        await self.send("auto")
        await self.done()
        self.assertTrue(self.ctrl.external_stop(self.a.coordinator))
        await self.done()
        self.assertEqual(self.calls[-2:],[(i,"off") for i in IDS])
        self.assertIsNone(self.hass.listener)

    async def test_physical_stop_does_not_restart(self):
        await self.send("manual")
        await self.done()
        self.a.hvac_mode = "off"
        self.ctrl.observed_off(self.a)
        await self.done()
        self.assertFalse(self.ctrl.groups)
        self.assertEqual(self.b.hvac_mode, "off")

    async def test_overlap_permissions_and_invalid_targets(self):
        user=NS(permissions=NS(check_entity=lambda eid, policy:eid!=IDS[1]))
        self.hass.auth=NS(async_get_user=AsyncMock(return_value=user))
        with self.assertRaises(ValueError):
            await self.send("auto",user="guest")
        for options in ({"element":61},{"hysteresis":0},{"room":float("nan")},{"ids":["switch.test"]}):
            with self.assertRaises(ValueError):
                await self.send("manual",**options)
        self.assertFalse(self.calls)
        await self.send("manual")
        await self.done()
        with self.assertRaises(ValueError):
            await self.send("auto",[IDS[0]])

    async def test_restart_only_turns_off_previously_owned_heaters(self):
        await self.send("manual",[IDS[1]])
        await self.done()
        ctrl=module.Thermostats(self.hass)
        ctrl.store=self.ctrl.store
        ctrl.add(self.a)
        ctrl.add(self.b)
        self.ctrl=ctrl
        await ctrl.setup()
        await self.done()
        self.assertEqual(self.calls, [(IDS[1],45),(IDS[1],"off")])
        self.assertFalse(ctrl.store.data)
