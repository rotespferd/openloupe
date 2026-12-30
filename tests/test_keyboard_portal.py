"""The portal is simulated at the level of D-Bus messages; nothing reaches the session bus."""

import socket
import stat
import threading
from collections import deque

import pytest

pytest.importorskip("jeepney", reason="The portal exists only under Linux")

from jeepney import (  # noqa: E402
    DBusAddress,
    HeaderFields,
    new_error,
    new_method_return,
    new_signal,
)
from jeepney.io.blocking import DBusConnection  # noqa: E402

from openloupe import keyboard_portal  # noqa: E402
from openloupe.keyboard_portal import PortalBackend, token_path  # noqa: E402
from openloupe.keyboard_types import (  # noqa: E402
    KeyboardError,
    KeyboardSessionLost,
    KeyboardUnsupported,
)

REQUEST = "/org/freedesktop/portal/desktop/request/1_1/"
SESSION = "/org/freedesktop/portal/desktop/session/1_1/openloupe"


class FakePortal(DBusConnection):
    """A connection whose other end answers like the portal."""

    def __init__(self):
        self.calls = []
        self.device_types = 3
        self.granted_devices = 1
        self.start_code = 0
        self.answers_start = True
        self.tokens = iter(["token-1", "token-2", "token-3"])
        self.rejected = set()
        self.silent = set()
        self.disconnected = False
        self._incoming = deque()
        own_end, self._other_end = socket.socketpair()
        super().__init__(own_end)

    def send(self, message, serial=None):
        if self.disconnected:
            raise BrokenPipeError
        message.serialise(serial=serial)  # Fails if values do not match the signature.
        message.header.serial = serial
        member = message.header.fields[HeaderFields.member]
        self.calls.append((member, message.body))
        if member in self.silent:
            return
        if member in self.rejected:
            self._incoming.append(new_error(message, "org.freedesktop.DBus.Error.Failed"))
            return
        match member:
            case "Hello":
                self._reply(message, "s", (":1.1",))
            case "Get":
                self._reply(message, "v", (("u", self.device_types),))
            case "CreateSession":
                self._respond(message, 0, {"session_handle": ("s", SESSION)})
            case "SelectDevices":
                self._respond(message, 0, {})
            case "Start":
                results = {"devices": ("u", self.granted_devices)}
                if self.start_code == 0:
                    results["restore_token"] = ("s", next(self.tokens))
                self._respond(message, self.start_code, results, answer=self.answers_start)
            case _:
                self._reply(message)

    send_message = send  # The name that the base class uses.

    def receive(self, *, timeout=None):
        if self._incoming:
            return self._incoming.popleft()
        if self.disconnected:
            raise ConnectionResetError
        raise TimeoutError

    def close(self):
        super().close()
        self._other_end.close()

    def end_session(self):
        address = DBusAddress(SESSION, interface="org.freedesktop.portal.Session")
        self._incoming.append(new_signal(address, "Closed", "a{sv}", ({},)))

    def options(self, member):
        return next(body for name, body in reversed(self.calls) if name == member)[-1]

    def keys(self):
        return [body[2:] for name, body in self.calls if name == "NotifyKeyboardKeycode"]

    def _reply(self, message, signature=None, body=()):
        self._incoming.append(new_method_return(message, signature, body))

    def _respond(self, message, code, results, answer=True):
        path = REQUEST + message.header.fields[HeaderFields.member]
        address = DBusAddress(path, interface="org.freedesktop.portal.Request")
        if answer:
            # Sent before the reply, which is the most difficult order for the client.
            self._incoming.append(new_signal(address, "Response", "ua{sv}", (code, results)))
        self._reply(message, "o", (path,))


@pytest.fixture
def portal(monkeypatch, home):
    monkeypatch.setenv("WAYLAND_DISPLAY", "wayland-test")
    monkeypatch.setenv("XDG_STATE_HOME", str(home / "state"))
    portal = FakePortal()
    monkeypatch.setattr(keyboard_portal, "open_dbus_connection", lambda: portal)
    return portal


@pytest.fixture
def reconnect(monkeypatch):
    """Provide a new connection, as after restarting OpenLoupe."""

    def connect():
        portal = FakePortal()
        portal.tokens = iter(["token-2"])
        monkeypatch.setattr(keyboard_portal, "open_dbus_connection", lambda: portal)
        return portal

    return connect


@pytest.fixture
def backend(portal):
    return PortalBackend(threading.Event())


def test_access_covers_only_the_keyboard_and_is_kept(backend, portal):
    backend.open(ask=True)
    methods = [name for name, _ in portal.calls]
    assert methods == ["Hello", "AddMatch", "Get", "CreateSession", "SelectDevices", "Start"]
    assert portal.options("SelectDevices") == {"types": ("u", 1), "persist_mode": ("u", 2)}


