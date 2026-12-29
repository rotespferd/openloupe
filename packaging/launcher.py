"""Entry point of the standalone builds; see openloupe.spec.

PyInstaller describes the bundled libraries in environment variables. Programs and scripts
started by OpenLoupe would inherit them and load libraries that do not fit.
"""

import os
import sys

from PySide6.QtCore import QCoreApplication

if sys.platform == "linux":
    # This process is not affected: the dynamic linker has already read the variable.
    original = os.environ.pop("LD_LIBRARY_PATH_ORIG", None)
    os.environ.pop("LD_LIBRARY_PATH", None)
    if original is not None:
        os.environ["LD_LIBRARY_PATH"] = original

os.environ.pop("QML2_IMPORT_PATH", None)
if plugins := os.environ.pop("QT_PLUGIN_PATH", None):
    QCoreApplication.addLibraryPath(plugins)

from openloupe.app import main  # noqa: E402

raise SystemExit(main())
