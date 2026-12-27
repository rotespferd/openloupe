"""What the keyboard and its platform modules share."""

import enum
from typing import Protocol

UNSUPPORTED_MESSAGE = (
    "Tastenkürzel werden in dieser Umgebung nicht unterstützt. "
    "Möglich sind sie unter KDE und GNOME mit Wayland."
)


class Access(enum.Enum):
    """Whether the system lets OpenLoupe press keys."""

    UNSUPPORTED = enum.auto()
    MISSING = enum.auto()
    REQUESTING = enum.auto()
    GRANTED = enum.auto()


class KeyboardError(Exception):
    """A failure with a message for the user."""


class KeyboardUnsupported(KeyboardError):
    """This environment offers no way to press keys."""

    def __init__(self):
        super().__init__(UNSUPPORTED_MESSAGE)


class KeyboardSessionLost(KeyboardError):
    """The access ended; nothing can be sent until it is requested again."""


class KeyboardBackend(Protocol):
    """Press keys on one platform. All methods run in the keyboard thread.

    It is created with a threading.Event that ends waiting for the user in open().
    """

    def open(self) -> None:
        """Obtain access, asking the user if necessary, or raise KeyboardError."""

    def send(self, key: str, pressed: bool) -> None:
        """Press or release one key from KEYS or raise KeyboardError."""

    def process(self) -> None:
        """Raise KeyboardSessionLost if the access has ended. Never waits."""

    def close(self) -> None:
        """Give up the access. Without one, nothing happens."""
