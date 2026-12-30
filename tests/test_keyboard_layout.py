import ctypes
import os
import socket
import struct
import tempfile

import pytest

from openloupe import keyboard_layout, keyboard_layout_macos, wayland_keymap
from openloupe.keyboard_layout import keymap_labels, layout_labels
from openloupe.wayland_keymap import KeymapError, compositor_keymap, read_keymap

# Identifiers in the order in which the client creates its objects.
DISPLAY, REGISTRY, SEAT, KEYBOARD = 1, 2, 3, 4

GERMAN_KEYMAP = b"""
xkb_keymap {
  xkb_keycodes "test" {
    minimum = 8; maximum = 255;
    <Y> = 29; <Z> = 52; <A> = 38; <SS> = 20; <UE> = 34; <ACUTE> = 21; <CARET> = 49; <DOT> = 60;
  };
  xkb_types "test" { type "ONE_LEVEL" { modifiers = none; level_name[Level1] = "Any"; }; };
  xkb_compatibility "test" {};
  xkb_symbols "test" {
    key <Y> { [z] };
    key <Z> { [y] };
    key <A> { [a], [Cyrillic_ef] };
    key <SS> { [ssharp] };
    key <UE> { [udiaeresis] };
    key <ACUTE> { [dead_acute] };
    key <CARET> { [dead_circumflex] };
    key <DOT> { [Escape] };
  };
};
"""


def message(sender, opcode, body):
    return struct.pack("=II", sender, (8 + len(body)) << 16 | opcode) + body


def announce(name, interface):
    text = interface.encode() + b"\0"
    padding = b"\0" * (-len(text) % 4)
    return message(REGISTRY, 0, struct.pack("=II", name, len(text)) + text + padding + b"\1\0\0\0")


def capabilities(seat, flags):
    return message(seat, 0, struct.pack("=I", flags))


def keymap_event(size, keymap_format=1):
    return message(KEYBOARD, 0, struct.pack("=II", keymap_format, size))


GREETING = announce(1, "wl_compositor") + announce(7, "wl_seat") + capabilities(SEAT, 3)


@pytest.fixture
def connect():
    """Create a client socket and the compositor's end of the connection."""
    sockets = []

    def create(kind=socket.SOCK_STREAM):
        pair = socket.socketpair(socket.AF_UNIX, kind)
        sockets.extend(pair)
        return pair

    yield create
    for end in sockets:
        end.close()


@pytest.fixture
def keymap_file():
    with tempfile.TemporaryFile() as file:
        file.write(b"keymap\0")
        file.flush()
        yield file


def test_keymap_of_the_first_keyboard_is_requested(connect, keymap_file):
    client, compositor = connect()
    open_fds = len(os.listdir("/dev/fd"))
    compositor.sendall(GREETING)
    socket.send_fds(compositor, [keymap_event(7)], [keymap_file.fileno()])
    assert read_keymap(client, timeout=5) == b"keymap"
    assert len(os.listdir("/dev/fd")) == open_fds
    get_registry = message(DISPLAY, 1, struct.pack("=I", REGISTRY))
    bind = message(
        REGISTRY, 0, struct.pack("=II", 7, 8) + b"wl_seat\0" + struct.pack("=II", 1, SEAT)
    )
    get_keyboard = message(SEAT, 1, struct.pack("=I", KEYBOARD))
    assert compositor.recv(4096) == get_registry + bind + get_keyboard


def test_messages_may_be_split_into_packets(connect, keymap_file):
    # Datagrams keep their boundaries, so that each part is received on its own.
    client, compositor = connect(socket.SOCK_DGRAM)
    for part in (GREETING[:5], GREETING[5:30], GREETING[30:-3], GREETING[-3:]):
        compositor.send(part)
    event = keymap_event(7)
    socket.send_fds(compositor, [event[:3]], [keymap_file.fileno()])
    compositor.send(event[3:])
    assert read_keymap(client, timeout=5) == b"keymap"


def test_seat_without_keyboard_is_skipped(connect, keymap_file):
    client, compositor = connect()
    second_seat = 4
    compositor.sendall(announce(1, "wl_seat") + announce(2, "wl_seat"))
    compositor.sendall(capabilities(SEAT, 1) + capabilities(second_seat, 2))
    event = message(5, 0, struct.pack("=II", 1, 7))
    socket.send_fds(compositor, [event], [keymap_file.fileno()])
    assert read_keymap(client, timeout=5) == b"keymap"


def test_silent_compositor_times_out(connect):
    client, compositor = connect()
    compositor.sendall(GREETING)
    with pytest.raises(KeymapError):
        read_keymap(client, timeout=0.05)


