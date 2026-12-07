"""Core gameplay: bag randomizer, movement, SRS kicks, drops, lock delay,
hold, game modes, gravity, game over and reset.

White-box tests: `make_game()` and the explicit piece assignments below
guarantee an active piece, so `union-attr` on `game.piece` is intentionally
not tracked here.
"""

# mypy: disable-error-code="union-attr"

import random

import pytest

from helpers import fill_rows, fill_top_rows, make_game
from py_tetris.constants import (
    CLEAR_FLASH_DURATION,
    COLS,
    LOCK_DELAY,
    MAX_LOCK_RESETS,
    ROWS,
    SPRINT_TARGET,
)
from py_tetris.game import Game
from py_tetris.pieces import BOX, COLORS, SHAPES, Piece, rotate_cells

# --- bag randomizer -------------------------------------------------------------


def test_first_bag_is_a_permutation() -> None:
    g = Game(highscore=0)
    g.bag = []
    first7 = [g._draw_kind() for _ in range(7)]
    assert sorted(first7) == sorted(SHAPES)


def test_bag_fairness_over_many_draws() -> None:
    g = Game(highscore=0)
    g.bag = []
    counts: dict[str, int] = {}
    for _ in range(700):
        k = g._draw_kind()
        counts[k] = counts.get(k, 0) + 1
    assert set(counts) == set(SHAPES)
    assert all(v == 100 for v in counts.values())


# --- movement bounds ------------------------------------------------------------


def test_cannot_pass_left_or_right_wall() -> None:
    g = make_game("O")
    g.piece.x = 0
    assert not g.move(-1, 0)
    assert g.piece.x == 0
    g.piece.x = COLS - 2
    assert not g.move(1, 0)
    assert g.piece.x == COLS - 2


def test_cannot_pass_floor() -> None:
    g = make_game("O")
    g.piece.y = ROWS - 2
    assert not g.move(0, 1)
    assert g.piece.y == ROWS - 2


def test_move_succeeds_inside_board() -> None:
    g = make_game("O")
    x0, y0 = g.piece.x, g.piece.y
    assert g.move(-1, 0)
    assert g.piece.x == x0 - 1
    assert g.move(0, 1)
    assert g.piece.y == y0 + 1


# --- wall kicks -----------------------------------------------------------------


def test_kick_when_rotating_at_floor() -> None:
    g = make_game("T")
    g.piece.y = ROWS - 2
    assert g.rotate(1)
    # base rotation reaches row ROWS; SRS kick (0, 2) pulls it up one
    assert g.piece.state == 1
    assert g.piece.y == ROWS - 3
    assert g.piece.cells == frozenset({(2, 1), (1, 0), (1, 1), (1, 2)})


def test_i_floor_rotation_uses_srs_kick() -> None:
    g = make_game("I")
    g.piece.x = 3
    g.piece.y = ROWS - 2  # horizontal I on the bottom row
    assert g.rotate(1)
    # vertical I sticks out of the floor; SRS I kick (1, -2) lifts and shifts it
    assert g.piece.state == 1
    assert g.piece.x == 4
    assert g.piece.y == ROWS - 4
    assert not g.collides(g.piece.cells, g.piece.x, g.piece.y)


def test_kick_when_rotating_at_left_wall() -> None:
    g = make_game("I")
    g.piece.cells = rotate_cells(g.piece.cells, -1, BOX["I"])  # vertical I, box col 1
    g.piece.state = 3
    g.piece.x = -1  # vertical column sits on board col 0
    assert not g.collides(g.piece.cells, g.piece.x, g.piece.y)
    assert g.rotate(1)
    # horizontal I would span board cols -1..2; SRS I kick (1, 0) slides it in
    assert g.piece.state == 0
    assert g.piece.x == 0
    assert not g.collides(g.piece.cells, g.piece.x, g.piece.y)


