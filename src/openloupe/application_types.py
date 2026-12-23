"""What the platform-specific application searches have in common."""

import os
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path


class ApplicationError(Exception):
    """An application cannot be started, with a message for the user."""


@dataclass(frozen=True)
class Application:
    id: str
    name: str


@dataclass(frozen=True)
class LaunchCommand:
    argv: tuple[str, ...]
    cwd: Path | None = None  # None stands for the home directory.
    # The command only hands over to the application; its exit code tells whether that worked.
    reports_start: bool = False


def walk_directories(root: Path) -> Iterator[tuple[Path, list[str], list[str]]]:
    """Like os.walk in sorted order, following links but visiting no directory twice.

    Nix profiles link whole directories, so links cannot simply be ignored.
    """
    visited = set()
    for directory, directories, files in os.walk(root, followlinks=True):
        real_path = os.path.realpath(directory)
        if real_path in visited:
            directories.clear()
            continue
        visited.add(real_path)
        directories.sort()
        yield Path(directory), directories, sorted(files)
