import pytest

from openloupe import protocol
from openloupe.config import ButtonAppearance
from openloupe.device import DeviceWorker
from openloupe.icons import IconCatalog
from openloupe.rendering import render_button


@pytest.mark.parametrize("with_icon", [False, True])
def test_changes_during_upload_coalesce_to_latest_revision(monkeypatch, app, with_icon):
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

    class Device:
        def __init__(self, path, stop):
            pass

        def connect(self):
            pass

        def version(self):
            return "0.1.4"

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

    monkeypatch.setattr(protocol, "discover", lambda: ["/dev/test"])
    monkeypatch.setattr(protocol, "LiveS", Device)
    worker.run()
    assert drawn == [(initial, None), (latest, initial)]
    assert acknowledgements == [0, 2]
    assert closed == [True]


@pytest.mark.parametrize("with_icon", [False, True])
def test_reconnect_resends_full_latest_configuration(monkeypatch, app, with_icon):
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

    class Device:
        def __init__(self, path, stop):
            attempts.append(True)

        def connect(self):
            if len(attempts) == 1:
                raise protocol.DeviceError("disconnected")

        def version(self):
            return "0.1.4"

        def draw(self, tiles, previous):
            drawn.append((tiles, previous))
            worker.stop()

        def close(self):
            closed.append(True)

    monkeypatch.setattr(protocol, "discover", lambda: ["/dev/test"])
    monkeypatch.setattr(protocol, "LiveS", Device)
    monkeypatch.setattr(worker, "_pause", lambda seconds: worker.set_tiles(latest, 1))
    worker.run()
    assert len(attempts) == 2
    assert len(closed) == 2
    assert drawn == [(latest, None)]


@pytest.mark.parametrize("with_icon", [False, True])
def test_disconnect_during_update_reconnects_with_full_latest_tiles(monkeypatch, app, with_icon):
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

    class Device:
        def __init__(self, path, stop):
            pass

        def connect(self):
            pass

        def version(self):
            return "0.1.4"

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

    monkeypatch.setattr(protocol, "discover", lambda: ["/dev/test"])
    monkeypatch.setattr(protocol, "LiveS", Device)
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
