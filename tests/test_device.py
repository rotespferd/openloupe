import pytest
from fake_device import FakeDevice

from openloupe import protocol
from openloupe.config import ButtonAppearance
from openloupe.device import DeviceWorker
from openloupe.icons import IconCatalog
from openloupe.protocol import TouchEvent
from openloupe.rendering import render_button


@pytest.mark.parametrize("with_icon", [False, True])
def test_changes_during_upload_coalesce_to_latest_revision(connect_to, app, with_icon):
    initial = (render_button(ButtonAppearance(text="Alt")).rgb565,) * 15
    worker = DeviceWorker(initial)
    latest = (
        render_button(
            ButtonAppearance(
                text="Alt" if with_icon else "Neu", icon="phosphor:house" if with_icon else None
            ),
            IconCatalog().svg("phosphor:house"),
        ).rgb565,
    ) * 15
    drawn = []
    closed = []
    acknowledgements = []
    worker.synchronized.connect(acknowledgements.append)

    class Device(FakeDevice):
        def draw(self, tiles, previous):
            drawn.append((tiles, previous))
            if len(drawn) == 1:
                worker.set_tiles(
                    (render_button(ButtonAppearance(text="Zwischenstand")).rgb565,) * 15, 1
                )
                worker.set_tiles(latest, 2)
            else:
                worker.stop()

        def close(self):
            closed.append(True)

    connect_to(Device)
    worker.run()
    assert drawn == [(initial, None), (latest, initial)]
    assert acknowledgements == [0, 2]
    assert closed == [True]


@pytest.mark.parametrize("with_icon", [False, True])
def test_reconnect_resends_full_latest_configuration(monkeypatch, connect_to, app, with_icon):
    initial = (render_button(ButtonAppearance(text="Alt")).rgb565,) * 15
    worker = DeviceWorker(initial)
    latest = (
        render_button(
            ButtonAppearance(
                text="Alt" if with_icon else "Neu", icon="phosphor:house" if with_icon else None
            ),
            IconCatalog().svg("phosphor:house"),
        ).rgb565,
    ) * 15
    attempts, closed, drawn = [], [], []

    class Device(FakeDevice):
        def __init__(self, path, stop):
            super().__init__(path, stop)
            attempts.append(True)

        def connect(self):
            if len(attempts) == 1:
                raise protocol.DeviceError("disconnected")

        def draw(self, tiles, previous):
            drawn.append((tiles, previous))
            worker.stop()

        def close(self):
            closed.append(True)

    connect_to(Device)
    monkeypatch.setattr(worker, "_pause", lambda seconds: worker.set_tiles(latest, 1))
    worker.run()
    assert len(attempts) == 2
    assert len(closed) == 2
    assert drawn == [(latest, None)]


@pytest.mark.parametrize("with_icon", [False, True])
def test_disconnect_during_update_reconnects_with_full_latest_tiles(
    monkeypatch, connect_to, app, with_icon
):
    initial = (render_button(ButtonAppearance(text="Alt")).rgb565,) * 15
    intermediate = (render_button(ButtonAppearance(text="Zwischenstand")).rgb565,) * 15
    latest = (
        render_button(
            ButtonAppearance(
                text="Alt" if with_icon else "Neu", icon="phosphor:house" if with_icon else None
            ),
            IconCatalog().svg("phosphor:house"),
        ).rgb565,
    ) * 15
    worker = DeviceWorker(initial)
    drawn, acknowledgements, closed = [], [], []
    worker.synchronized.connect(acknowledgements.append)

    class Device(FakeDevice):
        def draw(self, tiles, previous):
            drawn.append((tiles, previous))
            if len(drawn) == 1:
                worker.set_tiles(intermediate, 1)
            elif len(drawn) == 2:
                raise protocol.DeviceError("disconnected during upload")
            else:
                worker.stop()

        def close(self):
            closed.append(True)

    connect_to(Device)
    monkeypatch.setattr(worker, "_pause", lambda seconds: worker.set_tiles(latest, 2))
    worker.run()
    assert drawn == [(initial, None), (intermediate, initial), (latest, None)]
    assert acknowledgements == [0, 2]
    assert len(closed) == 2


