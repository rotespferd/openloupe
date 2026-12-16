from openloupe import protocol
from openloupe.config import DEFAULT_COLORS
from openloupe.device import DeviceWorker


def test_changes_during_upload_coalesce_to_latest_revision(monkeypatch, app):
    worker = DeviceWorker(DEFAULT_COLORS)
    latest = ("#FF0000",) * 15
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

        def draw(self, colors, previous):
            drawn.append((colors, previous))
            if len(drawn) == 1:
                worker.set_colors(("#FFFFFF",) * 15, 1)
                worker.set_colors(latest, 2)
            else:
                worker.stop()

        def close(self):
            closed.append(True)

    monkeypatch.setattr(protocol, "discover", lambda: ["/dev/test"])
    monkeypatch.setattr(protocol, "LiveS", Device)
    worker.run()
    assert drawn == [(DEFAULT_COLORS, None), (latest, DEFAULT_COLORS)]
    assert acknowledgements == [0, 2]
    assert closed == [True]


def test_reconnect_resends_full_latest_configuration(monkeypatch, app):
    worker = DeviceWorker(DEFAULT_COLORS)
    latest = ("#00FF00",) * 15
    attempts, closed, drawn = [], [], []

    class Device:
        def __init__(self, path, stop):
            attempts.append(True)

        def connect(self):
            if len(attempts) == 1:
                raise protocol.DeviceError("disconnected")

        def version(self):
            return "0.1.4"

        def draw(self, colors, previous):
            drawn.append((colors, previous))
            worker.stop()

        def close(self):
            closed.append(True)

    monkeypatch.setattr(protocol, "discover", lambda: ["/dev/test"])
    monkeypatch.setattr(protocol, "LiveS", Device)
    monkeypatch.setattr(worker, "_pause", lambda seconds: worker.set_colors(latest, 1))
    worker.run()
    assert len(attempts) == 2
    assert len(closed) == 2
    assert drawn == [(latest, None)]
