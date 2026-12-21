"""Server-side room control. A dashboard is only a client of this service."""
from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
import logging
import math
from typing import Any

import voluptuous as vol

from homeassistant.auth.permissions.const import POLICY_CONTROL, POLICY_READ
from homeassistant.core import callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.event import async_track_state_change_event, async_track_time_interval
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.storage import Store

from .const import DOMAIN, MAX_ELEMENT_TEMP, MIN_ELEMENT_TEMP

CONTROL = DOMAIN + "_thermostats"
_LOGGER = logging.getLogger(__name__)
SCHEMA = vol.Schema({
    vol.Required("heaters"): vol.All([str], vol.Length(min=1)),
    vol.Required("mode"): vol.In(["off", "auto", "manual", "adjust", "preset"]),
    vol.Optional("sensor"): str,
    vol.Optional("room", default=24): vol.All(vol.Coerce(float), vol.Range(min=15, max=30)),
    vol.Optional("element", default=45): vol.All(vol.Coerce(float), vol.Range(min=MIN_ELEMENT_TEMP, max=MAX_ELEMENT_TEMP)),
    vol.Optional("hysteresis", default=1): vol.All(vol.Coerce(float), vol.Range(min=0.1, max=5)),
})


def temperature(state):
    """Missing, nonfinite or non-temperature states must never start heating."""
    if state is None or state.attributes.get("restored"):
        return None
    if datetime.now(UTC) - state.last_reported > timedelta(minutes=30):
        return None
    try:
        value = float(state.state)
    except (TypeError, ValueError):
        return None
    unit = state.attributes.get("unit_of_measurement")
    if unit == "°F":
        value = (value - 32) / 1.8
    elif unit != "°C":
        return None
    return value if math.isfinite(value) else None


@dataclass
class Group:
    ids: tuple[str, ...]
    keys: dict[str, str]
    mode: str = "off"
    sensor: str | None = None
    room: float = 24
    element: float = 45
    hysteresis: float = 1
    demand: bool = False
    issue: str | None = None
    failed: set[str] = field(default_factory=set)
    confirmed_on: set[str] = field(default_factory=set)
    force_off: set[str] = field(default_factory=set)
    unsub: Any = None
    worker: Any = None
    revision: int = 0


