"""Live S serial transport, based on the MIT foxxyz/loupedeck protocol reference.

Only USB serial transport is supported. Input events are deliberately ignored.
No reset, actions, haptics, LED changes or firmware writes are sent.
"""

import struct
import threading
import time

import serial
from serial.tools import list_ports

from .config import normalize_color

VENDOR_ID = 0x2EC2
PRODUCT_ID = 0x0006
DISPLAY = b"\x00M"
HANDSHAKE = (
    b"GET /index.html\nHTTP/1.1\nConnection: Upgrade\n"
    b"Upgrade: websocket\nSec-WebSocket-Key: 123abc\n\n"
)


class DeviceError(OSError):
    pass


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

    def connect(self) -> None:
        try:
            self.port = serial.Serial(
                self.path, baudrate=256000, timeout=0.1, write_timeout=1, exclusive=True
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
            while (reply := self._next_message()) is not None:
                # Ignore touch/knob events, heartbeat packets and stale replies.
                if len(reply) >= 3 and reply[1:3] == bytes((command, self.transaction)):
                    return reply[3:]
            self.buffer.extend(self.port.read(self.port.in_waiting or 1))
        raise DeviceError(f"Keine Bestätigung vom Gerät (Befehl 0x{command:02X}).")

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
