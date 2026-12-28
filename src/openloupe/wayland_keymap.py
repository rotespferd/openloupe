"""Read the keymap that a Wayland compositor sends to every client with a keyboard.

Qt does not expose the active layout. A short second connection receives it even without a
window or focus. The messages are described in
https://wayland.freedesktop.org/docs/html/apa.html
"""

import mmap
import os
import socket
import struct
import time
from collections.abc import Iterator
from pathlib import Path

TIMEOUT_S = 1.0

# Object identifiers; the first one is fixed, further ones are chosen by the client.
_DISPLAY = 1
_REGISTRY = 2
_FIRST_FREE_ID = 3

_DISPLAY_GET_REGISTRY = 1
_REGISTRY_BIND = 0
_SEAT_GET_KEYBOARD = 1

_DISPLAY_ERROR = 0
_REGISTRY_GLOBAL = 0
_SEAT_CAPABILITIES = 0
_KEYBOARD_KEYMAP = 0

_HAS_KEYBOARD = 2
_XKB_V1 = 1
_SEAT_VERSION = 1

_HEADER = struct.Struct("=II")
_MAX_FDS = 16


class KeymapError(Exception):
    """The compositor did not provide a usable keymap."""


def compositor_keymap() -> bytes:
    """Return the active keymap in the XKB text format."""
    display = os.environ.get("WAYLAND_DISPLAY")
    if not display:
        raise KeymapError("Not a Wayland session")
    # An absolute WAYLAND_DISPLAY replaces the runtime directory.
    path = Path(os.environ.get("XDG_RUNTIME_DIR", "/"), display)
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as connection:
            connection.settimeout(TIMEOUT_S)
            connection.connect(str(path))
            return read_keymap(connection, TIMEOUT_S)
    except OSError as error:
        raise KeymapError(str(error)) from error


def read_keymap(connection: socket.socket, timeout: float) -> bytes:
    """Request a keyboard over a fresh connection and return the keymap of the first one."""
    fds: list[int] = []
    try:
        return _request_keymap(connection, time.monotonic() + timeout, fds)
    except (OSError, ValueError, struct.error) as error:
        raise KeymapError(str(error)) from error
    finally:
        for fd in fds:
            os.close(fd)


def _request_keymap(connection: socket.socket, deadline: float, fds: list[int]) -> bytes:
    connection.sendall(_message(_DISPLAY, _DISPLAY_GET_REGISTRY, struct.pack("=I", _REGISTRY)))
    next_id = _FIRST_FREE_ID
    seats: set[int] = set()
    keyboards: set[int] = set()
    for sender, opcode, body in _events(connection, deadline, fds):
        if sender == _DISPLAY and opcode == _DISPLAY_ERROR:
            raise KeymapError("The compositor reported a protocol error")
        if sender == _REGISTRY and opcode == _REGISTRY_GLOBAL:
            name, interface = _parse_global(body)
            if interface == b"wl_seat":
                connection.sendall(_bind_seat(name, next_id))
                seats.add(next_id)
                next_id += 1
        elif sender in seats and opcode == _SEAT_CAPABILITIES:
            # Requesting a keyboard from a seat without one is a protocol error.
            if struct.unpack("=I", body)[0] & _HAS_KEYBOARD:
                connection.sendall(_message(sender, _SEAT_GET_KEYBOARD, struct.pack("=I", next_id)))
                keyboards.add(next_id)
                next_id += 1
        elif sender in keyboards and opcode == _KEYBOARD_KEYMAP:
            keymap_format, size = struct.unpack("=II", body)
            if keymap_format != _XKB_V1 or not fds:
                raise KeymapError("The compositor sent no XKB keymap")
            # File descriptors arrive in the order of their events; this is the first one.
            with mmap.mmap(fds[0], size, mmap.MAP_PRIVATE, mmap.PROT_READ) as keymap:
                return keymap[:].partition(b"\0")[0]
    raise KeymapError("The compositor closed the connection")


def _events(
    connection: socket.socket, deadline: float, fds: list[int]
) -> Iterator[tuple[int, int, bytes]]:
    """Yield sender, opcode, and arguments; packets may split or combine messages."""
    received = b""
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("The compositor did not answer in time")
        connection.settimeout(remaining)
        data, new_fds, _, _ = socket.recv_fds(connection, 4096, _MAX_FDS)
        fds.extend(new_fds)
        if not data:
            return
        received += data
        while len(received) >= _HEADER.size:
            sender, size_and_opcode = _HEADER.unpack_from(received)
            size = size_and_opcode >> 16
            if size < _HEADER.size:
                raise KeymapError("The compositor sent an invalid message")
            if len(received) < size:
                break
            yield sender, size_and_opcode & 0xFFFF, received[_HEADER.size : size]
            received = received[size:]


def _message(target: int, opcode: int, body: bytes) -> bytes:
    return _HEADER.pack(target, (_HEADER.size + len(body)) << 16 | opcode) + body


def _bind_seat(name: int, new_id: int) -> bytes:
    interface = b"wl_seat\0"
    body = struct.pack("=II", name, len(interface)) + interface
    return _message(_REGISTRY, _REGISTRY_BIND, body + struct.pack("=II", _SEAT_VERSION, new_id))


def _parse_global(body: bytes) -> tuple[int, bytes]:
    name, length = struct.unpack_from("=II", body)
    return name, body[8 : 8 + length].rstrip(b"\0")