class Thermostats:
    """One active owner per element. No BLE activity until an explicit command."""

    def __init__(self, hass):
        self.hass = hass
        self.entities = {}
        self.groups = {}
        self.store = Store(hass, 1, DOMAIN + ".thermostats")
        self.settings_store = Store(hass, 1, DOMAIN + ".settings")
        self.settings = {}
        self.saved = {}
        self.alerts = {}
        self.lock = asyncio.Lock()
        self.ready = False

    async def setup(self):
        self.saved = await self.store.async_load() or {}
        self.settings = await self.settings_store.async_load() or {}
        self.hass.services.async_register(DOMAIN, "thermostat", self.command)
        async_at_started(self.hass, self._start)

    @callback
    def _start(self, hass):
        self.ready = True
        async_track_time_interval(hass, self._tick, timedelta(minutes=2))
        self._tick(None)

    def add(self, entity):
        self.entities[entity.entity_id] = entity
        if self.ready:
            self.hass.loop.call_soon(self._tick, None)

    def remove(self, entity):
        eid = entity.entity_id
        if self.entities.pop(eid, None) is not None and (g := self.groups.get(eid)):
            # An active group must not keep heating the other members on unload.
            self._stop(g, "offline")
            self._schedule(g)

    def external_stop(self, coordinator):
        """A direct off command must not be reversed on the next sensor event."""
        for eid, entity in self.entities.items():
            if entity.coordinator is coordinator and (g := self.groups.get(eid)):
                self._stop(g, "external")
                self._schedule(g)
                return True
        return False

    def observed_off(self, entity):
        """Respect a physical stop picked up by the normal BLE poll."""
        if (g := self.groups.get(entity.entity_id)) and g.demand and (
            entity.entity_id in g.confirmed_on and entity.hvac_mode == "off"
        ):
            self._stop(g, "external")
            self._schedule(g)

    def status(self, eid):
        if not (g := self.groups.get(eid)):
            if not (entity := self.entities.get(eid)):
                return None
            result = dict(self.alerts.get(eid, {}))
            if presets := self.settings.get(entity.unique_id):
                result["presets"] = presets
            return result or None
        return dict(heaters=list(g.ids), mode=g.mode, sensor=g.sensor, room=g.room,
                    element=g.element, hysteresis=g.hysteresis, demand=g.demand,
                    busy=g.worker is not None, failed=sorted(g.failed), issue=g.issue)

    def _publish(self, g):
        for eid in g.ids:
            if (entity := self.entities.get(eid)) and self.groups.get(eid) is g:
                entity.async_write_ha_state()

    def _new(self, ids):
        g = Group(ids, {eid: self.entities[eid].unique_id for eid in ids})
        for eid in ids:
            self.groups[eid] = g
        return g

    def _stop(self, g, issue=None):
        if g.unsub:
            g.unsub()
            g.unsub = None
        g.mode = "off"
        g.demand = False
        g.confirmed_on.clear()
        g.issue = issue
        g.force_off.update(g.ids)
        g.revision += 1

    def _evaluate(self, g):
        if g.mode == "manual":
            return True
        if g.mode != "auto":
            return False
        value = temperature(self.hass.states.get(g.sensor))
        if value is None:
            self._stop(g, "sensor")
            return False
        if value >= g.room:
            return False
        return g.demand or value < g.room - g.hysteresis

    @callback
    def _tick(self, now):
        if self.lock.locked():
            return
        for eid, entity in list(self.entities.items()):
            # On startup recover only heaters previously claimed by this controller.
            if entity.unique_id in self.saved and eid not in self.groups:
                group = self._new((eid,))
                self._stop(group, "restart")
        for g in list({id(g): g for g in self.groups.values()}.values()):
            if g.mode != "off" or g.force_off:
                self._schedule(g)

    async def command(self, call):
        try:
            data = SCHEMA(dict(call.data))
        except vol.Invalid as err:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="invalid_request"
            ) from err
        if not all(math.isfinite(data[k]) for k in ("room", "element", "hysteresis")):
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="invalid_temperature"
            )
        ids = tuple(dict.fromkeys(data["heaters"]))
        mode, sensor = data["mode"], data.get("sensor") or None
        if call.context.user_id:
            user = await self.hass.auth.async_get_user(call.context.user_id)
            if (not user or any(not user.permissions.check_entity(i, POLICY_CONTROL) for i in ids)
                    or sensor and not user.permissions.check_entity(sensor, POLICY_READ)):
                raise ServiceValidationError(
                    translation_domain=DOMAIN, translation_key="access_denied"
                )
        async with self.lock:
            if not self.ready:
                raise ServiceValidationError(
                    translation_domain=DOMAIN, translation_key="starting"
                )
            existing = [self.groups[i] for i in ids if i in self.groups]
            exact = next((g for g in existing if set(g.ids) == set(ids)), None)
            if mode != "off" and any(g is not exact for g in existing):
                raise ServiceValidationError(
                    translation_domain=DOMAIN, translation_key="group_conflict"
                )
            if mode == "preset" and existing:
                raise ServiceValidationError(
                    translation_domain=DOMAIN, translation_key="active_settings"
                )
            if mode == "adjust":
                if not exact or exact.mode == "off" or sensor != exact.sensor:
                    raise ServiceValidationError(
                        translation_domain=DOMAIN, translation_key="check_group"
                    )
                mode = exact.mode
            if mode == "off":
                for g in {id(g): g for g in existing}.values():
                    if not set(g.ids).issubset(ids):
                        raise ServiceValidationError(
                            translation_domain=DOMAIN, translation_key="full_group"
                        )
                for g in {id(g): g for g in existing}.values():
                    self._stop(g)
                    self._schedule(g)
                ids = tuple(i for i in ids if i in self.entities and i not in self.groups)
                if not ids and existing:
                    return
            if not ids or any(i not in self.entities for i in ids):
                raise ServiceValidationError(
                    translation_domain=DOMAIN, translation_key="select_elements"
                )
            if mode == "preset":
                self._remember(ids, data)
                for eid in ids:
                    self.entities[eid].async_write_ha_state()
                return
            if mode != "off" and any(not self.entities[i].available for i in ids):
                raise ServiceValidationError(
                    translation_domain=DOMAIN, translation_key="unavailable"
                )
            if exact and exact.mode == "off":
                raise ServiceValidationError(
                    translation_domain=DOMAIN, translation_key="wait_off"
                )
            if mode == "auto" and (not sensor or not sensor.startswith("sensor.")
                                   or temperature(self.hass.states.get(sensor)) is None):
                raise ServiceValidationError(
                    translation_domain=DOMAIN, translation_key="select_sensor"
                )
            if not exact:
                # Persist only pending stops, never an instruction to start heating.
                keys = {i: self.entities[i].unique_id for i in ids}
                self.saved.update(dict.fromkeys(keys.values(), True))
                if mode != "off":
                    try:
                        await self.store.async_save(dict(self.saved))
                    except Exception:
                        for key in keys.values():
                            self.saved.pop(key, None)
                        raise
                else:
                    self._save_later()
                if any(i not in self.entities or self.entities[i].unique_id != keys[i] for i in ids):
                    raise ServiceValidationError(
                        translation_domain=DOMAIN, translation_key="changed"
                    )
            g = exact or self._new(ids)
            for eid in ids:
                self.alerts.pop(eid, None)
            if g.unsub:
                g.unsub()
                g.unsub = None
            if g.mode != mode or g.sensor != sensor:
                if g.demand and mode == "auto":
                    g.force_off.update(g.ids)
                g.confirmed_on.clear()
                g.demand = False
            g.mode, g.sensor = mode, sensor
            g.room, g.element, g.hysteresis = data["room"], data["element"], data["hysteresis"]
            g.revision += 1
            g.issue = None
            if mode == "off":
                self._stop(g)
            else:
                self._remember(ids, data)
            if mode == "auto":
                @callback
                def sensor_changed(event):
                    if g.mode == "auto":
                        self._schedule(g)
                g.unsub = async_track_state_change_event(self.hass, sensor, sensor_changed)
            self._schedule(g)

    def _remember(self, ids, data):
        preset = {key: data[key] for key in ("room", "element", "hysteresis")}
        preset["members"] = sorted(ids)
        for eid in ids:
            key = self.entities[eid].unique_id
            previous = self.settings.get(key, [])
            self.settings[key] = [preset] + [
                p for p in previous if p["members"] != preset["members"]
            ][:15]
        snapshot = dict(self.settings)
        self.settings_store.async_delay_save(lambda: snapshot, 1)

    def _schedule(self, g):
        demand = self._evaluate(g)
        if g.demand != demand:
            if not demand:
                g.confirmed_on.clear()
                g.force_off.update(g.ids)
            else:
                g.force_off.clear()
            g.demand = demand
            g.revision += 1
        if g.worker is None:
            g.worker = self.hass.async_create_task(self._run(g), eager_start=False)
        self._publish(g)

    def _save_later(self):
        snapshot = dict(self.saved)
        self.store.async_delay_save(lambda: snapshot, 0)

    async def _run(self, g):
        """Recheck the latest request between members, including an urgent stop."""
        try:
            while True:
                revision = g.revision
                for eid in g.ids:
                    if revision != g.revision:
                        break
                    entity = self.entities.get(eid)
                    if not entity or entity.unique_id != g.keys[eid] or (g.demand and not entity.available):
                        g.failed.add(eid)
                        if g.demand:
                            self._stop(g, "offline")
                        continue
                    heat = g.demand
                    try:
                        if heat:
                            if eid in g.confirmed_on and entity.hvac_mode == "off":
                                self._stop(g, "external")
                                break
                            if (entity.hvac_mode != "heat" or entity.target_temperature != g.element):
                                await entity.async_thermostat_heat(
                                    g.element, lambda: g.demand and revision == g.revision
                                )
                            if g.demand and entity.hvac_mode == "heat":
                                g.confirmed_on.add(eid)
                        elif eid in g.force_off or entity.hvac_mode != "off":
                            await entity.async_thermostat_off()
                            g.force_off.discard(eid)
                        g.failed.discard(eid)
                    except Exception:
                        _LOGGER.exception("Terma command not confirmed for %s", eid)
                        g.failed.add(eid)
                        if heat:
                            self._stop(g, "command")
                    self._publish(g)
                if revision == g.revision:
                    break
        finally:
            g.worker = None
            if g.mode == "off" and not g.force_off and not g.failed:
                for eid in g.ids:
                    self.groups.pop(eid, None)
                    self.saved.pop(g.keys[eid], None)
                    if g.issue:
                        self.alerts[eid] = {"issue": g.issue, "mode": "off"}
                    if entity := self.entities.get(eid):
                        entity.async_write_ha_state()
                self._save_later()
            else:
                self._publish(g)