def test_impossible_rotation_leaves_piece_unchanged() -> None:
    g = make_game("I")
    g.piece.x = 0
    g.piece.y = ROWS - 2  # horizontal I on the bottom row
    for x in range(COLS):
        g.board[ROWS - 3][x] = (5, 5, 5)
    cells0, x0, y0, state0 = g.piece.cells, g.piece.x, g.piece.y, g.piece.state
    assert g.rotate(1) is False  # all five SRS kicks collide
    assert (g.piece.cells, g.piece.x, g.piece.y, g.piece.state) == (
        cells0,
        x0,
        y0,
        state0,
    )


def test_o_rotation_never_kicks() -> None:
    g = make_game("O")
    cells0 = g.piece.cells
    assert g.rotate(1)
    assert g.piece.cells == cells0
    assert g.piece.state == 0


def test_rotation_state_tracks_srs() -> None:
    g = make_game("T")
    states = [g.piece.state]
    for _ in range(4):
        assert g.rotate(1)
        states.append(g.piece.state)
    assert states == [0, 1, 2, 3, 0]


def test_rotation_never_leaves_board() -> None:
    rng = random.Random(1)
    for _ in range(200):
        g = Game(highscore=0, rng=rng)
        p = g.piece
        assert p is not None
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                p.x = (COLS - BOX[p.kind]) // 2 + dx
                p.y = ROWS - 3 + dy
                if g.collides(p.cells, p.x, p.y):
                    continue
                g.rotate(1)
                for cx, cy in p.cells:
                    bx, by = p.x + cx, p.y + cy
                    assert 0 <= bx < COLS, (p.kind, p.x, p.y)
                    assert by < ROWS


# --- drops ----------------------------------------------------------------------


def test_drop_distance_is_rest_position() -> None:
    g = Game(highscore=0, rng=random.Random(7))
    for _ in range(3):
        p = g.piece
        assert p is not None
        d = g.drop_distance()
        assert not g.collides(p.cells, p.x, p.y + d)
        assert g.collides(p.cells, p.x, p.y + d + 1)
        g.hard_drop()


def test_hard_drop_locks_piece_and_scores() -> None:
    g = make_game("O")
    d = g.drop_distance()
    assert d == ROWS - 2
    score0 = g.score
    g.hard_drop()
    assert g.score - score0 == 2 * d
    color = COLORS["O"]
    assert sum(c == color for row in g.board for c in row) == 4
    assert all(c is None or c != color for row in g.board[: ROWS - 2] for c in row)


def test_soft_drop_moves_one_and_scores() -> None:
    g = make_game("O")
    y0 = g.piece.y
    g.soft_drop()
    assert g.piece.y == y0 + 1
    assert g.score == 1


def test_soft_drop_locks_on_floor() -> None:
    g = make_game("O")
    g.next_kind = "I"
    g.piece.y = ROWS - 2
    g.soft_drop()
    assert sum(c == COLORS["O"] for row in g.board for c in row) == 4
    assert g.piece.kind == "I"


def test_spawn_uses_announced_next_piece() -> None:
    g = Game(highscore=0)
    announced = g.next_kind
    g.hard_drop()
    assert g.piece.kind == announced


# --- lock delay -----------------------------------------------------------------


def test_grounding_does_not_instantly_lock() -> None:
    g = make_game("O")
    g.piece.y = ROWS - 2
    g.update(400)  # less than LOCK_DELAY
    assert g.piece is not None
    assert g.piece.y == ROWS - 2
    assert sum(c == COLORS["O"] for row in g.board for c in row) == 0


def test_lock_delay_expires() -> None:
    g = make_game("O")
    g.piece.y = ROWS - 2
    g.update(int(LOCK_DELAY * 1000) + 1)
    assert sum(c == COLORS["O"] for row in g.board for c in row) == 4


def test_lock_delay_resets_on_move() -> None:
    g = make_game("O")
    g.piece.y = ROWS - 2
    g.update(300)
    assert g.lock_timer == pytest.approx(0.3)
    assert g.move(1, 0)
    assert g.lock_timer == 0
    g.update(400)  # 0.4 < LOCK_DELAY after the reset
    assert sum(c == COLORS["O"] for row in g.board for c in row) == 0


