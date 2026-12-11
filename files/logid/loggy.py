#!/usr/bin/env python3

import asyncio
import subprocess
import time
from pathlib import Path

from dbus_fast import BusType, Message, MessageType
from dbus_fast.aio import MessageBus
from systemd import journal


MOUSE_NAME = "MX Master 3S"
LOGI_MAC_FILE = Path("/usr/local/bin/logi_mouse_mac")


def run_cmd(cmd: list[str], check: bool = False) -> str:
    result = subprocess.run(
        cmd,
        text=True,
        capture_output=True,
        check=check,
    )
    return result.stdout.strip()


def find_device_mac(name: str, mac_file: Path) -> str | None:
    """Find the first matching Bluetooth device, save its MAC, and return it."""
    try:
        devices = run_cmd(["bluetoothctl", "devices"], check=True)
    except (OSError, subprocess.CalledProcessError) as e:
        print(f"Could not list Bluetooth devices: {e}")
        return None

    for line in devices.splitlines():
        parts = line.split(maxsplit=2)
        if len(parts) < 3 or name.casefold() not in parts[2].casefold():
            continue

        mac = parts[1].upper().replace(":", "_")
        try:
            mac_file.parent.mkdir(parents=True, exist_ok=True)
            mac_file.write_text(mac)
        except OSError as e:
            print(f"Could not save device MAC to {mac_file}: {e}")
            return None

        print(f"Found {parts[2]} ({mac}); MAC saved to {mac_file}")
        return mac

    print(f"No device matching '{name}' found.")
    return None


def logid_failed() -> bool:
    reader = journal.Reader()
    try:
        reader.add_match(_SYSTEMD_UNIT="logid.service")
        reader.seek_tail()

        for _ in range(2):
            entry = reader.get_previous()
            if entry is None:
                break

            message = entry.get("MESSAGE", "")
            if "[WARN] Failed to add device" in message:
                print(f"Warning detected in logs: {message}")
                return True

        return False
    finally:
        reader.close()


def restart_logid() -> None:
    def restart_service() -> None:
        run_cmd(["systemctl", "stop", "logid.service"], check=True)
        time.sleep(1)
        run_cmd(["systemctl", "start", "logid.service"], check=True)

    restart_service()
    time.sleep(6)

    if logid_failed():
        print("Warning in logs; retrying restart.")
        restart_service()
    else:
        print("No warnings detected in logs after restart.")


class RestartController:
    """Run at most one blocking logid restart at a time."""

    def __init__(self) -> None:
        self._busy = False

    async def restart(self) -> None:
        if self._busy:
            print("Restart already in progress; ignoring duplicate trigger.")
            return

        self._busy = True
        try:
            await asyncio.to_thread(restart_logid)
        except (OSError, subprocess.CalledProcessError) as e:
            print(f"Could not restart logid.service: {e}")
        finally:
            self._busy = False

    def trigger(self) -> None:
        if self._busy:
            print("Restart already in progress; ignoring duplicate signal.")
            return

        # Set busy synchronously, before scheduling, so a burst of signals
        # cannot queue multiple restart tasks.
        self._busy = True
        asyncio.create_task(self._restart_after_trigger())

    async def _restart_after_trigger(self) -> None:
        try:
            await asyncio.to_thread(restart_logid)
        except (OSError, subprocess.CalledProcessError) as e:
            print(f"Could not restart logid.service: {e}")
        finally:
            self._busy = False


def make_signal_handler(device_path: str, restarts: RestartController):
    def handle_signal(msg: Message) -> None:
        if msg.path != device_path:
            return
        if msg.member != "PropertiesChanged" or len(msg.body) < 2:
            return
        if msg.body[0] != "org.bluez.Device1":
            return

        changed = msg.body[1]
        if "ServicesResolved" not in changed:
            return

        value = changed["ServicesResolved"]
        if hasattr(value, "value"):
            value = value.value

        if value is True:
            print("ServicesResolved = True; triggering logid restart.")
            restarts.trigger()

    return handle_signal


async def add_match(bus: MessageBus, rule: str) -> None:
    reply = await bus.call(
        Message(
            destination="org.freedesktop.DBus",
            path="/org/freedesktop/DBus",
            interface="org.freedesktop.DBus",
            member="AddMatch",
            signature="s",
            body=[rule],
        )
    )
    if reply.message_type == MessageType.ERROR:
        raise RuntimeError(
            f"Could not add D-Bus match: {reply.error_name}: {reply.body}"
        )


async def get_device_property(
    bus: MessageBus,
    prop: str,
    device_path: str,
) -> bool:
    reply = await bus.call(
        Message(
            destination="org.bluez",
            path=device_path,
            interface="org.freedesktop.DBus.Properties",
            member="Get",
            signature="ss",
            body=["org.bluez.Device1", prop],
        )
    )

    if reply.message_type == MessageType.ERROR:
        raise RuntimeError(
            f"BlueZ error reading {prop}: {reply.error_name}: {reply.body}"
        )

    if not reply.body:
        raise RuntimeError(f"BlueZ returned no value for {prop}")

    value = reply.body[0]
    value = value.value if hasattr(value, "value") else value

    if not isinstance(value, bool):
        raise TypeError(f"Expected boolean for {prop}, got {value!r}")

    return value


async def main(logi_mac_file: Path = LOGI_MAC_FILE) -> None:
    if not logi_mac_file.is_file():
        find_device_mac(MOUSE_NAME, logi_mac_file)

    if not logi_mac_file.is_file():
        return

    mac = logi_mac_file.read_text().strip()
    device_path = f"/org/bluez/hci0/dev_{mac}"
    restarts = RestartController()

    bus = await MessageBus(bus_type=BusType.SYSTEM).connect()
    try:
        bus.add_message_handler(make_signal_handler(device_path, restarts))
        await add_match(
            bus,
            "type='signal',interface='org.freedesktop.DBus.Properties', member='PropertiesChanged',arg0='org.bluez.Device1'",
        )
        # Subscribe first, then read state, to reduce the chance of missing
        # a connection-state change between the check and the subscription.
        try:
            connected = await get_device_property(bus, "Connected", device_path)
            resolved = await get_device_property(bus, "ServicesResolved", device_path)
        except (RuntimeError, TypeError, IndexError) as e:
            print(f"Could not read initial device state: {e}")
        else:
            if connected and resolved:
                print("Mouse already fully connected on startup.")
                await restarts.restart()

        print(f"Monitoring {device_path} for ServicesResolved...")
        await asyncio.Future()
    finally:
        bus.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
