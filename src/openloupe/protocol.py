"""Live S serial transport, based on the MIT foxxyz/loupedeck protocol reference.

Only USB serial transport is supported. Touches are the only input that is evaluated;
dials and round buttons are ignored. No reset, LED changes or firmware writes are sent.
"""

import struct
import threading
import time
from typing import NamedTuple

import serial
from serial.tools import list_ports

from .config import normalize_color

VENDOR_ID = 0x2EC2
PRODUCT_ID = 0x0006
DISPLAY = b"\x00M"
TOUCH_MOVE = 0x4D
TOUCH_END = 0x6D
VIBRATE = 0x1B
SHORT_VIBRATION = b"\x01"
HANDSHAKE = (
    b"GET /index.html\nHTTP/1.1\nConnection: Upgrade\n"
    b"Upgrade: websocket\nSec-WebSocket-Key: 123abc\n\n"
)


class DeviceError(OSError):
    pass


class TouchEvent(NamedTuple):
    """The begin or end of touching a key, always the one where the finger was put down."""

    key: int
    pressed: bool


def discover() -> list[str]:
    """Only open actual Live S devices, never an unrelated serial port."""
    return sorted(
        port.device
        for port in list_ports.comports()
        if port.vid == VENDOR_ID and port.pid == PRODUCT_ID
    )


def encode_frame(payload: bytes) -> bytes:
    # Firmware uses the 64-bit length form for framebuffer writes. Use the same
    # form for every payload that does not fit the WebSocket short-length field.
    if len(payload) >= 126:
        header = b"\x82\xff" + struct.pack(">Q", len(payload)) + bytes(4)
    else:
        header = bytes((0x82, 0x80 + len(payload)))
        header += bytes(4)
    return header + payload


def rgb565(color: str) -> bytes:
    value = int(normalize_color(color)[1:], 16)
    r, g, b = value >> 16, (value >> 8) & 255, value & 255
    return struct.pack("<H", ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3))