def test_lock_delay_resets_on_rotate() -> None:
    g = make_game("T")
    g.piece.y = ROWS - 2
    g.update(300)
    assert g.rotate(1)
    assert g.lock_timer == 0


def test_lock_resets_are_capped() -> None:
    g = make_game("O")
    g.piece.y = ROWS - 2
    for i in range(MAX_LOCK_RESETS + 5):
        if i % 2 == 0:
            g.move(1, 0)
        else:
            g.rotate(1)
        g.update(300)
        if g.piece is None or g.piece.y != ROWS - 2:
            break  # piece locked: resets ran out
    assert g.lock_resets <= MAX_LOCK_RESETS
    assert sum(c == COLORS["O"] for row in g.board for c in row) == 4


def test_lock_returns_cleared_lines() -> None:
    g = make_game("I")
    g.piece.x = 3
    g.piece.y = ROWS - 2
    for x in range(COLS):
        if not (3 <= x <= 6):
            g.board[ROWS - 1][x] = (5, 5, 5)
    assert g.lock() == 1
    assert g.lines == 1
    assert g.last_cleared == 1


def test_lock_reports_no_clear() -> None:
    g = make_game("O")
    g.lock()
    assert g.last_cleared == 0
    assert g.clear_flash == 0


def test_clear_flash_set_on_clear_and_expires() -> None:
    g = make_game("I")
    g.piece.x = 3
    g.piece.y = ROWS - 2
    for x in range(COLS):
        if not (3 <= x <= 6):
            g.board[ROWS - 1][x] = (5, 5, 5)
    assert g.lock() == 1
    assert g.clear_flash == CLEAR_FLASH_DURATION
    g.update(CLEAR_FLASH_DURATION * 1000 + 50)
    assert g.clear_flash == 0


def test_clear_flash_frozen_when_paused() -> None:
    g = make_game()
    g.clear_flash = CLEAR_FLASH_DURATION
    g.paused = True
    g.update(1000)
    assert g.clear_flash == CLEAR_FLASH_DURATION


# --- hold ------------------------------------------------------------------------


def test_hold_stores_and_swaps() -> None:
    g = make_game("T")
    g.held_kind = "S"
    g.hold()
    assert g.held_kind == "T"
    assert g.piece.kind == "S"
    assert not g.can_hold


def test_hold_first_time_spawns_next() -> None:
    g = Game(highscore=0)
    kind0 = g.piece.kind
    next0 = g.next_kind
    g.hold()
    assert g.held_kind == kind0
    assert g.piece.kind == next0
    assert not g.can_hold


def test_cannot_hold_twice() -> None:
    g = make_game("T")
    g.held_kind = "S"
    g.hold()
    piece0 = g.piece
    g.hold()
    assert g.piece is piece0
    assert g.held_kind == "T"


def test_hold_reallowed_after_soft_drop() -> None:
    g = make_game("T")
    g.held_kind = "S"
    g.move(0, 1)
    assert g.can_hold
    g.hold()
    assert g.piece.kind == "S"


# --- game modes -------------------------------------------------------------------


def test_sprint_wins_at_target_lines() -> None:
    g = Game(game_mode="sprint", highscore=0)
    g.lines = SPRINT_TARGET - 1
    c = (5, 5, 5)
    for x in range(COLS):
        if x not in (3, 4, 5, 6):
            g.board[ROWS - 1][x] = c
    p = Piece("I")
    p.x, p.y = 3, ROWS - 2
    g.piece = p
    g.lock()
    assert g.over
    assert g.won
    assert g.lines == SPRINT_TARGET


def test_sprint_level_stays_fixed() -> None:
    g = Game(game_mode="sprint", highscore=0)
    c = (5, 5, 5)
    for row in (ROWS - 5, ROWS - 4, ROWS - 3, ROWS - 2):
        for x in range(COLS):
            g.board[row][x] = c
    for x in range(COLS):
        if x not in (3, 4, 5, 6):
            g.board[ROWS - 1][x] = c
    p = Piece("I")
    p.x, p.y = 3, ROWS - 2
    g.piece = p
    g.lock()
    assert g.lines == 5
    assert g.level == 1  # no speed-up in sprint


