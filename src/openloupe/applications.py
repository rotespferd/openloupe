"""Find installed applications and resolve their identifiers for starting them.

Identifiers are resolved at every start, because program paths change with updates.
"""

import sys

from . import application_bundles, desktop_entries
from .application_types import Application, ApplicationError, LaunchCommand

__all__ = [
    "Application",
    "ApplicationError",
    "LaunchCommand",
    "find_application",
    "installed_applications",
    "launch_command",
]

_platform = application_bundles if sys.platform == "darwin" else desktop_entries


def installed_applications() -> tuple[Application, ...]:
    """Return the applications to choose from, sorted by name."""
    return tuple(
        sorted(_platform.installed_applications(), key=lambda app: (app.name.casefold(), app.id))
    )


def find_application(app_id: str) -> Application | None:
    """Return an installed application, even if it is hidden from the list."""
    return _platform.find_application(app_id)


def launch_command(app_id: str) -> LaunchCommand:
    """Resolve the current start command or raise ApplicationError."""
    return _platform.launch_command(app_id)