@pytest.mark.parametrize(
    "answer",
    [
        message(DISPLAY, 0, struct.pack("=III", SEAT, 0, 4) + b"bad\0"),
        message(REGISTRY, 0, b"\0"),
        struct.pack("=II", REGISTRY, 0),
        GREETING + keymap_event(7),
    ],
    ids=["protocol error", "truncated arguments", "invalid size", "no file descriptor"],
)
def test_unusable_answers_are_reported(connect, answer):
    client, compositor = connect()
    compositor.sendall(answer)
    with pytest.raises(KeymapError):
        read_keymap(client, timeout=0.5)


@pytest.mark.parametrize("size, keymap_format", [(7, 0), (10_000_000, 1)])
def test_unusable_keymap_is_reported_and_closed(connect, keymap_file, size, keymap_format):
    client, compositor = connect()
    open_fds = len(os.listdir("/dev/fd"))
    compositor.sendall(GREETING)
    socket.send_fds(compositor, [keymap_event(size, keymap_format)], [keymap_file.fileno()])
    with pytest.raises(KeymapError):
        read_keymap(client, timeout=5)
    assert len(os.listdir("/dev/fd")) == open_fds


def test_closed_connection_is_reported(connect):
    client, compositor = connect()
    compositor.close()
    with pytest.raises(KeymapError):
        read_keymap(client, timeout=5)


@pytest.mark.parametrize("absolute", [False, True])
def test_display_is_a_name_or_an_absolute_path(monkeypatch, absolute):
    # Socket paths are limited to about 100 characters, which tmp_path may exceed.
    with tempfile.TemporaryDirectory(dir="/tmp") as directory:
        path = os.path.join(directory, "display")
        monkeypatch.setenv("XDG_RUNTIME_DIR", "/nonexistent" if absolute else directory)
        monkeypatch.setenv("WAYLAND_DISPLAY", path if absolute else "display")
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as server:
            server.bind(path)
            server.listen()
            server.settimeout(1)
            monkeypatch.setattr(wayland_keymap, "TIMEOUT_S", 0.05)
            with pytest.raises(KeymapError):
                compositor_keymap()
            # Nobody answered, but the client did connect to this socket.
            server.accept()[0].close()


@pytest.fixture
def linux(monkeypatch):
    monkeypatch.setattr(keyboard_layout, "_ON_MAC", False)


def test_without_wayland_the_layout_is_unknown(linux):
    assert layout_labels() == {}


def test_without_the_library_the_layout_is_unknown(linux, monkeypatch):
    monkeypatch.setattr(keyboard_layout, "compositor_keymap", lambda: GERMAN_KEYMAP)
    monkeypatch.setattr(keyboard_layout, "_XKB_LIBRARY", "libnotinstalled.so.0")
    assert layout_labels() == {}


@pytest.fixture
def xkb():
    try:
        ctypes.CDLL("libxkbcommon.so.0")
    except OSError:
        pytest.skip("libxkbcommon is not available")


def test_labels_follow_the_first_layout_of_the_keymap(xkb):
    assert keymap_labels(GERMAN_KEYMAP) == {
        "KeyY": "Z",
        "KeyZ": "Y",
        "KeyA": "A",
        "Minus": "ß",
        "BracketLeft": "Ü",
        "Equal": "´",
        "Backquote": "^",
    }


def test_invalid_keymap_leaves_the_layout_unknown(xkb, linux, monkeypatch):
    monkeypatch.setattr(keyboard_layout, "compositor_keymap", lambda: b"xkb_keymap {")
    assert layout_labels() == {}


def test_macos_layout_is_read_from_the_system(monkeypatch):
    monkeypatch.setattr(keyboard_layout, "_ON_MAC", True)
    monkeypatch.setattr(keyboard_layout_macos, "layout_labels", lambda: {"KeyZ": "Y"})
    assert layout_labels() == {"KeyZ": "Y"}


def test_macos_labels_follow_the_text_of_each_virtual_key():
    # What a German layout produces; 0 is the key A and not a missing value.
    texts = {0x06: "y", 0x10: "z", 0x00: "a", 0x1B: "ß", 0x18: "´", 0x0A: "<", 0x31: " "}
    assert keyboard_layout_macos.labels_from(lambda code: texts.get(code, "")) == {
        "KeyZ": "Y",
        "KeyY": "Z",
        "KeyA": "A",
        "Minus": "ß",
        "Equal": "´",
        "IntlBackslash": "<",
    }
