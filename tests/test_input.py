"""DAS/ARR key-repeat timing."""

from py_tetris.constants import ARR_INTERVAL, DAS_DELAY
from py_tetris.input import AutoRepeat


def test_auto_repeat_no_steps_before_das() -> None:
    ar = AutoRepeat()
    ar.press()
    assert ar.tick(DAS_DELAY * 1000 - 1) == 0  # just under DAS: nothing yet


def test_auto_repeat_das_then_arr() -> None:
    ar = AutoRepeat()
    ar.press()
    assert ar.tick(int(DAS_DELAY * 1000)) == 1  # first repeat at DAS
    assert ar.tick(int(ARR_INTERVAL * 1000) - 1) == 0
    assert ar.tick(1) == 1  # next repeat at ARR
    assert ar.tick(int(ARR_INTERVAL * 1000)) == 1


def test_auto_repeat_release_stops() -> None:
    ar = AutoRepeat()
    ar.press()
    ar.tick(1000)
    ar.release()
    assert ar.tick(1000) == 0


def test_auto_repeat_press_restarts_das() -> None:
    ar = AutoRepeat()
    ar.press()
    ar.tick(1000)
    ar.press()  # re-press: DAS window restarts
    assert ar.tick(DAS_DELAY * 1000 - 1) == 0


def test_auto_repeat_catches_up_on_large_dt() -> None:
    ar = AutoRepeat()
    ar.press()
    total_ms = 1000
    steps = ar.tick(total_ms)
    expected = 1 + int((total_ms / 1000 - DAS_DELAY) // ARR_INTERVAL)
    assert steps == expected