def test_keys_are_sent_as_positions(backend, portal):
    backend.open(ask=True)
    backend.send("AltRight", True)
    backend.send("F13", True)
    backend.send("AltRight", False)
    assert portal.keys() == [(100, 1), (183, 1), (100, 0)]


def test_every_start_replaces_the_token(backend, portal, reconnect):
    backend.open(ask=True)
    assert token_path().read_text() == "token-1"
    assert stat.S_IMODE(token_path().stat().st_mode) == 0o600
    backend.close()
    second = reconnect()
    backend.open(ask=True)
    assert second.options("SelectDevices")["restore_token"] == ("s", "token-1")
    assert token_path().read_text() == "token-2"
    assert list(token_path().parent.iterdir()) == [token_path()]


def test_access_works_even_if_the_token_cannot_be_stored(backend, portal, home):
    (home / "state").write_text("not a directory")
    backend.open(ask=True)
    backend.send("KeyA", True)
    assert portal.keys() == [(30, 1)]


@pytest.mark.parametrize(("code", "message"), [(1, "abgelehnt"), (2, "fehlgeschlagen")])
def test_refusal_explains_how_to_grant_access(backend, portal, code, message):
    portal.start_code = code
    with pytest.raises(KeyboardError, match=f"{message}.*Freigabe anfragen"):
        backend.open(ask=True)
    assert not token_path().exists()


def test_access_without_keyboard_is_not_enough(backend, portal):
    portal.granted_devices = 2
    with pytest.raises(KeyboardError, match="keine Tastatur"):
        backend.open(ask=True)


def test_missing_keyboard_support_is_unsupported(backend, portal):
    portal.device_types = 2
    with pytest.raises(KeyboardUnsupported, match="nicht unterstützt"):
        backend.open(ask=True)
    assert "CreateSession" not in [name for name, _ in portal.calls]


def test_missing_portal_is_unsupported(backend, portal):
    portal.rejected = {"Get"}
    with pytest.raises(KeyboardUnsupported):
        backend.open(ask=True)


def test_session_without_wayland_is_unsupported(backend, portal, monkeypatch):
    monkeypatch.delenv("WAYLAND_DISPLAY")
    with pytest.raises(KeyboardUnsupported):
        backend.open(ask=True)
    assert [name for name, _ in portal.calls] == ["Hello"]


@pytest.mark.parametrize("error", [KeyError, RuntimeError, ConnectionRefusedError])
def test_missing_session_bus_is_unsupported(backend, monkeypatch, error):
    def fail():
        raise error

    monkeypatch.setattr(keyboard_portal, "open_dbus_connection", fail)
    with pytest.raises(KeyboardUnsupported):
        backend.open(ask=True)


def test_open_dialog_ends_with_openloupe(portal):
    stop = threading.Event()
    portal.answers_start = False
    backend = PortalBackend(stop)
    threading.Timer(0.05, stop.set).start()
    with pytest.raises(KeyboardError):
        backend.open(ask=True)
    backend.close()
    assert portal.calls[-1][0] == "Close"


def test_session_ended_by_the_user_is_noticed(backend, portal):
    backend.open(ask=True)
    backend.process()
    portal.end_session()
    with pytest.raises(KeyboardSessionLost, match="beendet"):
        backend.process()
    backend.close()
    assert portal.calls[-1][0] != "Close"


def test_session_end_is_noticed_while_keys_are_sent(backend, portal):
    backend.open(ask=True)
    portal.end_session()
    backend.send("KeyA", True)
    with pytest.raises(KeyboardSessionLost):
        backend.process()


def test_lost_connection_ends_the_session(backend, portal):
    backend.open(ask=True)
    portal.disconnected = True
    with pytest.raises(KeyboardSessionLost):
        backend.process()
    with pytest.raises(KeyboardSessionLost):
        backend.send("KeyA", True)
    with pytest.raises(KeyboardSessionLost):
        backend.process()


def test_unanswered_key_ends_the_session(backend, portal):
    backend.open(ask=True)
    portal.silent = {"NotifyKeyboardKeycode"}
    with pytest.raises(KeyboardSessionLost, match="antwortet nicht"):
        backend.send("KeyA", True)
    with pytest.raises(KeyboardSessionLost):
        backend.process()


def test_rejected_key_is_an_error_without_ending_the_session(backend, portal):
    backend.open(ask=True)
    portal.rejected = {"NotifyKeyboardKeycode"}
    with pytest.raises(KeyboardError) as caught:
        backend.send("KeyA", True)
    assert not isinstance(caught.value, KeyboardSessionLost)
    backend.process()


def test_close_ends_the_session_once(backend, portal):
    backend.open(ask=True)
    backend.close()
    backend.close()
    assert [name for name, _ in portal.calls].count("Close") == 1
