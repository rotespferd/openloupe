"""Press keys under Linux through the RemoteDesktop portal of the desktop.

https://flatpak.github.io/xdg-desktop-portal/docs/doc-org.freedesktop.portal.RemoteDesktop.html
"""

import contextlib
import math
import os
import threading
import time
from collections import deque
from pathlib import Path

from jeepney import DBusAddress, HeaderFields, MatchRule, Message, Properties, new_method_call
from jeepney.bus_messages import message_bus
from jeepney.io.blocking import DBusConnection, open_dbus_connection
from jeepney.wrappers import DBusErrorResponse, unwrap_msg
from platformdirs import user_state_path

from .atomic_file import replace_file
from .keyboard_types import KeyboardError, KeyboardSessionLost, KeyboardUnsupported
from .keys import KEYS

PORTAL_NAME = "org.freedesktop.portal.Desktop"
PORTAL_PATH = "/org/freedesktop/portal/desktop"
REMOTE_DESKTOP = DBusAddress(PORTAL_PATH, PORTAL_NAME, "org.freedesktop.portal.RemoteDesktop")
SESSION_INTERFACE = "org.freedesktop.portal.Session"

KEYBOARD_DEVICE = 1
PERSIST_UNTIL_REVOKED = 2
RESPONSE_SUCCESS = 0
RESPONSE_REFUSED = 1

CALL_TIMEOUT_S = 5
# How late the end of OpenLoupe is noticed while the system dialog is open.
STOP_CHECK_INTERVAL_S = 0.2

HOW_TO_GRANT = "Zum Erteilen „Freigabe anfragen“ wählen und im Dialog des Systems zustimmen."
REFUSED_MESSAGE = f"Die Freigabe zum Auslösen von Tasten wurde abgelehnt. {HOW_TO_GRANT}"
FAILED_MESSAGE = f"Die Freigabe zum Auslösen von Tasten ist fehlgeschlagen. {HOW_TO_GRANT}"
NO_KEYBOARD_MESSAGE = f"Die Freigabe umfasst keine Tastatur. {HOW_TO_GRANT}"
ENDED_MESSAGE = f"Das System hat die Freigabe zum Auslösen von Tasten beendet. {HOW_TO_GRANT}"
NO_ANSWER_MESSAGE = f"Das System antwortet nicht auf die Anfrage. {HOW_TO_GRANT}"


def token_path() -> Path:
    # Not part of the configuration, which must not change just by opening OpenLoupe.
    return user_state_path("openloupe", appauthor=False) / "keyboard-portal-token"