def test_worker_rejects_mutable_tiles_without_changing_revision(app):
    import pytest

    initial = (bytes(16200),) * 15
    worker = DeviceWorker(initial)
    with pytest.raises(ValueError):
        worker.set_tiles((bytearray(16200),) * 15, 1)
    assert worker._tiles == initial
    assert worker._revision == 0


TILES = (bytes(16200),) * 15


def record_touches(worker):
    events = []
    worker.touched.connect(lambda key: events.append(TouchEvent(key, True)))
    worker.released.connect(lambda key: events.append(TouchEvent(key, False)))
    return events


def test_quick_touches_are_reported_individually_while_idle_and_during_upload(connect_to, app):
    worker = DeviceWorker(TILES)
    touches = record_touches(worker)
    tap_3 = [TouchEvent(3, True), TouchEvent(3, False)]
    tap_7 = [TouchEvent(7, True), TouchEvent(7, False)]

    class Device(FakeDevice):
        def draw(self, tiles, previous):
            self.touches += tap_3 * 2

        def poll(self):
            self.touches += tap_7 * 2
            worker.stop()

    connect_to(Device)
    worker.run()
    assert touches == tap_3 * 2 + tap_7 * 2


@pytest.mark.parametrize("interruption", ["read error", "write error", "stop"])
def test_end_of_the_connection_releases_each_touched_key_once(
    connect_to, app, monkeypatch, interruption
):
    worker = DeviceWorker(TILES)
    touches = record_touches(worker)
    connections = []

    class Device(FakeDevice):
        def connect(self):
            connections.append(True)
            if len(connections) == 2:
                worker.stop()

        def draw(self, tiles, previous):
            if interruption == "write error" and previous is not None:
                raise protocol.DeviceError("unplugged")

        def poll(self):
            if not touches:
                self.touches += [
                    TouchEvent(9, True),
                    TouchEvent(3, True),
                    TouchEvent(3, True),
                    TouchEvent(5, True),
                    TouchEvent(5, False),
                ]
            elif interruption == "read error":
                raise protocol.DeviceError("unplugged")
            elif interruption == "write error":
                worker.set_tiles(TILES, 1)
            else:
                worker.stop()

        def close(self):
            touches.append("closed")

    connect_to(Device)
    monkeypatch.setattr(worker, "_pause", lambda seconds: None)
    worker.run()
    assert touches[5:8] == [TouchEvent(3, False), TouchEvent(9, False), "closed"]
    assert touches[8:] == ([] if interruption == "stop" else ["closed"])


def test_pending_vibration_requests_result_in_one_vibration(connect_to, app):
    worker = DeviceWorker(TILES)
    events = []

    class Device(FakeDevice):
        def poll(self):
            events.append("poll")
            if events.count("poll") == 1:
                worker.request_vibration()
                worker.request_vibration()
            elif events.count("poll") == 3:
                worker.stop()

        def vibrate(self):
            events.append("vibrate")

    connect_to(Device)
    worker.run()
    assert events == ["poll", "vibrate", "poll", "poll"]


def test_vibration_requested_while_disconnected_is_dropped(connect_to, app):
    worker = DeviceWorker(TILES)
    worker.request_vibration()

    class Device(FakeDevice):
        def poll(self):
            worker.stop()

        def vibrate(self):
            pytest.fail("Outdated vibration")

    connect_to(Device)
    worker.run()


def test_disconnect_while_idle_is_reported_and_reconnects(connect_to, app, monkeypatch):
    worker = DeviceWorker(TILES)
    messages, drawn = [], []
    worker.status_changed.connect(messages.append)

    class Device(FakeDevice):
        def draw(self, tiles, previous):
            drawn.append(previous)

        def poll(self):
            if len(drawn) == 2:
                worker.stop()
            raise protocol.DeviceError("unplugged")

    connect_to(Device)
    monkeypatch.setattr(worker, "_pause", lambda seconds: None)
    worker.run()
    assert drawn == [None, None]
    assert messages.count("Verbindungsfehler · unplugged") == 1
