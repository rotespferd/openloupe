import struct
from types import SimpleNamespace

import pytest

from openloupe import protocol


def test_discovery_only_selects_live_s(monkeypatch):
    ports = [
        SimpleNamespace(device="/dev/other", vid=0x2EC2, pid=4),
        SimpleNamespace(device="/dev/live-s", vid=0x2EC2, pid=6),
        SimpleNamespace(device="/dev/unrelated", vid=0x1234, pid=6),
    ]
    monkeypatch.setattr(protocol.list_ports, "comports", lambda: ports)
    assert protocol.discover() == ["/dev/live-s"]


def test_geometry_and_rgb565_colors():
    assert protocol.key_rectangle(0) == (15, 0, 90, 90)
    assert protocol.key_rectangle(4) == (375, 0, 90, 90)
    assert protocol.key_rectangle(5) == (15, 90, 90, 90)
    assert protocol.key_rectangle(14) == (375, 180, 90, 90)
    with pytest.raises(ValueError):
        protocol.key_rectangle(15)
    assert protocol.rgb565("#FF0000") == b"\x00\xf8"
    assert protocol.rgb565("#00FF00") == b"\xe0\x07"
    assert protocol.rgb565("#0000FF") == b"\x1f\x00"
    assert protocol.rgb565("#FFFFFF") == b"\xff\xff"


def patterned_tile(index):
    tile = bytearray(protocol.rgb565(f"#{index * 0x111111:06X}") * 8100)
    for (x, y), color in zip(
        [(0, 0), (89, 0), (0, 89), (89, 89)],
        ["#FF0000", "#00FF00", "#0000FF", "#FFFF00"],
        strict=True,
    ):
        start = (y * 90 + x) * 2
        tile[start : start + 2] = protocol.rgb565(color)
    return bytes(tile)


def test_full_frame_maps_each_key_and_blacks_margins():
    tiles = tuple(patterned_tile(index) for index in range(15))
    pixels = protocol.screen_buffer(tiles)
    assert len(pixels) == 480 * 270 * 2
    for index, tile in enumerate(tiles):
        x, y, _, _ = protocol.key_rectangle(index)
        for dy in range(90):
            start = ((y + dy) * 480 + x) * 2
            assert pixels[start : start + 180] == tile[dy * 180 : (dy + 1) * 180]
    for y in range(270):
        assert pixels[y * 960 : y * 960 + 30] == bytes(30)
        assert pixels[y * 960 + 930 : (y + 1) * 960] == bytes(30)


@pytest.mark.parametrize(
    "tiles",
    [
        (),
        (bytes(16200),) * 14,
        (bytes(16200),) * 16,
        (bytes(16199),) * 15,
        (bytes(16201),) * 15,
        (bytearray(16200),) * 15,
        ("#FF0000",) * 15,
        [bytes(16200)] * 15,
    ],
)
def test_invalid_tiles_are_rejected_before_io(tiles):
    with pytest.raises(ValueError):
        protocol.screen_buffer(tiles)
    with pytest.raises(ValueError):
        protocol.LiveS("/dev/test").draw(tiles)


class SerialSimulator:
    """Firmware-shaped replies, deliberately split across serial reads."""

    def __init__(self, *args, **kwargs):
        self.pending = bytearray()
        self.is_open = True
        self.packets = []

    @property
    def in_waiting(self):
        return min(len(self.pending), 5)

    def write(self, data):
        if data == protocol.HANDSHAKE:
            self.pending.extend(b"HTTP/1.1 101 Switching Protocols\r\n\r\n")
        elif data.startswith(b"\x82"):
            offset = 14 if data[1] == 255 else 6
            payload = data[offset:]
            self.packets.append(payload)
            command, transaction = payload[1:3]
            # A user event must never be mistaken for an acknowledgement.
            self.pending.extend(b"\x82\x05\x05\x00\x00\x01\x00")
            response_data = b"\x00\x02\x17" if command == 7 else b""
            reply = bytes((3 + len(response_data), command, transaction)) + response_data
            self.pending.extend(b"\x82" + bytes((len(reply),)) + reply)
        return len(data)

    def read(self, size):
        count = min(size, len(self.pending))
        result = bytes(self.pending[:count])
        del self.pending[:count]
        return result

    def close(self):
        self.is_open = False


def test_handshake_acks_input_ignored_and_partial_update(monkeypatch):
    monkeypatch.setattr(protocol.serial, "Serial", SerialSimulator)
    device = protocol.LiveS("/dev/test")
    device.connect()
    port = device.port
    assert device.version() == "0.2.23"
    tiles = tuple(patterned_tile(index) for index in range(15))
    device.draw(tiles)
    assert [packet[1] for packet in port.packets] == [7, 0x10, 0x0F]
    assert port.packets[1][3:13] == b"\x00M" + struct.pack(">4H", 0, 0, 480, 270)
    changed = tiles[:7] + (tiles[7][:200] + b"\x34\x12" + tiles[7][202:],) + tiles[8:]
    device.draw(changed, tiles)
    assert port.packets[-2][3:13] == b"\x00M" + struct.pack(">4H", 195, 90, 90, 90)
    assert len(port.packets[-2]) == 13 + 90 * 90 * 2
    assert port.packets[-2][13:] == changed[7]
    device.draw(changed, changed)
    assert port.packets[-1][1] == 0x0F
    assert port.packets[-2][1] == 0x0F
    device.close()
    assert not port.is_open


@pytest.mark.parametrize("size", [3, 125, 126, 255, 256, 259213])
def test_outgoing_framing_has_correct_lengths_and_zero_mask(size):
    payload = bytes(size)
    frame = protocol.encode_frame(payload)
    if size < 126:
        assert frame[:2] == bytes((0x82, 0x80 + size))
        assert frame[2:6] == bytes(4)
        assert frame[6:] == payload
    else:
        assert frame[:2] == b"\x82\xff"
        assert struct.unpack(">Q", frame[2:10])[0] == size
        assert frame[10:14] == bytes(4)
        assert frame[14:] == payload


def test_no_ack_times_out(monkeypatch):
    device = protocol.LiveS("/dev/test")
    device.port = SerialSimulator()
    device.port.write = lambda data: len(data)
    ticks = iter([0.0, 0.1, 3.0])
    monkeypatch.setattr(protocol.time, "monotonic", lambda: next(ticks))
    with pytest.raises(protocol.DeviceError, match="Bestätigung"):
        device.version()


def test_bad_handshake_closes_port(monkeypatch):
    port = SerialSimulator()
    port.write = lambda data: port.pending.extend(b"invalid\n\n")
    monkeypatch.setattr(protocol.serial, "Serial", lambda *a, **k: port)
    device = protocol.LiveS("/dev/test")
    with pytest.raises(protocol.DeviceError, match="Handshake"):
        device.connect()
    assert not port.is_open
