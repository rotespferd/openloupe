"""Keep track of which buttons hold which keys."""

import contextlib
from collections.abc import Callable

from .keyboard_types import KeyboardError, KeyboardSessionLost


class HeldKeys:
    """Press a key for the first button holding it and release it after the last one."""

    def __init__(self, send: Callable[[str, bool], None]):
        self._send = send
        self._keys: dict[int, tuple[str, ...]] = {}

    def press(self, owner: int, keys: tuple[str, ...]) -> None:
        """Hold all keys or, if one of them fails, none. A second press changes nothing."""
        if owner in self._keys:
            return
        self._keys[owner] = ()
        try:
            for key in keys:
                if not self._is_held(key):
                    self._send(key, True)
                self._keys[owner] += (key,)
        except KeyboardError:
            with contextlib.suppress(KeyboardError):
                self.release(owner)
            raise

    def release(self, owner: int) -> None:
        """Release in reverse order; a failing key does not keep the others pressed."""
        first_error = None
        for key in reversed(self._keys.pop(owner, ())):
            if self._is_held(key):
                continue
            try:
                self._send(key, False)
            except KeyboardSessionLost:
                raise
            except KeyboardError as error:
                first_error = first_error or error
        if first_error is not None:
            raise first_error

    def release_all(self) -> None:
        for owner in list(self._keys):
            with contextlib.suppress(KeyboardError):
                self.release(owner)

    def discard(self) -> None:
        """Forget everything without sending, because the access is gone."""
        self._keys.clear()

    def _is_held(self, key: str) -> bool:
        return any(key in keys for keys in self._keys.values())
