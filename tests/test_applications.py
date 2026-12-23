import os
from pathlib import Path

import pytest

from openloupe import applications, desktop_entries
from openloupe.applications import (
    Application,
    ApplicationError,
    LaunchCommand,
    find_application,
    installed_applications,
    launch_command,
)


def names():
    return [application.name for application in installed_applications()]


def argv(add_application, command, **values):
    add_application("exec", Exec=command, **values)
    return launch_command("exec.desktop").argv


def test_applications_are_sorted_by_name_and_identified_by_relative_path(add_application):
    add_application("zeta", Name="zeta")
    add_application("kde/org.example.Alpha", Name="Alpha")
    add_application("beta", Name="Beta")
    assert installed_applications() == (
        Application("kde-org.example.Alpha.desktop", "Alpha"),
        Application("beta.desktop", "Beta"),
        Application("zeta.desktop", "zeta"),
    )


def test_missing_directories_mean_no_applications(linux_applications):
    assert installed_applications() == ()
    assert find_application("missing.desktop") is None
    with pytest.raises(ApplicationError, match="Anwendung nicht verfügbar: missing.desktop"):
        launch_command("missing.desktop")


def test_user_entry_replaces_system_entry(add_application):
    add_application("editor", system=True, Name="System", Exec="system")
    add_application("editor", Name="Eigener", Exec="user")
    assert installed_applications() == (Application("editor.desktop", "Eigener"),)
    assert launch_command("editor.desktop").argv == ("user",)


def test_hidden_user_entry_removes_system_entry(add_application):
    add_application("editor", system=True)
    add_application("editor", Hidden="true")
    assert installed_applications() == ()
    assert find_application("editor.desktop") is None


@pytest.mark.parametrize(
    ("values", "listed"),
    [
        ({"NoDisplay": "true"}, False),
        ({"NoDisplay": "false"}, True),
        ({"TryExec": "openloupe-missing-program"}, False),
        ({"TryExec": "/bin/sh"}, True),
        ({"OnlyShowIn": "GNOME;"}, False),
        ({"OnlyShowIn": "GNOME;KDE;"}, True),
        ({"NotShowIn": "KDE;"}, False),
        ({"NotShowIn": "GNOME;"}, True),
    ],
)
def test_unsuitable_applications_are_not_listed_but_stay_startable(
    add_application, monkeypatch, values, listed
):
    monkeypatch.setenv("XDG_CURRENT_DESKTOP", "KDE:plasma")
    add_application("app", Name="App", Exec="app", **values)
    assert names() == (["App"] if listed else [])
    assert find_application("app.desktop") == Application("app.desktop", "App")
    assert launch_command("app.desktop").argv == ("app",)


@pytest.mark.parametrize("values", [{"Type": "Link"}, {"Exec": ""}, {"Exec": 'app "offen'}])
def test_entries_that_cannot_be_started_are_no_applications(add_application, values):
    add_application("app", **values)
    assert installed_applications() == ()
    assert find_application("app.desktop") is None


def test_defective_entries_do_not_affect_others(add_application, linux_applications):
    good = add_application("good", Name="Gut")
    (good.parent / "binary.desktop").write_bytes(b"[Desktop Entry]\nName=\xff\xfe\n")
    (good.parent / "text.desktop").write_text("no entry at all")
    (good.parent / "dangling.desktop").symlink_to("missing")
    (good.parent / "folder.desktop").mkdir()
    os.mkfifo(good.parent / "pipe.desktop")
    assert names() == ["Gut"]


def test_linked_directories_are_searched_without_endless_recursion(
    add_application, linux_applications, tmp_path
):
    entry = add_application("app")
    store = tmp_path / "store"
    entry.parent.rename(store)
    entry.parent.symlink_to(store)
    (store / "loop").symlink_to(store)
    assert [application.id for application in installed_applications()] == ["app.desktop"]


