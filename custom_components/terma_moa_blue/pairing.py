"""One application-scoped BlueZ agent for an explicitly selected local heater."""
from __future__ import annotations

import asyncio
from contextlib import suppress
import logging
import re

from bleak.backends.device import BLEDevice
from bleak.exc import BleakError
from dbus_fast import BusType, Message, MessageType
from dbus_fast.aio import MessageBus

from .api import TermaBLEGate, TermaMoaBlueDevice
from .const import DEFAULT_PAIRING_CODE

_AGENT = "/org/homeassistant/terma_moa_blue/agent"
_MANAGER = "org.bluez.AgentManager1"
_DEVICE = "org.bluez.Device1"
_LOGGER = logging.getLogger(__name__)


class PairingError(Exception):
    """The argument is a translated config flow error key."""


def local_path(device: BLEDevice) -> str | None:
    """Only accept the BlueZ object for this exact address, never a proxy."""
    details = device.details
    if not isinstance(details, dict):
        return None
    path = details.get("path")
    suffix = device.address.upper().replace(":", "_")
    if isinstance(path, str) and re.fullmatch(
        r"/org/bluez/hci[0-9]+/dev_" + re.escape(suffix), path
    ):
        return path
    return None


def _agent(owner: str, path: str):
    """Reply only to the current BlueZ daemon and this specific device."""
    def handle(msg: Message) -> Message | None:
        if (msg.message_type != MessageType.METHOD_CALL or msg.path != _AGENT
                or msg.interface != "org.bluez.Agent1"):
            return None
        if msg.sender == owner:
            if msg.member in ("Cancel", "Release") and not msg.body:
                return Message.new_method_return(msg)
            if msg.body == [path]:
                if msg.member == "RequestPasskey":
                    return Message.new_method_return(msg, "u", [int(DEFAULT_PAIRING_CODE)])
                if msg.member == "RequestPinCode":
                    return Message.new_method_return(msg, "s", [DEFAULT_PAIRING_CODE])
        return Message.new_error(msg, "org.bluez.Error.Rejected", "Request not accepted")

    return handle


async def _call(bus, path, interface, member, signature="", body=None, *, timeout=4):
    async with asyncio.timeout(timeout):
        reply = await bus.call(Message(
            destination="org.bluez", path=path, interface=interface,
            member=member, signature=signature, body=body or [],
        ))
    if reply.message_type == MessageType.ERROR:
        name = reply.error_name or ""
        _LOGGER.debug("BlueZ %s failed: %s", member, name)
        if name.endswith((".AccessDenied", ".NotAuthorized", ".ServiceUnknown")):
            raise PairingError("bluez_unavailable")
        if name.endswith((".UnknownObject", ".DoesNotExist")):
            raise PairingError("out_of_range")
        if name.endswith((".InProgress", ".AlreadyConnected")):
            raise PairingError("busy")
        raise PairingError("pair_failed")
    return reply


async def _pairing_state(bus, path):
    """Read both flags from the same local adapter. Trusted is independent."""
    reply = await _call(bus, path, "org.freedesktop.DBus.Properties",
                        "GetAll", "s", [_DEVICE])
    props = reply.body[0]
    if "Paired" not in props:
        raise PairingError("bluez_unavailable")
    # Older BlueZ versions may not expose Bonded.
    bonded = props["Bonded"].value if "Bonded" in props else None
    return reply.sender, props["Paired"].value, bonded


async def _verify_bond(bus, path, owner: str) -> None:
    """Allow a short delay for BlueZ to publish the final pairing state."""
    for delay in (0, 0.25, 0.5, 1):
        if delay:
            await asyncio.sleep(delay)
        sender, paired, bonded = await _pairing_state(bus, path)
        if sender != owner:
            raise PairingError("bluez_unavailable")
        if paired and bonded is not False:
            return
    raise PairingError("bond_not_saved" if paired else "pair_failed")


async def _pair(bus: MessageBus, path: str) -> None:
    """Use the same D-Bus connection for registration and Pair, never default-agent."""
    owner, paired, bonded = await _pairing_state(bus, path)
    if not owner or not owner.startswith(":"):
        raise PairingError("bluez_unavailable")
    if paired:
        if bonded is False:
            await _verify_bond(bus, path, owner)
        return
    handler = _agent(owner, path)
    bus.add_message_handler(handler)
    registered = False
    try:
        await _call(bus, "/org/bluez", _MANAGER, "RegisterAgent",
                    "os", [_AGENT, "KeyboardOnly"])
        registered = True
        try:
            await _call(bus, path, _DEVICE, "Pair", timeout=30)
        except (TimeoutError, asyncio.CancelledError):
            with suppress(Exception):
                await _call(bus, path, _DEVICE, "CancelPairing", timeout=2)
            raise
        await _verify_bond(bus, path, owner)
    finally:
        if registered:
            with suppress(Exception):
                await _call(bus, "/org/bluez", _MANAGER, "UnregisterAgent",
                            "o", [_AGENT], timeout=2)
        bus.remove_message_handler(handler)


async def pair_and_check(device: BLEDevice, gate: TermaBLEGate) -> None:
    """Never write heating settings or remove an existing bond on setup."""
    if not (path := local_path(device)):
        raise PairingError("local_only")
    try:
        async with gate.slot(device.address):
            bus = MessageBus(bus_type=BusType.SYSTEM)
            try:
                async with asyncio.timeout(5):
                    await bus.connect()
                await _pair(bus, path)
            finally:
                bus.disconnect()
    except PairingError:
        raise
    except TimeoutError as err:
        raise PairingError("pair_timeout") from err
    except Exception as err:
        _LOGGER.debug("BlueZ unavailable (%s)", type(err).__name__)
        raise PairingError("bluez_unavailable") from err

    # Pair can leave a connection open. Bleak adopts it and disconnects after
    # verifying the same three characteristics that the real coordinator uses.
    try:
        await TermaMoaBlueDevice(device, gate).update()
    except (BleakError, OSError, EOFError) as err:
        raise PairingError("verify_failed") from err