class PortalBackend:
    """One portal session at a time; see KeyboardBackend for the interface."""

    # The portal shows its dialog whenever a stored access is no longer valid.
    recheck_interval_s = None

    def __init__(self, stop: threading.Event):
        self._stop = stop
        self._connection: DBusConnection | None = None
        self._session: str | None = None
        # Filled with signals while any other message is awaited.
        self._session_closed: deque[Message] = deque()

    def open(self, ask: bool) -> None:
        # The portal decides itself whether to ask; it cannot check silently.
        if not os.environ.get("WAYLAND_DISPLAY"):
            raise KeyboardUnsupported
        self._connect()
        self._require_keyboard_support()
        session = self._request(
            "CreateSession", "a{sv}", options={"session_handle_token": ("s", "openloupe")}
        )
        self._session = session["session_handle"][1]
        options = {
            "types": ("u", KEYBOARD_DEVICE),
            "persist_mode": ("u", PERSIST_UNTIL_REVOKED),
        }
        if token := _load_token():
            options["restore_token"] = ("s", token)
        self._request("SelectDevices", "oa{sv}", self._session, options=options)
        # The empty string is the parent window. The user may take any time to answer.
        granted = self._request("Start", "osa{sv}", self._session, "", timeout=math.inf)
        if "restore_token" in granted:
            _store_token(granted["restore_token"][1])
        if not granted.get("devices", ("u", 0))[1] & KEYBOARD_DEVICE:
            raise KeyboardError(NO_KEYBOARD_MESSAGE)

    def send(self, key: str, pressed: bool) -> None:
        if self._session is None:
            raise KeyboardSessionLost(ENDED_MESSAGE)
        code = KEYS[key].linux_code
        self._call(
            new_method_call(
                REMOTE_DESKTOP,
                "NotifyKeyboardKeycode",
                "oa{sv}iu",
                (self._session, {}, code, int(pressed)),
            )
        )

    def process(self) -> None:
        if self._connection is None:
            raise KeyboardSessionLost(ENDED_MESSAGE)
        try:
            while True:
                self._connection.recv_messages(timeout=0)
        except TimeoutError:
            pass  # Everything that has arrived is read.
        except OSError as error:
            raise KeyboardSessionLost(ENDED_MESSAGE) from error
        if self._session_closed:
            raise KeyboardSessionLost(ENDED_MESSAGE)

    def close(self) -> None:
        if self._connection is None:
            return
        if self._session is not None and not self._session_closed:
            session = DBusAddress(self._session, PORTAL_NAME, SESSION_INTERFACE)
            with contextlib.suppress(KeyboardError):
                self._call(new_method_call(session, "Close"))
        self._disconnect()

    def _connect(self) -> None:
        self._session_closed.clear()
        try:
            self._connection = open_dbus_connection()
        except (OSError, KeyError, RuntimeError) as error:
            # jeepney reports a missing or unusable bus address as KeyError or RuntimeError.
            raise KeyboardUnsupported from error
        self._connection.filter(
            MatchRule(type="signal", interface=SESSION_INTERFACE, member="Closed"),
            queue=self._session_closed,
        )
        signals = MatchRule(type="signal", sender=PORTAL_NAME, path_namespace=PORTAL_PATH)
        self._call(message_bus.AddMatch(signals))

    def _disconnect(self) -> None:
        # The portal also ends sessions and dialogs of connections that are gone.
        if self._connection is not None:
            self._connection.close()
        self._connection = None
        self._session = None

    def _require_keyboard_support(self) -> None:
        try:
            ((_, devices),) = self._call(Properties(REMOTE_DESKTOP).get("AvailableDeviceTypes"))
        except _CallRejected as error:
            # Without a portal, or with one that does not offer this interface.
            raise KeyboardUnsupported from error
        if not devices & KEYBOARD_DEVICE:
            raise KeyboardUnsupported

    def _call(self, message: Message) -> tuple:
        """Return the body of the reply. Without one, the connection is given up."""
        try:
            return unwrap_msg(self._connection.send_and_get_reply(message, timeout=CALL_TIMEOUT_S))
        except DBusErrorResponse as error:
            raise _CallRejected("Das System hat das Auslösen von Tasten abgelehnt.") from error
        except OSError as error:
            self._disconnect()
            timed_out = isinstance(error, TimeoutError)
            raise KeyboardSessionLost(NO_ANSWER_MESSAGE if timed_out else ENDED_MESSAGE) from error

    def _request(
        self,
        method: str,
        signature: str,
        *arguments: str,
        options: dict | None = None,
        timeout: float = CALL_TIMEOUT_S,
    ) -> dict[str, tuple]:
        """Call a method that answers with a Response signal, and return its results."""
        responses: deque[Message] = deque()
        rule = MatchRule(
            type="signal", interface="org.freedesktop.portal.Request", member="Response"
        )
        # The response may arrive before the reply that names its request.
        with self._connection.filter(rule, queue=responses):
            (request,) = self._call(
                new_method_call(REMOTE_DESKTOP, method, signature, (*arguments, options or {}))
            )
            code, results = self._wait_for_response(responses, request, timeout).body
        if code == RESPONSE_REFUSED:
            raise KeyboardError(REFUSED_MESSAGE)
        if code != RESPONSE_SUCCESS:
            raise KeyboardError(FAILED_MESSAGE)
        return results

    def _wait_for_response(
        self, responses: deque[Message], request: str, timeout: float
    ) -> Message:
        deadline = time.monotonic() + timeout
        while not self._stop.is_set():
            try:
                response = self._connection.recv_until_filtered(
                    responses, timeout=STOP_CHECK_INTERVAL_S
                )
            except TimeoutError as error:
                if self._session_closed:
                    raise KeyboardSessionLost(ENDED_MESSAGE) from error
                if time.monotonic() >= deadline:
                    raise KeyboardError(NO_ANSWER_MESSAGE) from error
            except OSError as error:
                self._disconnect()
                raise KeyboardSessionLost(ENDED_MESSAGE) from error
            else:
                if response.header.fields[HeaderFields.path] == request:
                    return response
        raise KeyboardError(FAILED_MESSAGE)


class _CallRejected(KeyboardError):
    """The portal answered a call with an error."""


def _load_token() -> str | None:
    try:
        return token_path().read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None


def _store_token(token: str) -> None:
    """Keep the token for the next start; each one is valid only once."""
    # Without it, access still works but has to be confirmed again next time.
    with contextlib.suppress(OSError):
        replace_file(token_path(), token)
