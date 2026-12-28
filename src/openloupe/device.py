"""One background owner for the serial connection.

Pixel updates are coalesced to the latest state; touches are reported one by one,
each with its begin and its end.
"""

import threading
import time

from PySide6.QtCore import QThread, Signal

from . import protocol


class DeviceWorker(QThread):
    status_changed = Signal(str)
    synchronized = Signal(int)
    # Queued to the GUI thread once per touch; Qt never merges queued signals.
    touched = Signal(int)
    # Follows every touch once no finger is left on the key or the connection has ended.
    released = Signal(int)

    def __init__(self, tiles: tuple[bytes, ...], parent=None):
        super().__init__(parent)
        self._stop = threading.Event()
        self._lock = threading.Lock()
        self._tiles = protocol.validate_tiles(tiles)
        self._revision = 0
        self._vibration_requested = False
        self._touched_keys: set[int] = set()

    def set_tiles(self, tiles: tuple[bytes, ...], revision: int) -> None:
        with self._lock:
            self._tiles = protocol.validate_tiles(tiles)
            self._revision = revision

    def request_vibration(self) -> None:
        """Vibrate once soon; requests that are still pending are not added up."""
        with self._lock:
            self._vibration_requested = True

    def _take_vibration_request(self) -> bool:
        with self._lock:
            requested, self._vibration_requested = self._vibration_requested, False
        return requested

    def stop(self) -> None:
        self._stop.set()

    def _report_touches(self, device: protocol.LiveS) -> None:
        for key, pressed in device.take_touches():
            if pressed:
                self._touched_keys.add(key)
                self.touched.emit(key)
            else:
                self._touched_keys.discard(key)
                self.released.emit(key)

    def _release_touched_keys(self) -> None:
        """Stand in for the device, which can no longer report the end of these touches."""
        for key in sorted(self._touched_keys):
            self.released.emit(key)
        self._touched_keys.clear()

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
                self._take_vibration_request()  # Belongs to a touch before the connection.
                version = device.version()
                self._report_touches(device)
                previous = None
                sent_revision = -1
                last_ping = time.monotonic()
                while not self._stop.is_set():
                    if self._take_vibration_request():
                        device.vibrate()
                        self._report_touches(device)
                    with self._lock:
                        tiles, revision = self._tiles, self._revision
                    if revision != sent_revision:
                        device.draw(tiles, previous)
                        self._report_touches(device)
                        previous, sent_revision = tiles, revision
                        self.status_changed.emit(f"Verbunden · Live S · Firmware {version}")
                        self.synchronized.emit(revision)
                    else:
                        device.poll()
                        self._report_touches(device)
                    if time.monotonic() - last_ping >= 3:
                        device.version()  # Read replies and detect silent disconnects.
                        self._report_touches(device)
                        last_ping = time.monotonic()
            except (OSError, ValueError) as error:
                if not self._stop.is_set():
                    self.status_changed.emit(f"Verbindungsfehler · {error}")
            finally:
                self._release_touched_keys()  # First, because closing may take a moment.
                if device is not None:
                    device.close()
            if not self._stop.is_set():
                self._pause(2)
