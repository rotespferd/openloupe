import plistlib

import pytest

from openloupe import application_bundles, applications
from openloupe.applications import (
    Application,
    LaunchCommand,
    find_application,
    installed_applications,
    launch_command,
)


@pytest.fixture
def roots(tmp_path, home, monkeypatch):
    """Imitated macOS application folders, which work on every platform."""
    shared, system = tmp_path / "Applications", tmp_path / "System"
    monkeypatch.setattr(applications, "_platform", application_bundles)
    monkeypatch.setattr(application_bundles, "SHARED_DIRECTORY", shared)
    monkeypatch.setattr(application_bundles, "SYSTEM_DIRECTORY", system)
    return shared, home / "Applications", system


def add_bundle(path, **info):
    contents = path / "Contents"
    contents.mkdir(parents=True)
    (contents / "Info.plist").write_bytes(plistlib.dumps(info))


def test_bundles_are_found_in_all_folders_but_not_inside_bundles(roots):
    shared, user, system = roots
    add_bundle(shared / "Editor.app", CFBundleIdentifier="org.example.editor")
    add_bundle(
        shared / "Editor.app/Contents/Helper.app", CFBundleIdentifier="org.example.editor.helper"
    )
    add_bundle(user / "Tools/Own.app", CFBundleIdentifier="org.example.own")
    add_bundle(system / "Utilities/Terminal.app", CFBundleIdentifier="com.apple.Terminal")
    assert installed_applications() == (
        Application("org.example.editor", "Editor"),
        Application("org.example.own", "Own"),
        Application("com.apple.Terminal", "Terminal"),
    )


def test_name_prefers_display_name(roots):
    add_bundle(
        roots[0] / "a.app", CFBundleIdentifier="a", CFBundleDisplayName="Anzeige", CFBundleName="A"
    )
    add_bundle(roots[0] / "b.app", CFBundleIdentifier="b", CFBundleName="Bundle")
    assert [application.name for application in installed_applications()] == ["Anzeige", "Bundle"]


def test_first_bundle_wins_and_unusable_bundles_are_skipped(roots):
    shared, user, _ = roots
    add_bundle(shared / "New.app", CFBundleIdentifier="same")
    add_bundle(user / "Old.app", CFBundleIdentifier="same")
    add_bundle(shared / "Anonymous.app", CFBundleName="Ohne Kennung")
    (shared / "Empty.app").mkdir()
    add_bundle(shared / "Defective.app")
    (shared / "Defective.app/Contents/Info.plist").write_text(
        "<plist><dict><key>x</key><date>gestern</date></dict></plist>"
    )
    assert installed_applications() == (Application("same", "New"),)


def test_application_is_started_by_its_identifier(roots):
    add_bundle(roots[0] / "Editor.app", CFBundleIdentifier="org.example.editor")
    assert find_application("org.example.editor") == Application("org.example.editor", "Editor")
    assert find_application("org.example.missing") is None
    assert launch_command("org.example.editor") == LaunchCommand(
        ("/usr/bin/open", "-b", "org.example.editor"), reports_start=True
    )
