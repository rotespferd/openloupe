"""One background owner for the serial connection, with coalesced pixel updates."""

import threading
import time

from PySide6.QtCore import QThread, Signal

from . import protocol


class DeviceWorker(QThread):
    status_changed = Signal(str)
    synchronized = Signal(int)

    def __init__(self, tiles: tuple[bytes, ...], parent=None):
        super().__init__(parent)
        self._stop = threading.Event()
        self._condition = threading.Condition()
        self._tiles = protocol.validate_tiles(tiles)
        self._revision = 0

    def set_tiles(self, tiles: tuple[bytes, ...], revision: int) -> None:
        with self._condition:
            self._tiles = protocol.validate_tiles(tiles)
            self._revision = revision
            self._condition.notify_all()

    def stop(self) -> None:
        self._stop.set()
        with self._condition:
            self._condition.notify_all()

    def _pause(self, seconds: float) -> None:
        # Offline edits need not trigger another immediate discovery attempt.
        self._stop.wait(seconds)

    def run(self) -> None:
        while not self._stop.is_set():
            device = None
            try:
                ports = protocol.discover()
                if not ports:
                    self.status_changed.emit("Offline · kein Live S angeschlossen")
                    self._pause(2)
                    continue
                device = protocol.LiveS(ports[0], self._stop)
                self.status_changed.emit("Verbinde mit Loupedeck Live S …")
                device.connect()
                version = device.version()
                previous = None
                sent_revision = -1
                last_ping = time.monotonic()
                while not self._stop.is_set():
                    with self._condition:
                        if sent_revision == self._revision:
                            self._condition.wait(timeout=0.25)
                        tiles, revision = self._tiles, self._revision
                    if revision != sent_revision:
                        device.draw(tiles, previous)
                        previous, sent_revision = tiles, revision
                        self.status_changed.emit(f"Verbunden · Live S · Firmware {version}")
                        self.synchronized.emit(revision)
                    if time.monotonic() - last_ping >= 3:
                        device.version()  # Read replies and detect silent disconnects.
                        last_ping = time.monotonic()
            except (OSError, ValueError) as error:
                if not self._stop.is_set():
                    self.status_changed.emit(f"Verbindungsfehler · {error}")
            finally:
                if device is not None:
                    device.close()
            if not self._stop.is_set():
                self._pause(2)
