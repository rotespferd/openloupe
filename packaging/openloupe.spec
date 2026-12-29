# PyInstaller definition: a single executable on Linux, OpenLoupe.app on macOS.
import sys
from importlib.metadata import version

from PyInstaller.utils.hooks import collect_data_files

analysis = Analysis(
    ["launcher.py"],
    datas=collect_data_files("openloupe") + [("../LICENSE", "openloupe")],
)
# Needs GTK from the system, which does not mix with the bundled GLib. Qt works without it.
analysis.binaries = [entry for entry in analysis.binaries if "libqgtk3" not in entry[0]]
pyz = PYZ(analysis.pure)

if sys.platform == "darwin":
    exe = EXE(pyz, analysis.scripts, exclude_binaries=True, name="openloupe", console=False)
    BUNDLE(
        COLLECT(exe, analysis.binaries, analysis.datas, name="openloupe"),
        name="OpenLoupe.app",
        bundle_identifier="io.github.rotespferd.openloupe",
        version=version("openloupe"),
        info_plist={"LSMinimumSystemVersion": "14.0"},  # Required by the Qt wheels.
    )
else:
    EXE(pyz, analysis.scripts, analysis.binaries, analysis.datas, name="openloupe")