def test_ultra_counts_down_and_ends() -> None:
    g = Game(game_mode="ultra", highscore=0)
    assert g.level == 5
    g.time_left = 0.5
    g.update(1000)
    assert g.over
    assert not g.won
    assert g.time_left == 0


def test_ultra_level_stays_fixed() -> None:
    g = Game(game_mode="ultra", highscore=0)
    g.lines = 15
    for row in (ROWS - 5, ROWS - 4, ROWS - 3, ROWS - 2):
        for x in range(COLS):
            g.board[row][x] = (5, 5, 5)
    for x in range(COLS):
        if x not in (3, 4, 5, 6):
            g.board[ROWS - 1][x] = (5, 5, 5)
    p = Piece("I")
    p.x, p.y = 3, ROWS - 2
    g.piece = p
    g.lock()
    assert g.lines == 20
    assert g.level == 5  # fixed at ultra level


def test_marathon_level_still_rises() -> None:
    g = Game(game_mode="marathon", highscore=0)
    g.lines = 9
    c = (5, 5, 5)
    for x in range(COLS):
        if x not in (3, 4, 5, 6):
            g.board[ROWS - 1][x] = c
    p = Piece("I")
    p.x, p.y = 3, ROWS - 2
    g.piece = p
    g.lock()
    assert g.lines == 10
    assert g.level == 2


# --- gravity / update -------------------------------------------------------------


def test_gravity_advances_piece() -> None:
    g = make_game("O")
    y0 = g.piece.y
    g.update(1000)  # one gravity step at level 1 (0.6s)
    assert g.piece.y == y0 + 1


def test_update_is_noop_when_paused() -> None:
    g = make_game("O")
    g.paused = True
    y0 = g.piece.y
    g.update(5000)
    assert g.piece.y == y0


def test_update_is_noop_when_over() -> None:
    g = make_game("O")
    g.over = True
    y0 = g.piece.y
    g.update(5000)
    assert g.piece.y == y0


def test_gravity_locks_piece_at_floor() -> None:
    g = make_game("O")
    g.piece.y = ROWS - 2
    g.update(2000)
    assert sum(c == COLORS["O"] for row in g.board for c in row) == 4


# --- game over / reset -------------------------------------------------------------


def test_spawn_collision_ends_game() -> None:
    g = make_game()
    fill_top_rows(g, 4)
    g.spawn()
    assert g.over


def test_full_game_reaches_game_over() -> None:
    g = Game(highscore=0, rng=random.Random(42))
    steps = 0
    while not g.over and steps < 10000:
        g.hard_drop()
        steps += 1
    assert g.over
    assert steps < 10000


def test_full_game_with_gravity_and_lock_delay() -> None:
    g = Game(highscore=0, rng=random.Random(3))
    frames = 0
    while not g.over and frames < 200:
        g.update(5000)  # five seconds of game time per frame
        frames += 1
    assert g.over
    assert frames < 200


def test_reset_clears_everything() -> None:
    g = make_game()
    g.score = 500
    g.lines = 12
    g.level = 2
    g.paused = True
    g.over = True
    fill_rows(g, 3)
    g.reset()
    assert g.score == 0
    assert g.lines == 0
    assert g.level == 1
    assert not g.paused
    assert not g.over
    assert all(c is None for row in g.board for c in row)
    assert g.piece is not None


def test_game_methods_are_safe_without_piece() -> None:
    # defensive contract: every piece-facing method tolerates piece=None
    g = Game(highscore=0)
    g.piece = None
    assert not g.move(1, 0)
    assert not g.rotate(1)
    g.hold()  # no crash
    g.soft_drop()  # the move fails -> lock is a no-op
    g.hard_drop()  # no crash
    assert g.drop_distance() == 0
    assert g.lock() == 0
    assert not g.grounded()
