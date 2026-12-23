"""Installed applications on macOS, read from application bundles."""

import plistlib
from collections.abc import Iterator
from pathlib import Path

from .application_types import Application, LaunchCommand, walk_directories

BUNDLE_SUFFIX = ".app"
SHARED_DIRECTORY = Path("/Applications")
SYSTEM_DIRECTORY = Path("/System/Applications")


def installed_applications() -> list[Application]:
    applications: dict[str, Application] = {}
    for bundle in _bundles():
        application = _read_bundle(bundle)
        if application is not None:
            applications.setdefault(application.id, application)
    return list(applications.values())


def find_application(app_id: str) -> Application | None:
    return next((app for app in installed_applications() if app.id == app_id), None)


def launch_command(app_id: str) -> LaunchCommand:
    # macOS resolves the identifier itself, also for applications outside the searched folders.
    return LaunchCommand(("/usr/bin/open", "-b", app_id), reports_start=True)


def _bundles() -> Iterator[Path]:
    for root in (SHARED_DIRECTORY, Path.home() / "Applications", SYSTEM_DIRECTORY):
        for directory, directories, _ in walk_directories(root):
            bundles = [name for name in directories if name.endswith(BUNDLE_SUFFIX)]
            # Bundles contain helper applications that are not meant to be started directly.
            directories[:] = [name for name in directories if name not in bundles]
            yield from (directory / name for name in bundles)


def _read_bundle(bundle: Path) -> Application | None:
    try:
        info = plistlib.loads((bundle / "Contents/Info.plist").read_bytes())
    except Exception:  # plistlib reports defects with many types; skip only this bundle.
        return None
    if not isinstance(info, dict):
        return None
    app_id = _text(info, "CFBundleIdentifier")
    if app_id is None:
        return None
    name = _text(info, "CFBundleDisplayName") or _text(info, "CFBundleName") or bundle.stem
    return Application(app_id, name)


def _text(info: dict, key: str) -> str | None:
    value = info.get(key)
    return value if isinstance(value, str) and value else None
