"""Short, paced BLE sessions for already paired Terma MOA Blue devices."""
from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
import logging
import struct
from time import monotonic

from bleak import BleakClient
from bleak.backends.device import BLEDevice
from bleak.exc import BleakError
from bleak_retry_connector import establish_connection

from .const import (
    CHAR_ELEMENT_TEMP,
    CHAR_MODE,
    CHAR_ROOM_TEMP,
    MAX_ELEMENT_TEMP,
    MAX_ROOM_TEMP,
    MIN_ELEMENT_TEMP,
    MIN_ROOM_TEMP,
    OperatingMode,
)

_LOGGER = logging.getLogger(__name__)

SESSION_GAP = 5.0
SESSION_TIMEOUT = 25.0  # time in the slot, not time spent waiting for it
DISCONNECT_TIMEOUT = 5.0
SETTLE_TIME = 0.2


class TermaBLEGate:
    """One Terma session per HA instance, including polls and reconnects."""

    def __init__(self) -> None:
        self._lock = asyncio.Lock()
        self._ready_at = 0.0

    @asynccontextmanager
    async def slot(self, address: str) -> AsyncIterator[None]:
        queued = monotonic()
        async with self._lock:
            if (delay := self._ready_at - monotonic()) > 0:
                await asyncio.sleep(delay)
            start = monotonic()
            _LOGGER.debug("%s: BLE slot after %.2f s", address, start - queued)
            try:
                yield
            finally:
                self._ready_at = monotonic() + SESSION_GAP
                _LOGGER.debug("%s: BLE session ended after %.2f s", address, monotonic() - start)


class TermaMoaBlueDevice:
    """Serialize a heater's operations even while another heater gets a retry slot."""

    def __init__(self, ble_device: BLEDevice, gate: TermaBLEGate) -> None:
        self._ble_device = ble_device
        self.address = ble_device.address
        self._gate = gate
        self._lock = asyncio.Lock()
        self.current_room_temp: float | None = None
        self.target_room_temp: float | None = None
        self.current_element_temp: float | None = None
        self.target_element_temp: float | None = None
        self.mode: OperatingMode | None = None

    @property
    def name(self) -> str:
        return self._ble_device.name or f"Terma ({self.address})"

    async def _execute_with_connection(
        self, operation: Callable[[BleakClient], Awaitable[None]], *, write: bool = False
    ) -> None:
        """Retry setup/reads once, but never replay a possibly applied write."""
        async with self._lock:
            for attempt in (1, 2):
                if attempt > 1:
                    # Even an immediate connection failure must yield to other heaters.
                    await asyncio.sleep(0)
                started_write = False
                async with self._gate.slot(self.address):
                    client = None
                    try:
                        async with asyncio.timeout(SESSION_TIMEOUT):
                            client = await establish_connection(
                                BleakClient, self._ble_device, self.address,
                                max_attempts=1,
                            )
                            if not client.is_connected:
                                raise BleakError("Connection lost before operation")
                            started_write = write
                            await operation(client)
                            return
                    except (BleakError, OSError, EOFError) as err:
                        if started_write or attempt == 2:
                            raise
                        _LOGGER.debug("%s: retrying after %r", self.address, err)
                    finally:
                        if client is not None:
                            try:
                                async with asyncio.timeout(DISCONNECT_TIMEOUT):
                                    await client.disconnect()
                            except (BleakError, OSError, EOFError) as err:
                                _LOGGER.warning("%s: disconnect failed: %r", self.address, err)

    @staticmethod
    async def _temperatures(client: BleakClient, char: str) -> tuple[float, float]:
        data = await client.read_gatt_char(char)
        if len(data) < 4:
            raise BleakError("Incomplete temperature response")
        current, target = struct.unpack_from("<HH", data)
        return current / 10, target / 10

    @staticmethod
    async def _mode(client: BleakClient) -> OperatingMode:
        data = await client.read_gatt_char(CHAR_MODE)
        if not data:
            raise BleakError("Empty mode response")
        try:
            return OperatingMode(data[0])
        except ValueError as err:
            raise BleakError(f"Unknown operating mode: {data[0]}") from err

    async def update(self) -> None:
        """Publish a complete snapshot only after all three reads succeed."""
        async def read(client: BleakClient) -> None:
            room = await self._temperatures(client, CHAR_ROOM_TEMP)
            element = await self._temperatures(client, CHAR_ELEMENT_TEMP)
            mode = await self._mode(client)
            self.current_room_temp, self.target_room_temp = room
            self.current_element_temp, self.target_element_temp = element
            self.mode = mode

        await self._execute_with_connection(read)

    async def apply(
        self,
        *,
        room: bool,
        temperature: float | None = None,
        mode: OperatingMode | None = None,
        still_wanted: Callable[[], bool] | None = None,
    ) -> None:
        """Apply and verify the requested fields without reconnecting."""
        char = CHAR_ROOM_TEMP if room else CHAR_ELEMENT_TEMP
        low, high = (
            (MIN_ROOM_TEMP, MAX_ROOM_TEMP)
            if room else (MIN_ELEMENT_TEMP, MAX_ELEMENT_TEMP)
        )
        if temperature is not None and not low <= temperature <= high:
            raise ValueError(f"Temperature outside {low}–{high} °C")
        if mode not in (None, OperatingMode.ON, OperatingMode.OFF):
            raise ValueError("Unsupported operating mode")

        async def set_mode(client: BleakClient, wanted: OperatingMode) -> None:
            await client.write_gatt_char(CHAR_MODE, bytes([wanted.value, 0, 0, 0]))
            for _ in range(3):
                await asyncio.sleep(SETTLE_TIME)
                self.mode = await self._mode(client)
                if self.mode == wanted or (
                    wanted == OperatingMode.OFF and self.mode == OperatingMode.OFF_MANUAL
                ):
                    return
            raise BleakError(f"Requested mode {wanted.name}, read {self.mode}")

        async def write(client: BleakClient) -> None:
            if still_wanted and not still_wanted():
                return
            # Stop first. When starting, confirm the new set point before enabling heat.
            if mode == OperatingMode.OFF:
                await set_mode(client, mode)
            if temperature is not None:
                target = round(temperature * 10)
                await client.write_gatt_char(char, struct.pack("<HH", 0, target))
                for _ in range(3):
                    await asyncio.sleep(SETTLE_TIME)
                    pair = await self._temperatures(client, char)
                    if room:
                        self.current_room_temp, self.target_room_temp = pair
                    else:
                        self.current_element_temp, self.target_element_temp = pair
                    if pair[1] == target / 10:
                        break
                else:
                    raise BleakError(f"Requested {target / 10} °C, read {pair[1]} °C")
            if mode == OperatingMode.ON and (still_wanted is None or still_wanted()):
                await set_mode(client, mode)

        await self._execute_with_connection(write, write=True)