def key_rectangle(index: int) -> tuple[int, int, int, int]:
    if not 0 <= index < 15:
        raise ValueError("Touchfläche außerhalb des Bereichs 0–14.")
    return 15 + (index % 5) * 90, (index // 5) * 90, 90, 90


def key_at(x: int, y: int) -> int | None:
    """Return the touch key at a display position, or None in the hidden margins."""
    column, row = (x - 15) // 90, y // 90
    return row * 5 + column if 0 <= column < 5 and 0 <= row < 3 else None


def validate_tiles(tiles: tuple[bytes, ...]) -> tuple[bytes, ...]:
    if not isinstance(tiles, tuple) or len(tiles) != 15:
        raise ValueError("Genau 15 unveränderliche Pixelkacheln erforderlich.")
    if any(not isinstance(tile, bytes) or len(tile) != 90 * 90 * 2 for tile in tiles):
        raise ValueError("Jede Pixelkachel muss 16.200 Bytes enthalten.")
    return tiles


def screen_buffer(tiles: tuple[bytes, ...]) -> bytes:
    tiles = validate_tiles(tiles)
    rows = []
    for row in range(3):
        for y in range(90):
            line = bytes(30)  # 15 hidden pixels at either side of the display.
            line += b"".join(tiles[row * 5 + col][y * 180 : (y + 1) * 180] for col in range(5))
            rows.append(line + bytes(30))
    return b"".join(rows)


class LiveS:
    def __init__(self, path: str, stop: threading.Event | None = None):
        self.path = path
        self.stop = stop or threading.Event()
        self.port = None
        self.transaction = 0
        self.buffer = bytearray()
        # The key where each finger was put down, None in the hidden margins.
        self._active_touches: dict[int, int | None] = {}
        self._touch_events: list[TouchEvent] = []

    def connect(self) -> None:
        try:
            self.port = serial.Serial(
                self.path, baudrate=256000, timeout=0.05, write_timeout=1, exclusive=True
            )
            self.port.write(HANDSHAKE)
            response = bytearray()
            deadline = time.monotonic() + 2
            while time.monotonic() < deadline and not self.stop.is_set():
                response.extend(self.port.read(self.port.in_waiting or 1))
                if b"\r\n\r\n" in response or b"\n\n" in response:
                    break
            if not response.startswith(b"HTTP/1.1 101"):
                raise DeviceError("Kein gültiger Geräte-Handshake. Offizielle Software beenden.")
            # Preserve any binary frames received alongside the HTTP response.
            delimiter = b"\r\n\r\n" if b"\r\n\r\n" in response else b"\n\n"
            if delimiter not in response:
                raise DeviceError("Unvollständiger Geräte-Handshake.")
            self.buffer.extend(response.split(delimiter, 1)[1])
        except Exception:
            self.close()
            raise

    def close(self) -> None:
        if self.port is not None:
            try:
                if self.port.is_open:
                    self.port.write(b"\x88\x80\x00\x00\x00\x00")
            except (OSError, serial.SerialException):
                pass
            finally:
                self.port.close()
                self.port = None

    def _next_message(self) -> bytes | None:
        # Firmware replies use a magic byte + a one-byte payload length.
        while self.buffer:
            if self.buffer[0] != 0x82:
                del self.buffer[0]
                continue
            if len(self.buffer) < 2:
                return None
            length = self.buffer[1]
            if len(self.buffer) < length + 2:
                return None
            payload = bytes(self.buffer[2 : length + 2])
            del self.buffer[: length + 2]
            return payload
        return None

    def _receive(self) -> None:
        """Wait at most the serial timeout for new data."""
        self.buffer.extend(self.port.read(self.port.in_waiting or 1))

    def _process_messages(self, awaited: bytes | None = None) -> bytes | None:
        """Handle all buffered messages; return the data of the awaited reply, if any."""
        reply = None
        while (message := self._next_message()) is not None:
            if len(message) < 3:
                continue
            if message[1:3] == awaited:
                reply = message[3:]
            elif message[1] in (TOUCH_MOVE, TOUCH_END):
                self._track_touch(message[1], message[3:])
            # Dial and button events, heartbeats and stale replies are irrelevant.
        return reply

    def _track_touch(self, event: int, data: bytes) -> None:
        if len(data) < 5:
            return
        # The reference reads the ID from byte 5, but on a real Live S that value changes
        # while a finger rests on the display. Simultaneous fingers differ in byte 0.
        touch, x, y = struct.unpack(">BHH", data[:5])
        if event == TOUCH_END:
            key = self._active_touches.pop(touch, None)
            # Another finger may still rest on the same key.
            if key is not None and key not in self._active_touches.values():
                self._touch_events.append(TouchEvent(key, False))
        elif touch not in self._active_touches:
            # The device repeats this event while the finger moves, also onto other keys.
            key = self._active_touches[touch] = key_at(x, y)
            if key is not None:
                self._touch_events.append(TouchEvent(key, True))

    def poll(self) -> None:
        """Read input once, waiting at most the serial timeout."""
        if self.port is None:
            raise DeviceError("Gerät ist nicht verbunden.")
        self._receive()
        self._process_messages()

    def take_touches(self) -> list[TouchEvent]:
        """Return what happened since the last call, in order.

        Every finger reports its begin; the end is reported once the last one leaves the key.
        """
        events, self._touch_events = self._touch_events, []
        return events

    def command(self, command: int, data: bytes = b"") -> bytes:
        if self.port is None:
            raise DeviceError("Gerät ist nicht verbunden.")
        if self.stop.is_set():
            raise DeviceError("Verbindung wird beendet.")
        self.transaction = self.transaction % 255 + 1
        packet = bytes((min(3 + len(data), 255), command, self.transaction)) + data
        self.port.write(encode_frame(packet))
        deadline = time.monotonic() + 2
        while time.monotonic() < deadline and not self.stop.is_set():
            reply = self._process_messages(awaited=packet[1:3])
            if reply is not None:
                return reply
            self._receive()
        raise DeviceError(f"Keine Bestätigung vom Gerät (Befehl 0x{command:02X}).")

    def vibrate(self) -> None:
        self.command(VIBRATE, SHORT_VIBRATION)

    def version(self) -> str:
        data = self.command(0x07)
        if len(data) < 3:
            raise DeviceError("Ungültige Firmware-Antwort.")
        return ".".join(str(byte) for byte in data[:3])

    def draw(self, tiles: tuple[bytes, ...], previous: tuple[bytes, ...] | None = None) -> None:
        tiles = validate_tiles(tiles)
        if previous is None:
            self.command(0x10, DISPLAY + struct.pack(">4H", 0, 0, 480, 270) + screen_buffer(tiles))
        else:
            previous = validate_tiles(previous)
            for index, tile in enumerate(tiles):
                if tile != previous[index]:
                    rectangle = struct.pack(">4H", *key_rectangle(index))
                    self.command(0x10, DISPLAY + rectangle + tile)
        self.command(0x0F, DISPLAY)
