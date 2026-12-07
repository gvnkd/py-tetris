"""Scoring: T-spins, back-to-back, combos, line-clear mechanics, levels."""

import pytest

from helpers import fill_rows, make_game, setup_tetris, setup_tspin_double
from py_tetris.constants import COLS, ROWS, SCORE_TABLE
from py_tetris.game import Game
from py_tetris.pieces import BOX, Piece, rotate_cells

# --- T-spins, back-to-back, combos ------------------------------------------------


def test_tspin_full_double() -> None:
    g = Game(highscore=0)
    setup_tspin_double(g)
    assert g.lock() == 2
    assert g.last_tspin == "full"
    assert g.score == 1200  # T-spin double, level 1
    assert g.combo == 1
    assert g.b2b_active


def test_tspin_mini_single() -> None:
    g = Game(highscore=0)
    c = (5, 5, 5)
    g.board[ROWS - 3][1] = c  # only ONE front corner (state 0 faces up)
    for x in (0, 4, 5, 6, 7, 8, 9):
        g.board[ROWS - 2][x] = c
    for x in (0, 1, 3, 4, 5, 6, 7, 8, 9):
        g.board[ROWS - 1][x] = c
    g.piece = Piece("T")  # state 0 at x=3, y=ROWS-3
    g.piece.x, g.piece.y = 1, ROWS - 3
    g.last_action = "rotate"
    assert g.lock() == 1
    assert g.last_tspin == "mini"
    assert g.score == 200
    assert not g.b2b_active  # mini single is not "difficult"


def test_tspin_requires_rotation() -> None:
    g = Game(highscore=0)
    setup_tspin_double(g)
    g.last_action = "move"  # slid in, not rotated in
    assert g.lock() == 2
    assert g.last_tspin == ""
    assert g.score == 300  # plain double


def test_tspin_zero_clear_scores() -> None:
    g = Game(highscore=0)
    c = (5, 5, 5)
    for x in (0, 1, 3, 4):
        g.board[ROWS - 3][x] = c
    for x in (0, 4):
        g.board[ROWS - 2][x] = c
        g.board[ROWS - 1][x] = c
    for x in (1, 3):
        g.board[ROWS - 1][x] = c
    p = Piece("T")
    p.cells = rotate_cells(rotate_cells(p.cells, 1, BOX["T"]), 1, BOX["T"])
    p.state = 2
    p.x, p.y = 1, ROWS - 3
    g.piece = p
    g.last_action = "rotate"
    assert g.lock() == 0
    assert g.last_tspin == "full"
    assert g.score == 400
    assert g.combo == 0  # no lines: combo neither advances nor resets


def test_back_to_back_bonus() -> None:
    g = Game(highscore=0)
    setup_tetris(g)
    g.lock()
    assert g.score == 800  # TETRIS, no b2b yet
    assert g.b2b_active
    setup_tspin_double(g)
    g.lock()
    # T-spin double x1.5 + combo (2nd consecutive clear) x50
    assert g.score == 800 + int(1200 * 1.5) + 50


def test_back_to_back_broken_by_normal_clear() -> None:
    g = Game(highscore=0)
    setup_tetris(g)
    g.lock()  # 800, b2b active
    c = (5, 5, 5)
    for x in range(COLS):
        if x not in (0, 1, 2, 3):
            g.board[ROWS - 1][x] = c
    p = Piece("I")
    p.x, p.y = 0, ROWS - 2
    g.piece = p
    g.last_action = "drop"
    g.lock()  # plain single: 100, breaks b2b; combo +50
    assert g.score == 800 + 100 + 50
    assert not g.b2b_active
    setup_tetris(g)
    g.lock()  # TETRIS again: 800 (no multiplier), combo +100
    assert g.score == 800 + 100 + 50 + 800 + 100


def test_combo_counts_consecutive_clears() -> None:
    g = Game(highscore=0)
    c = (5, 5, 5)
    for gap in ((0, 1, 2, 3), (5, 6, 7, 8)):
        for x in range(COLS):
            if x not in gap:
                g.board[ROWS - 1][x] = c
        p = Piece("I")
        p.x, p.y = min(gap), ROWS - 2
        g.piece = p
        g.last_action = "drop"
        g.lock()
    assert g.combo == 2
    # a lock without clears resets the combo
    g.piece = Piece("O")
    g.last_action = "drop"
    g.lock()
    assert g.combo == 0


# --- line clears, scoring, levels --------------------------------------------------


@pytest.mark.parametrize("n", [1, 2, 3, 4])
def test_clear_lines_mechanics(n: int) -> None:
    g = make_game()
    g.level = 1
    fill_rows(g, n)
    g._clear_lines()
    assert g.lines == n
    assert all(c is None for c in g.board[ROWS - 1])


@pytest.mark.parametrize("n", [1, 2, 3, 4])
def test_score_clear_by_table(n: int) -> None:
    g = make_game()
    g.level = 1
    score0 = g.score
    g._score_clear(n, "")
    assert g.score - score0 == SCORE_TABLE[n]


def test_clear_lines_shifts_rows_down() -> None:
    g = make_game()
    marker = (1, 2, 3)
    g.board[ROWS - 2][0] = marker
    fill_rows(g, 1, color=(9, 9, 9))
    g._clear_lines()
    assert g.board[ROWS - 1][0] == marker
    assert g.lines == 1


def test_uncleared_rows_are_untouched() -> None:
    g = make_game()
    fill_rows(g, 3)
    g.board[ROWS - 5][2] = (1, 2, 3)
    g._clear_lines()
    assert g.board[ROWS - 2][2] == (1, 2, 3)  # fell exactly 3 rows


def test_level_up_after_ten_lines() -> None:
    g = make_game()
    g.lines = 9
    g.level = 1
    fill_rows(g, 1)
    g._clear_lines()
    assert g.lines == 10
    assert g.level == 2


def test_score_clear_uses_level_set_by_clear() -> None:
    g = make_game()
    g.lines = 9
    g.level = 1
    fill_rows(g, 1)
    g._clear_lines()  # lines 9 -> 10, level 1 -> 2
    assert g.level == 2
    score0 = g.score
    g._score_clear(1, "")  # lock() scores after the level update
    assert g.score - score0 == SCORE_TABLE[1] * 2


def test_drop_delay_decreases_with_level() -> None:
    g = make_game()
    d1 = g.drop_delay
    g.level = 10
    assert g.drop_delay < d1
    g.level = 10_000
    assert g.drop_delay == pytest.approx(0.08)
