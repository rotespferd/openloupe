"""Shortcuts that are held for as long as a button is touched."""

from types import SimpleNamespace

import pytest
from PySide6.QtTest import QTest

from openloupe import action_controller, shortcut_trigger
from openloupe.action_controller import ActionController
from openloupe.actions import NoAction, ShortcutAction
from openloupe.config import DEFAULT_ACTIONS
from openloupe.keyboard import Access

SHIFT_A = ShortcutAction(("ShiftLeft", "KeyA"), "hold")
SHIFT_B = ShortcutAction(("ShiftLeft", "KeyB"), "hold")
PRESSED = [("ShiftLeft", True), ("KeyA", True)]
RELEASED = [("KeyA", False), ("ShiftLeft", False)]


@pytest.fixture
def controller(app, monkeypatch, wait_until):
    """The buttons 0 and 1 hold shortcuts with a common modifier."""
    monkeypatch.setattr(action_controller, "HIGHLIGHT_MS", 50)
    monkeypatch.setattr(shortcut_trigger, "COUNTDOWN_STEP_MS", 20)
    monkeypatch.setattr(shortcut_trigger, "TEST_HOLD_MS", 200)
    controller = ActionController((SHIFT_A, SHIFT_B, *DEFAULT_ACTIONS[2:]), vibration=True)
    controller.start()
    wait_until(lambda: controller.keyboard.access is Access.GRANTED)
    yield controller
    controller.shutdown()


@pytest.fixture
def feedback(controller):
    """Record whether button 0 is lit whenever its display changes, and count vibrations."""
    recorded = SimpleNamespace(lit=[], vibrations=0)

    def vibrate():
        recorded.vibrations += 1

    controller.display_changed.connect(lambda index: recorded.lit.append(controller.highlighted(0)))
    controller.vibration_requested.connect(vibrate)
    return recorded


@pytest.fixture
def hold(controller, keyboard_backend, wait_until):
    """Touch button 0 and wait until its keys are pressed."""

    def hold():
        controller.touch(0)
        wait_until(lambda: keyboard_backend.sent == PRESSED)

    return hold


def test_keys_stay_pressed_and_the_button_lit_until_the_release(
    controller, feedback, hold, keyboard_backend, wait_until
):
    hold()
    QTest.qWait(150)
    assert keyboard_backend.sent == PRESSED
    assert controller.status(0) == "Ausgelöst"
    assert feedback.lit == [True]
    controller.release(0)
    assert feedback.lit == [True, False]
    wait_until(lambda: keyboard_backend.sent == PRESSED + RELEASED)
    assert feedback.vibrations == 1


def test_short_touch_is_lit_for_the_usual_time(controller, feedback, keyboard_backend, wait_until):
    controller.touch(0)
    controller.release(0)
    assert controller.highlighted(0)
    wait_until(lambda: keyboard_backend.sent == PRESSED + RELEASED)
    wait_until(lambda: feedback.lit == [True, False])


def test_disabled_vibration_only_lights_up(controller, feedback, hold):
    controller.vibration = False
    hold()
    assert controller.highlighted(0)
    assert feedback.vibrations == 0


def test_second_finger_on_a_held_button_changes_nothing(
    controller, feedback, hold, keyboard_backend
):
    hold()
    controller.touch(0)
    QTest.qWait(50)
    assert keyboard_backend.sent == PRESSED
    assert feedback.vibrations == 1


def test_common_modifier_is_released_with_the_last_button(
    controller, hold, keyboard_backend, wait_until
):
    hold()
    controller.touch(1)
    controller.release(0)
    wait_until(lambda: keyboard_backend.sent[2:] == [("KeyB", True), ("KeyA", False)])
    controller.release(1)
    wait_until(lambda: keyboard_backend.sent[4:] == [("KeyB", False), ("ShiftLeft", False)])


@pytest.mark.parametrize("replacement", [NoAction(), SHIFT_B, ShortcutAction(SHIFT_A.keys, "once")])
def test_changed_action_releases_the_keys(
    controller, hold, keyboard_backend, wait_until, replacement
):
    hold()
    controller.set_action(0, replacement)
    wait_until(lambda: keyboard_backend.sent == PRESSED + RELEASED)
    wait_until(lambda: not controller.highlighted(0))
    controller.release(0)  # The finger is lifted only now.
    QTest.qWait(50)
    assert keyboard_backend.sent == PRESSED + RELEASED


def test_shutdown_returns_after_releasing_the_keys(controller, feedback, hold, keyboard_backend):
    hold()
    controller.shutdown()
    assert keyboard_backend.sent == PRESSED + RELEASED
    assert not controller.highlighted(0)
    controller.release(0)  # Reported by the worker, which stops afterwards.


def test_failed_press_replaces_the_light_with_the_error(
    controller, keyboard_backend, monkeypatch, wait_until
):
    keyboard_backend.failing_keys = {"KeyA"}
    controller.touch(0)
    wait_until(lambda: controller.display_error(0))
    assert not controller.highlighted(0)
    assert controller.status(0) == "Fehler: KeyA fehlgeschlagen"
    assert keyboard_backend.sent == [("ShiftLeft", True), ("ShiftLeft", False)]


def test_missing_access_is_an_error_at_once(app, keyboard_backend):
    controller = ActionController((SHIFT_A, *DEFAULT_ACTIONS[1:]), vibration=True)
    controller.touch(0)
    assert controller.display_error(0)
    assert not controller.highlighted(0)
    controller.shutdown()


def test_ended_access_ends_the_light(controller, hold, keyboard_backend, wait_until):
    hold()
    keyboard_backend.lost = True
    wait_until(lambda: not controller.highlighted(0))
    assert controller.keyboard.access is Access.MISSING


def test_test_run_holds_for_a_while_without_lighting_up(
    controller, feedback, keyboard_backend, wait_until
):
    controller.execute(0)
    assert controller.status(0) == "Löst in 3 s aus …"
    wait_until(lambda: keyboard_backend.sent == PRESSED)
    controller.execute(0)  # Does not start another countdown.
    QTest.qWait(80)
    assert keyboard_backend.sent == PRESSED
    wait_until(lambda: keyboard_backend.sent == PRESSED + RELEASED)
    assert controller.status(0) == "Ausgelöst"
    assert feedback.lit == []


def test_release_on_the_device_does_not_end_a_test_run(controller, keyboard_backend, wait_until):
    controller.execute(0)
    wait_until(lambda: keyboard_backend.sent == PRESSED)
    controller.touch(0)
    controller.release(0)
    QTest.qWait(50)
    assert keyboard_backend.sent == PRESSED
    wait_until(lambda: keyboard_backend.sent == PRESSED + RELEASED)


def test_end_of_a_test_run_does_not_release_a_touched_button(
    controller, keyboard_backend, wait_until
):
    controller.execute(0)
    wait_until(lambda: keyboard_backend.sent == PRESSED)
    controller.touch(0)
    QTest.qWait(300)
    assert keyboard_backend.sent == PRESSED
    controller.release(0)
    wait_until(lambda: keyboard_backend.sent == PRESSED + RELEASED)


def test_changed_action_ends_a_test_run(controller, keyboard_backend, monkeypatch, wait_until):
    monkeypatch.setattr(shortcut_trigger, "TEST_HOLD_MS", 60_000)
    controller.execute(0)
    wait_until(lambda: keyboard_backend.sent == PRESSED)
    controller.set_action(0, NoAction())
    wait_until(lambda: keyboard_backend.sent == PRESSED + RELEASED)
