"""High score persistence (XDG) and best-score tracking."""

from pathlib import Path

import pytest

from py_tetris.game import Game
from py_tetris.highscore import save_highscore


def test_highscore_loaded_and_saved(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    hs = tmp_path / "py-tetris" / "highscore"
    hs.parent.mkdir()
    hs.write_text("1234\n")
    assert Game().highscore == 1234
    save_highscore(2000)
    assert hs.read_text().strip() == "2000"
    assert Game().highscore == 2000


def test_highscore_survives_bad_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    hs = tmp_path / "py-tetris" / "highscore"
    hs.parent.mkdir()
    hs.write_text("garbage")
    assert Game().highscore == 0


def test_highscore_tracks_best_score() -> None:
    g = Game(highscore=100)
    g.score = 50
    g.lock()
    assert g.highscore == 100
    g.score = 200
    g.lock()
    assert g.highscore == 200
