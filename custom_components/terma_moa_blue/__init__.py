"""Terma MOA Blue integration for Home Assistant."""
from __future__ import annotations

import logging
from pathlib import Path

from homeassistant.components import bluetooth, frontend
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import config_validation as cv, device_registry as dr

from .api import TermaBLEGate
from .const import DOMAIN
from .coordinator import TermaMoaBlueCoordinator
from .thermostat import CONTROL, Thermostats

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [Platform.CLIMATE, Platform.SENSOR]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Register one module and one controller for all entries."""
    controller = Thermostats(hass)
    hass.data[CONTROL] = controller
    await controller.setup()
    url = f"/{DOMAIN}/thermostat.js"
    path = Path(__file__).with_name("thermostat.js")
    try:
        await hass.http.async_register_static_paths([StaticPathConfig(url, str(path), False)])
        frontend.add_extra_js_url(hass, url + "?v=1.0.25")
    except Exception:
        _LOGGER.exception("Cannot register Terma thermostat card")
    return True


def get_gate(hass: HomeAssistant) -> TermaBLEGate:
    """Share one slot between setup, commands and polling."""
    return hass.data.setdefault(f"{DOMAIN}_ble_gate", TermaBLEGate())


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Terma MOA Blue from a config entry."""
    address = entry.data["address"]

    ble_device = bluetooth.async_ble_device_from_address(
        hass, address.upper(), connectable=True
    )
    if not ble_device:
        raise ConfigEntryNotReady(
            translation_domain=DOMAIN, translation_key="not_found",
            translation_placeholders={"address": address},
        )

    gate = get_gate(hass)
    coordinator = TermaMoaBlueCoordinator(hass, ble_device, gate)

    try:
        await coordinator.async_config_entry_first_refresh()
    except Exception as err:
        raise ConfigEntryNotReady(
            translation_domain=DOMAIN, translation_key="connect_failed",
            translation_placeholders={"address": address},
        ) from err

    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN][entry.entry_id] = coordinator

    # Register device with manufacturer info
    device_registry = dr.async_get(hass)
    device_registry.async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, address)},
        name=entry.title,
        manufacturer="Terma",
        model="MOA Blue",
        hw_version="1.0",
        configuration_url="https://en.termaheat.com/moa-blue-intelligent-electric-radiators",
    )

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    if unload_ok := await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        coordinator: TermaMoaBlueCoordinator = hass.data[DOMAIN].pop(entry.entry_id)
        await coordinator.async_shutdown()

    return unload_ok
