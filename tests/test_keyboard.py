import pytest
from PySide6.QtTest import QTest

from openloupe import keyboard as keyboard_module
from openloupe.keyboard import Access, Keyboard
from openloupe.keyboard_types import KeyboardError, KeyboardUnsupported


@pytest.fixture
def keyboard(app):
    keyboard = Keyboard()
    yield keyboard
    keyboard.shutdown()


@pytest.fixture
def results(keyboard):
    results = []
    keyboard.finished.connect(lambda *result: results.append(result))
    return results


@pytest.fixture
def grant_access(keyboard, wait_until):
    def grant():
        keyboard.request_access()
        wait_until(lambda: keyboard.access is Access.GRANTED)

    return grant


def test_nothing_is_requested_without_need(keyboard, keyboard_backend):
    keyboard.release(0)
    keyboard.shutdown()
    assert keyboard.access is Access.MISSING
    assert keyboard_backend.opened == 0


def test_access_is_requested_once_until_it_is_answered(keyboard, keyboard_backend, wait_until):
    keyboard_backend.answered.clear()
    keyboard.request_access()
    keyboard.request_access()
    assert keyboard.access is Access.REQUESTING
    keyboard_backend.answered.set()
    wait_until(lambda: keyboard.access is Access.GRANTED)
    keyboard.request_access()
    keyboard.shutdown()
    assert keyboard_backend.opened == 1


def test_shutdown_leaves_no_tapped_key_pressed(keyboard, keyboard_backend, grant_access):
    grant_access()
    keyboard.tap(3, ("MetaLeft", "KeyL"))
    keyboard.tap(4, ("KeyA",))
    keyboard.shutdown()
    # Pending taps may be dropped, but never half executed.
    presses = [key for key, pressed in keyboard_backend.sent if pressed]
    releases = [key for key, pressed in keyboard_backend.sent if not pressed]
    assert sorted(presses) == sorted(releases)


def test_finished_taps_report_success_in_order(
    keyboard, keyboard_backend, results, grant_access, wait_until
):
    grant_access()
    keyboard.tap(3, ("MetaLeft", "KeyL"))
    keyboard.tap(4, ("KeyA",))
    wait_until(lambda: len(results) == 2)
    assert results == [(3, ""), (4, "")]
    assert keyboard_backend.sent == [
        ("MetaLeft", True),
        ("KeyL", True),
        ("KeyL", False),
        ("MetaLeft", False),
        ("KeyA", True),
        ("KeyA", False),
    ]


def test_press_holds_until_release(keyboard, keyboard_backend, results, grant_access, wait_until):
    grant_access()
    keyboard.press(0, ("AltRight",))
    wait_until(lambda: results == [(0, "")])
    assert keyboard_backend.sent == [("AltRight", True)]
    keyboard.release(0)
    wait_until(lambda: keyboard_backend.sent[1:] == [("AltRight", False)])


def test_shutdown_releases_held_keys_and_closes(
    keyboard, keyboard_backend, results, grant_access, wait_until
):
    grant_access()
    keyboard.press(0, ("ShiftLeft",))
    keyboard.press(1, ("ShiftLeft", "KeyA"))
    wait_until(lambda: len(results) == 2)
    keyboard.shutdown()
    assert sorted(keyboard_backend.sent[2:]) == [("KeyA", False), ("ShiftLeft", False)]
    assert keyboard_backend.closed == 1


def test_shutdown_does_not_wait_for_an_unanswered_dialog(keyboard, keyboard_backend):
    keyboard_backend.answered.clear()
    keyboard.request_access()
    keyboard.shutdown()
    assert keyboard_backend.closed


def test_failed_key_is_reported_and_access_stays(
    keyboard, keyboard_backend, results, grant_access, wait_until
):
    grant_access()
    keyboard_backend.failing_keys = {"KeyA"}
    keyboard.tap(2, ("KeyA",))
    wait_until(lambda: results == [(2, "KeyA fehlgeschlagen")])
    assert keyboard.access is Access.GRANTED


def test_keys_without_access_fail_at_once(keyboard, keyboard_backend, results):
    keyboard.tap(2, ("KeyA",))
    assert results == [(2, keyboard.access_message)]
    assert keyboard_backend.sent == []


def test_refused_access_can_be_requested_again(keyboard, keyboard_backend, wait_until):
    keyboard_backend.open_error = KeyboardError("Abgelehnt")
    keyboard.request_access()
    wait_until(lambda: keyboard.access is Access.MISSING)
    assert keyboard.access_message == "Abgelehnt"
    keyboard_backend.open_error = None
    keyboard.request_access()
    wait_until(lambda: keyboard.access is Access.GRANTED)


def test_ended_access_forgets_held_keys(
    keyboard, keyboard_backend, results, grant_access, wait_until
):
    grant_access()
    keyboard.press(0, ("ShiftLeft",))
    wait_until(lambda: len(results) == 1)
    keyboard_backend.lost = True
    wait_until(lambda: keyboard.access is Access.MISSING)
    assert keyboard.access_message == "Freigabe beendet"
    grant_access()
    keyboard.press(1, ("ShiftLeft",))
    wait_until(lambda: len(results) == 2)
    assert keyboard_backend.sent == [("ShiftLeft", True), ("ShiftLeft", True)]


def test_unsupported_environment_is_reported(keyboard, keyboard_backend, wait_until):
    keyboard_backend.open_error = KeyboardUnsupported()
    keyboard.request_access()
    wait_until(lambda: keyboard.access is Access.UNSUPPORTED)
    assert "nicht unterstützt" in keyboard.access_message


def test_platform_without_backend_is_unsupported(keyboard, monkeypatch):
    monkeypatch.setattr(keyboard_module, "_backend_type", None)
    keyboard.request_access()
    assert keyboard.access is Access.UNSUPPORTED


def test_restoring_never_asks_where_the_platform_can_check(keyboard, keyboard_backend, wait_until):
    keyboard.restore_access()
    wait_until(lambda: keyboard.access is Access.GRANTED)
    assert (keyboard_backend.opened, keyboard_backend.asked) == (1, 0)


def test_missing_access_is_not_checked_again_without_a_recheck_interval(
    keyboard, keyboard_backend, wait_until
):
    keyboard_backend.open_error = KeyboardError("Fehlt")
    keyboard.restore_access()
    wait_until(lambda: keyboard.access is Access.MISSING)
    keyboard_backend.open_error = None
    QTest.qWait(300)
    assert keyboard.access is Access.MISSING
    assert keyboard_backend.opened == 1