@pytest.mark.parametrize(
    ("locale", "name"),
    [
        ("de_AT.UTF-8", "Österreichisch"),
        ("de_DE.UTF-8", "Deutsch"),
        ("sr_RS.UTF-8@latin", "Srpski"),
        ("fr_FR.UTF-8", "Default"),
        ("C", "Default"),
        ("", "Default"),
    ],
)
def test_name_uses_the_language_of_the_system(add_application, monkeypatch, locale, name):
    monkeypatch.setenv("LANG", locale)
    localized = {"Name[de]": "Deutsch", "Name[de_AT]": "Österreichisch", "Name[sr@latin]": "Srpski"}
    add_application("app", Name="Default", **localized)
    assert names() == [name]


def test_more_specific_locale_variables_take_precedence(add_application, monkeypatch):
    add_application("app", **{"Name": "Default", "Name[de]": "Deutsch", "Name[fr]": "Français"})
    monkeypatch.setenv("LANG", "de_DE")
    monkeypatch.setenv("LC_MESSAGES", "fr_FR")
    assert names() == ["Français"]
    monkeypatch.setenv("LC_ALL", "de_DE")
    assert names() == ["Deutsch"]


@pytest.mark.parametrize(
    ("command", "expected"),
    [
        ('app  --name "zwei Worte" ""', ("app", "--name", "zwei Worte", "")),
        # A backslash is escaped twice: once for the file format, once inside quotes.
        (r'app "\\$HOME \\"x\\" \\\\ \\`"', ("app", r'$HOME "x" \ `')),
        ("sh -c 'a; b'", ("sh", "-c", "a; b")),
        ("app %U", ("app",)),
        ("app %f %F %u %U %d %D %n %N %v %m end", ("app", "end")),
        ("app --file=%f", ("app", "--file=")),
        ("app 100%% %c", ("app", "100%", "Mein Name")),
        ("app %i", ("app", "--icon", "mein-icon")),
    ],
)
def test_exec_is_split_and_field_codes_are_replaced(add_application, command, expected):
    assert argv(add_application, command, Name="Mein Name", Icon="mein-icon") == expected


def test_entry_path_and_missing_icon_in_exec(add_application):
    path = add_application("app", Exec="app %i %k")
    assert launch_command("app.desktop").argv == ("app", str(path))


@pytest.mark.parametrize("command", ["app %x", "app 100%"])
def test_unknown_field_codes_make_an_entry_invalid(add_application, command):
    add_application("app", Exec=command)
    assert find_application("app.desktop") is None


def test_only_the_main_group_counts(add_application):
    path = add_application("app", Name="App", Exec="app")
    with path.open("a") as stream:
        stream.write("\n[Desktop Action new]\nName=Neu\nExec=app --new\n")
    assert names() == ["App"]
    assert launch_command("app.desktop").argv == ("app",)


def test_working_directory_comes_from_the_entry(add_application):
    add_application("app", Exec="app")
    assert launch_command("app.desktop") == LaunchCommand(("app",), None)
    add_application("app", Exec="app", Path="/opt/app")
    assert launch_command("app.desktop") == LaunchCommand(("app",), Path("/opt/app"))


def test_terminal_application_needs_a_terminal_launcher(add_application, monkeypatch, tmp_path):
    add_application("top", Name="Top", Exec="top -d 1", Terminal="true")
    monkeypatch.setenv("PATH", str(tmp_path))
    with pytest.raises(ApplicationError, match="Anwendung benötigt ein Terminal: Top.*Befehl"):
        launch_command("top.desktop")
    launcher = tmp_path / desktop_entries.TERMINAL_LAUNCHER
    launcher.touch(0o755)
    assert launch_command("top.desktop").argv == ("xdg-terminal-exec", "top", "-d", "1")


def test_default_directories_apply_without_environment(monkeypatch, home):
    monkeypatch.setattr(applications, "_platform", desktop_entries)
    monkeypatch.setenv("XDG_DATA_HOME", "")
    monkeypatch.setenv("XDG_DATA_DIRS", "relative:/other")
    path = home / ".local/share/applications/openloupe-test.desktop"
    path.parent.mkdir(parents=True)
    path.write_text("[Desktop Entry]\nType=Application\nName=Test\nExec=test\n")
    assert names() == ["Test"]
