"""Environment for programs that must not inherit OpenLoupe's own Python setup."""

import os
import shutil
import sys
from collections.abc import Mapping

NIX_STORE = "/nix/store/"


def launch_environment(
    environ: Mapping[str, str] = os.environ, python_prefix: str = sys.base_prefix
) -> dict[str, str]:
    """Undo what the Nix wrapper changes for OpenLoupe itself.

    It puts a bare Python first in PATH and disables user packages. A script using
    "#!/usr/bin/env python3" would otherwise not find the packages of the user's Python.
    """
    environment = dict(environ)
    if not python_prefix.startswith(NIX_STORE):
        return environment
    environment.pop("PYTHONNOUSERSITE", None)
    if "PATH" in environment:
        own_directory = os.path.join(python_prefix, "bin")
        environment["PATH"] = os.pathsep.join(
            entry for entry in environment["PATH"].split(os.pathsep) if entry != own_directory
        )
    return environment


def find_program(name: str) -> str | None:
    """Locate an executable the way a started program would find it."""
    return shutil.which(name, path=launch_environment().get("PATH"))
