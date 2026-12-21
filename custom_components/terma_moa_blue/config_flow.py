"""Discover locally, get confirmation, then pair and verify before saving."""
from __future__ import annotations

import asyncio
import logging
from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.components import bluetooth
from homeassistant.const import CONF_ADDRESS
from homeassistant.data_entry_flow import FlowResult

from . import get_gate
from .const import DOMAIN, SERVICE_UUID
from .pairing import PairingError, local_path, pair_and_check

_LOGGER = logging.getLogger(__name__)


def _matches(info) -> bool:
    name = (info.name or "").casefold()
    return SERVICE_UUID in info.service_uuids or name.startswith(
        ("terma wireless", "terma moa", "moa blue")
    )


def _local_device(hass, address):
    """A stronger advertisement from a remote scanner must not hide a local one."""
    for scanner in bluetooth.async_scanner_devices_by_address(
        hass, address, connectable=True
    ):
        device = scanner.ble_device
        if device.address == address and local_path(device):
            return device
    return None


class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """One config entry per physical heater, with the original address ID."""

    VERSION = 1

    def __init__(self) -> None:
        self._choices: dict[str, str] = {}
        self._task: asyncio.Task | None = None
        self._error: str | None = None

    async def async_step_bluetooth(self, discovery_info) -> FlowResult:
        if not _matches(discovery_info):
            return self.async_abort(reason="not_supported")
        if not _local_device(self.hass, discovery_info.address):
            return self.async_abort(reason="local_only")
        await self.async_set_unique_id(discovery_info.address)
        self._abort_if_unique_id_configured()
        self._address = discovery_info.address
        self._title = discovery_info.name or "Terma MOA Blue"
        self.context["title_placeholders"] = {"name": self._title}
        return await self.async_step_bluetooth_confirm()

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        if user_input and (address := user_input.get(CONF_ADDRESS)) in self._choices:
            await self.async_set_unique_id(address, raise_on_progress=False)
            self._abort_if_unique_id_configured()
            self._address = address
            self._title = self._choices[address]
            return await self.async_step_bluetooth_confirm()

        configured = self._async_current_ids()
        self._choices = {}
        remote = False
        for info in bluetooth.async_discovered_service_info(self.hass, connectable=True):
            if info.address in configured or not _matches(info):
                continue
            if _local_device(self.hass, info.address):
                self._choices[info.address] = info.name or "Terma MOA Blue"
            else:
                remote = True
        if not self._choices:
            return self.async_show_form(
                step_id="rescan", data_schema=vol.Schema({}),
                errors={"base": "local_only"} if remote else {},
            )
        labels = {addr: f"{name} ({addr})" for addr, name in self._choices.items()}
        return self.async_show_form(
            step_id="user", data_schema=vol.Schema({vol.Required(CONF_ADDRESS): vol.In(labels)})
        )

    async def async_step_rescan(self, user_input=None) -> FlowResult:
        return await self.async_step_user()

    async def async_step_bluetooth_confirm(self, user_input=None) -> FlowResult:
        if user_input is not None:
            self._abort_if_unique_id_configured()
            self._error = None
            self._task = self.hass.async_create_task(
                self._run_pairing(), eager_start=False
            )
            return await self.async_step_pairing()
        return self.async_show_form(
            step_id="bluetooth_confirm", data_schema=vol.Schema({}),
            description_placeholders={"name": self._title, "address": self._address},
            errors={"base": self._error} if self._error else {},
        )

    async def _run_pairing(self) -> None:
        try:
            device = _local_device(self.hass, self._address)
            if device is None:
                raise PairingError("out_of_range")
            async with asyncio.timeout(105):
                await pair_and_check(device, get_gate(self.hass))
        except PairingError as err:
            self._error = str(err)
        except TimeoutError:
            self._error = "pair_timeout"
        except Exception:
            _LOGGER.exception("Unexpected error setting up Terma")
            self._error = "unknown"

    async def async_step_pairing(self, user_input=None) -> FlowResult:
        assert self._task is not None
        if not self._task.done():
            return self.async_show_progress(
                step_id="pairing", progress_action="pairing", progress_task=self._task
            )
        self._task.result()
        self._task = None
        return self.async_show_progress_done(
            next_step_id="bluetooth_confirm" if self._error else "finish"
        )

    async def async_step_finish(self, user_input=None) -> FlowResult:
        self._abort_if_unique_id_configured()
        return self.async_create_entry(
            title=self._title, data={CONF_ADDRESS: self._address}
        )
