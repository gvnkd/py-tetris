"""High score persistence (XDG), best-score tracking and failure paths."""

import os
from pathlib import Path

import pytest

from py_tetris.game import Game
from py_tetris.highscore import load_highscore, save_highscore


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
    # the atomic write leaves no temp file behind
    assert not hs.with_name(f"{hs.name}.tmp").exists()


def test_highscore_survives_bad_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    hs = tmp_path / "py-tetris" / "highscore"
    hs.parent.mkdir()
    hs.write_text("garbage")
    assert Game().highscore == 0


def test_highscore_falls_back_to_home(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # no XDG_CONFIG_HOME: the ~/.config fallback kicks in
    monkeypatch.delenv("XDG_CONFIG_HOME", raising=False)
    monkeypatch.setenv("HOME", str(tmp_path))
    hs = tmp_path / ".config" / "py-tetris" / "highscore"
    hs.parent.mkdir(parents=True)
    hs.write_text("777\n")
    assert load_highscore() == 777
    save_highscore(888)
    assert hs.read_text().strip() == "888"


def test_highscore_save_swallows_oserror(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))

    def boom(*_args: object, **_kwargs: object) -> None:
        raise OSError("read-only")

    monkeypatch.setattr(os, "makedirs", boom)
    save_highscore(100)  # must not raise
    assert not (tmp_path / "py-tetris").exists()


def test_highscore_tracks_best_score() -> None:
    g = Game(highscore=100)
    g.score = 50
    g.lock()
    assert g.highscore == 100
    g.score = 200
    g.lock()
    assert g.highscore == 200


def test_save_ignores_non_positive_scores(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    save_highscore(0)
    save_highscore(-5)
    assert not (tmp_path / "py-tetris").exists()
