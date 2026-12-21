"""Climate platform for Terma MOA Blue."""
from __future__ import annotations

from typing import Any

from bleak.exc import BleakError

from homeassistant.components.climate import (
    ClimateEntity,
    ClimateEntityFeature,
    HVACAction,
    HVACMode,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import ATTR_TEMPERATURE, UnitOfTemperature
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import (
    DOMAIN,
    MAX_ELEMENT_TEMP,
    MAX_ROOM_TEMP,
    MIN_ELEMENT_TEMP,
    MIN_ROOM_TEMP,
    OperatingMode,
)
from .coordinator import TermaMoaBlueCoordinator
from .thermostat import CONTROL


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Terma MOA Blue climate entities."""
    coordinator: TermaMoaBlueCoordinator = hass.data[DOMAIN][entry.entry_id]

    async_add_entities(
        [
            TermaMoaBlueClimate(coordinator, use_room_temp=True),
            TermaMoaBlueClimate(coordinator, use_room_temp=False),
        ]
    )


class TermaMoaBlueClimate(CoordinatorEntity[TermaMoaBlueCoordinator], ClimateEntity):
    """Representation of a Terma MOA Blue climate entity."""

    _attr_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_supported_features = (
        ClimateEntityFeature.TARGET_TEMPERATURE | ClimateEntityFeature.TURN_OFF
    )
    _attr_hvac_modes = [HVACMode.OFF, HVACMode.HEAT]
    _attr_has_entity_name = True

    def __init__(
        self, coordinator: TermaMoaBlueCoordinator, use_room_temp: bool
    ) -> None:
        """Initialize the climate entity."""
        super().__init__(coordinator)
        self._use_room_temp = use_room_temp

        # Set entity attributes
        device_name = coordinator.device.name
        if use_room_temp:
            self._attr_translation_key = "room_climate"
            self._attr_unique_id = f"{coordinator.device.address}_room_climate"
            self._attr_min_temp = MIN_ROOM_TEMP
            self._attr_max_temp = MAX_ROOM_TEMP
        else:
            self._attr_translation_key = "element_climate"
            self._attr_unique_id = f"{coordinator.device.address}_element_climate"
            self._attr_min_temp = MIN_ELEMENT_TEMP
            self._attr_max_temp = MAX_ELEMENT_TEMP

        self._attr_device_info = {
            "identifiers": {(DOMAIN, coordinator.device.address)},
            "name": device_name,
            "manufacturer": "Terma",
            "model": "MOA Blue",
        }

    @property
    def suggested_object_id(self) -> str:
        """Keep the original ID base even when a heater is paired again."""
        return "Room Temperature" if self._use_room_temp else "Element Temperature"

    @property
    def extra_state_attributes(self):
        if self._use_room_temp or self.hass is None:
            return None
        return {"terma_element": True,
                "terma_thermostat": self.hass.data[CONTROL].status(self.entity_id)}

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        if not self._use_room_temp:
            controller = self.hass.data[CONTROL]
            controller.add(self)
            self.async_on_remove(lambda: controller.remove(self))

    @callback
    def _handle_coordinator_update(self):
        if not self._use_room_temp and self.available:
            self.hass.data[CONTROL].observed_off(self)
        super()._handle_coordinator_update()

    @property
    def current_temperature(self) -> float | None:
        """Return the current temperature."""
        if self._use_room_temp:
            return self.coordinator.device.current_room_temp
        return self.coordinator.device.current_element_temp

    @property
    def target_temperature(self) -> float | None:
        """Return the target temperature."""
        if self._use_room_temp:
            return self.coordinator.device.target_room_temp
        return self.coordinator.device.target_element_temp

    @property
    def hvac_mode(self) -> HVACMode:
        """Return hvac operation mode."""
        mode = self.coordinator.device.mode

        # Nové hodnoty z Frida: OFF=0x20, ON=0x21
        # Ale zařízení může vracet i 0x00 (vypnuto manuálně)
        if mode in (OperatingMode.OFF, OperatingMode.OFF_MANUAL):  # 0x20 nebo 0x00
            return HVACMode.OFF
        
        if mode == OperatingMode.ON:  # 0x21 (33)
            return HVACMode.HEAT

        # Fallback pro staré režimy (pokud se ještě používají)
        if self._use_room_temp:
            if mode in (OperatingMode.ROOM_TEMP_MANUAL, OperatingMode.ROOM_TEMP_SCHEDULE):
                return HVACMode.HEAT
        else:
            if mode in (
                OperatingMode.ELEMENT_TEMP_MANUAL,
                OperatingMode.ELEMENT_TEMP_SCHEDULE,
                OperatingMode.MANUAL,
            ):
                return HVACMode.HEAT

        return HVACMode.OFF

    @property
    def hvac_action(self) -> HVACAction:
        """Return the current running hvac operation."""
        if self.hvac_mode == HVACMode.OFF:
            return HVACAction.OFF

        current = self.current_temperature
        target = self.target_temperature

        if current is None or target is None:
            return HVACAction.IDLE

        # Simple logic: if current is below target, assume heating
        if current < target - 0.5:
            return HVACAction.HEATING
        return HVACAction.IDLE

    async def async_set_temperature(self, **kwargs: Any) -> None:
        """Accept HA's optional hvac_mode in the same BLE session."""
        if (temperature := kwargs.get(ATTR_TEMPERATURE)) is not None:
            await self._apply(kwargs.get("hvac_mode"), temperature)

    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        """Set power without a separate refresh connection."""
        await self._apply(hvac_mode)

    async def async_thermostat_off(self):
        await self._apply(HVACMode.OFF, internal=True)

    async def async_thermostat_heat(self, target, still_wanted):
        """Targets supplied by the built-in controller are always Celsius."""
        try:
            await self.coordinator.device.apply(
                room=False, temperature=target, mode=OperatingMode.ON,
                still_wanted=still_wanted,
            )
        finally:
            self.coordinator.async_update_listeners()

    async def _apply(
        self, hvac_mode: HVACMode | None, temperature: float | None = None,
        *, internal: bool = False,
    ) -> None:
        modes = {HVACMode.OFF: OperatingMode.OFF, HVACMode.HEAT: OperatingMode.ON}
        if hvac_mode is not None and hvac_mode not in modes:
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="unsupported_mode"
            )
        if not internal and hvac_mode == HVACMode.OFF:
            if self.hass.data[CONTROL].external_stop(self.coordinator):
                return
        device = self.coordinator.device
        try:
            await device.apply(
                room=self._use_room_temp,
                temperature=temperature,
                mode=modes.get(hvac_mode),
            )
        except (BleakError, OSError, EOFError, ValueError) as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="unconfirmed",
                translation_placeholders={"address": device.address},
            ) from err
        finally:
            # Notify both climate entities and sensors of verified fields, even
            # if a later step failed. Keep the regular full poll on schedule.
            self.coordinator.async_update_listeners()
