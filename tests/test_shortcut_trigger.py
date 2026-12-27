import pytest
from PySide6.QtTest import QTest

from openloupe import shortcut_trigger
from openloupe.action_controller import ActionController
from openloupe.actions import NoAction, ProgramAction, ShortcutAction
from openloupe.config import DEFAULT_ACTIONS
from openloupe.keyboard import Access
from openloupe.keyboard_types import KeyboardError, KeyboardUnsupported

LOCK = ShortcutAction(("MetaLeft", "KeyL"))
TYPE_A = ShortcutAction(("KeyA",))
TAPPED_A = [("KeyA", True), ("KeyA", False)]


@pytest.fixture
def controller(app, monkeypatch):
    monkeypatch.setattr(shortcut_trigger, "COUNTDOWN_STEP_MS", 40)
    controller = ActionController(DEFAULT_ACTIONS, vibration=True)
    yield controller
    controller.shutdown()


@pytest.fixture
def assign(controller, wait_until):
    """Assign a shortcut and wait until it can be triggered."""

    def assign(index, action):
        controller.set_action(index, action)
        wait_until(lambda: controller.keyboard.access is Access.GRANTED)

    return assign


@pytest.fixture
def statuses(controller):
    recorded = []
    controller.status_changed.connect(lambda index: recorded.append(controller.status(index)))
    return recorded


def test_each_touch_taps_the_shortcut_once(controller, assign, keyboard_backend, wait_until):
    vibrations = []
    controller.vibration_requested.connect(lambda: vibrations.append(True))
    assign(2, LOCK)
    controller.touch(2)
    assert controller.highlighted(2)
    wait_until(lambda: controller.status(2) == "Ausgelöst")
    tapped = [("MetaLeft", True), ("KeyL", True), ("KeyL", False), ("MetaLeft", False)]
    assert keyboard_backend.sent == tapped
    controller.touch(2)
    wait_until(lambda: keyboard_backend.sent == tapped * 2)
    assert len(vibrations) == 2


def test_incomplete_shortcut_does_nothing(controller, assign, keyboard_backend):
    assign(2, ShortcutAction())
    controller.touch(2)
    controller.execute(2)
    assert not controller.highlighted(2)
    assert controller.status(2) == ""
    assert keyboard_backend.sent == []


def test_access_is_requested_when_assigning_and_not_when_touching(
    controller, assign, keyboard_backend, wait_until
):
    controller.set_action(0, ProgramAction())
    controller.start()
    assert controller.keyboard.access is Access.MISSING
    assert keyboard_backend.opened == 0
    keyboard_backend.open_error = KeyboardError("Abgelehnt")
    controller.set_action(0, ShortcutAction())
    wait_until(lambda: controller.keyboard.access_message == "Abgelehnt")
    controller.set_action(0, TYPE_A)
    controller.touch(0)
    assert controller.display_error(0)
    assert controller.status(0) == "Fehler: Abgelehnt"
    controller.execute(0)
    assert keyboard_backend.opened == 1
    keyboard_backend.open_error = None
    controller.keyboard.request_access()
    wait_until(lambda: controller.keyboard.access is Access.GRANTED)
    controller.touch(0)
    wait_until(lambda: controller.status(0) == "Ausgelöst")
    assert not controller.display_error(0)


def test_start_requests_access_for_existing_shortcuts(app, keyboard_backend, wait_until):
    controller = ActionController((TYPE_A, *DEFAULT_ACTIONS[1:]), vibration=True)
    assert keyboard_backend.opened == 0
    controller.start()
    wait_until(lambda: controller.keyboard.access is Access.GRANTED)
    controller.shutdown()


def test_unsupported_environment_fails_only_shortcuts(
    controller, keyboard_backend, make_script, wait_until
):
    keyboard_backend.open_error = KeyboardUnsupported()
    controller.set_action(0, TYPE_A)
    controller.set_action(1, ProgramAction(command=str(make_script("pass"))))
    wait_until(lambda: controller.keyboard.access is Access.UNSUPPORTED)
    controller.touch(0)
    assert "nicht unterstützt" in controller.status(0)
    controller.touch(1)
    wait_until(lambda: controller.status(1) == "Gestartet")


def test_failing_key_shows_an_error(controller, assign, keyboard_backend, wait_until):
    assign(0, TYPE_A)
    keyboard_backend.failing_keys = {"KeyA"}
    controller.touch(0)
    wait_until(lambda: controller.display_error(0))
    assert controller.status(0) == "Fehler: KeyA fehlgeschlagen"


def test_test_run_counts_down_first(controller, assign, statuses, keyboard_backend, wait_until):
    assign(0, TYPE_A)
    controller.execute(0)
    controller.execute(0)
    assert keyboard_backend.sent == []
    wait_until(lambda: controller.status(0) == "Ausgelöst")
    assert statuses == [
        "Löst in 3 s aus …",
        "Löst in 2 s aus …",
        "Löst in 1 s aus …",
        "Ausgelöst",
    ]
    assert keyboard_backend.sent == TAPPED_A
    controller.execute(0)
    wait_until(lambda: keyboard_backend.sent == TAPPED_A * 2)


@pytest.mark.parametrize("replacement", [NoAction(), LOCK])
def test_changed_action_cancels_the_countdown(controller, assign, keyboard_backend, replacement):
    assign(0, TYPE_A)
    controller.execute(0)
    controller.set_action(0, replacement)
    QTest.qWait(250)
    assert keyboard_backend.sent == []
    assert controller.status(0) == ""


def test_shutdown_cancels_the_countdown(controller, assign, keyboard_backend):
    assign(0, TYPE_A)
    controller.execute(0)
    controller.shutdown()
    QTest.qWait(250)
    assert keyboard_backend.sent == []
    assert keyboard_backend.closed == 1


def test_result_of_a_replaced_shortcut_is_discarded(
    controller, assign, statuses, keyboard_backend, wait_until
):
    assign(0, TYPE_A)
    controller.touch(0)
    controller.set_action(0, LOCK)
    wait_until(lambda: keyboard_backend.sent == TAPPED_A)
    QTest.qWait(50)
    assert statuses == []
    controller.touch(0)
    wait_until(lambda: statuses == ["Ausgelöst"])
