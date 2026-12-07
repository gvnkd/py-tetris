"""Board evaluation and the depth-2 demo bot.

White-box tests: the helpers/assignments below guarantee an active piece,
so `union-attr` on `game.piece` is intentionally not tracked here.
"""

# mypy: disable-error-code="union-attr"

import random

from py_tetris.constants import COLS, ROWS, Color
from py_tetris.game import Bot, BotPhase, Game, evaluate_placement
from py_tetris.pieces import SHAPES, Piece

# --- placement evaluation ----------------------------------------------------------


def test_evaluate_prefers_line_clear() -> None:
    board: list[list[Color | None]] = [[None] * COLS for _ in range(ROWS)]
    for x in range(COLS):
        if x not in (2, 3, 4, 5):
            board[ROWS - 1][x] = (1, 1, 1)
    i_cells = frozenset(SHAPES["I"])
    clear = evaluate_placement(board, i_cells, 2, ROWS - 2)
    noclear = evaluate_placement(board, i_cells, 0, ROWS - 2)
    assert clear > noclear


def test_evaluate_penalizes_holes() -> None:
    board: list[list[Color | None]] = [[None] * COLS for _ in range(ROWS)]
    o = frozenset(SHAPES["O"])
    grounded = evaluate_placement(board, o, 2, ROWS - 2)
    floating = evaluate_placement(board, o, 2, ROWS - 3)
    assert grounded > floating


def test_evaluate_penalizes_height() -> None:
    board: list[list[Color | None]] = [[None] * COLS for _ in range(ROWS)]
    o = frozenset(SHAPES["O"])
    low = evaluate_placement(board, o, 2, ROWS - 2)
    high = evaluate_placement(board, o, 2, 0)
    assert low > high


def test_evaluate_height_uses_topmost_cell() -> None:
    # column 0 filled only in the bottom row: height 1 -> -2*1 - 1 (bump) = -3
    a: list[list[Color | None]] = [[None] * COLS for _ in range(ROWS)]
    a[ROWS - 1][0] = (1, 1, 1)
    assert evaluate_placement(a, frozenset(), 0, 0) == -3
    # column 0 filled rows 16-19: height must be 4 (topmost), not 1 (bottommost)
    b: list[list[Color | None]] = [[None] * COLS for _ in range(ROWS)]
    for row in range(ROWS - 4, ROWS):
        b[row][0] = (1, 1, 1)
    assert evaluate_placement(b, frozenset(), 0, 0) == -12


# --- bot ---------------------------------------------------------------------------


def test_bot_survives_long_games() -> None:
    # the depth-2 bot outlasts hundreds of pieces (depth-1 died at ~300)
    # 100ms ticks: coarse ticks (e.g. 1000ms) let gravity lock pieces
    # before the bot's plan executes, which is not how the real loop runs
    g = Game(mode="demo", highscore=0, rng=random.Random(11))
    bot = Bot()
    steps = 0
    while g.lines < 50 and steps < 5000 and not g.over:
        bot.step(g, 100)
        g.update(100)
        steps += 1
    assert g.lines >= 50
    assert steps < 5000


def test_bot_ignores_human_games() -> None:
    g = Game(mode="human", highscore=0, rng=random.Random(5))
    bot = Bot()
    piece0 = g.piece
    bot.step(g, 10000)
    assert g.piece is piece0  # untouched


def test_bot_thinks_before_acting() -> None:
    g = Game(mode="demo", highscore=0, rng=random.Random(2))
    bot = Bot()
    piece0 = g.piece
    for _ in range(5):  # 500ms < BOT_THINK_INTERVAL: no plan yet
        bot.step(g, 100)
        g.update(100)
    assert g.piece is piece0
    for _ in range(30):  # plan + animated execution finishes the drop
        bot.step(g, 100)
        g.update(100)
        if g.piece is not piece0:
            break
    assert g.piece is not piece0


def test_bot_animates_moves_step_by_step() -> None:
    # a plan with several actions takes several ticks, not one
    g = Game(mode="demo", highscore=0, rng=random.Random(2))
    bot = Bot()
    steps = 0
    while not bot.queue and steps < 60:  # wait for a non-trivial plan
        bot.step(g, 100)
        g.update(100)
        steps += 1
    assert bot.queue  # at least one rotate/move to animate
    piece = g.piece
    bot.step(g, 100)  # one tick: at most one micro-step
    assert g.piece is piece  # no instant drop
    for _ in range(30):
        bot.step(g, 100)
        g.update(100)
        if bot.phase == "pause":
            break
    assert bot.phase == "pause"  # finished with the human-like pause


def test_bot_demo_pace() -> None:
    # ~1 drop per 1.3-1.6s: a couple in 3s, not a machine gun
    g = Game(mode="demo", highscore=0, rng=random.Random(2))
    bot = Bot()
    drops = 0
    in_pause = False
    for _ in range(30):
        bot.step(g, 100)
        g.update(100)
        if bot.phase == "pause":
            if not in_pause:
                drops += 1
            in_pause = True
        else:
            in_pause = False
    assert 1 <= drops <= 3


def test_bot_uses_hold_when_beneficial() -> None:
    g = Game(highscore=0)
    c = (5, 5, 5)
    for x in range(COLS):
        if x not in (3, 4, 5, 6):
            g.board[ROWS - 1][x] = c  # bottom row waits for the I in hold
    g.piece = Piece("T")
    g.held_kind = "I"
    g.can_hold = True
    # pin the lookahead piece: an O cannot complete the row, so holding the I
    # (clears 1000) always beats dropping the T (sets up nothing)
    g.next_kind = "O"
    Bot().play(g)
    assert g.held_kind == "T"  # bot held the T to let the I finish the line
    assert g.lines == 1


class _FixedPlanBot(Bot):
    """Bot with a pinned plan, for exercising the failure paths."""

    def __init__(self, plan: tuple[bool, int, int] | None) -> None:
        super().__init__()
        self._plan = plan

    def plan_move(self, game: Game) -> tuple[bool, int, int] | None:  # noqa: ARG002
        return self._plan


def test_bot_repans_when_planned_piece_locks() -> None:
    g = Game(mode="demo", highscore=0, rng=random.Random(2))
    bot = Bot()
    for _ in range(60):  # wait for a non-trivial plan
        bot.step(g, 100)
        g.update(100)
        if bot.queue:
            break
    assert bot.queue
    g.hard_drop()  # the planned piece locks mid-animation
    piece_after = g.piece
    bot.step(g, 100)  # identity mismatch -> back to think, plan dropped
    assert bot.phase == "think"
    assert not bot.queue
    assert g.piece is piece_after


def test_bot_drops_when_animated_move_is_blocked() -> None:
    g = Game(mode="demo", highscore=0, rng=random.Random(2))
    for row in range(ROWS):
        g.board[row][COLS - 1] = (1, 1, 1)  # wall on the right edge
    g.piece = Piece("T")
    g.piece.x = COLS - 4
    bot = Bot()
    # drive the state machine into "execute" with a queued move, the way
    # _start_execute would; the wall then makes that move illegal
    bot.phase = "execute"
    bot.plan_piece = g.piece
    bot.queue = [("move", 1)]
    bot.step(g, 100)  # the move collides -> abort into a hard drop + pause
    assert not bot.queue
    phase: BotPhase = bot.phase  # step() may have moved on; re-read it
    assert phase == "pause"
    assert g.piece is not None  # a fresh piece spawned after the drop


def test_bot_play_without_piece_is_a_noop() -> None:
    g = Game(mode="demo", highscore=0, rng=random.Random(2))
    g.piece = None
    Bot().play(g)  # plan_move returns None; hard_drop is a no-op; no crash


def test_bot_play_hard_drops_when_rotation_fails() -> None:
    g = Game(mode="demo", highscore=0, rng=random.Random(2))
    g.piece = Piece("I")
    g.piece.x = 0
    g.piece.y = ROWS - 2
    for x in range(COLS):
        g.board[ROWS - 3][x] = (5, 5, 5)  # wedged: every SRS kick collides
    _FixedPlanBot((False, 1, 0)).play(g)  # plan asks for one rotation
    # the rotation fails -> immediate hard drop; the I clears the bottom row
    assert g.lines == 1


def test_bot_play_hard_drops_when_a_move_is_blocked() -> None:
    g = Game(mode="demo", highscore=0, rng=random.Random(2))
    for row in range(ROWS):
        g.board[row][COLS - 1] = (1, 1, 1)  # wall on the right edge
    g.piece = Piece("T")
    g.piece.x = COLS - 4
    # plan: no rotation, move right into the wall -> the first step fails
    _FixedPlanBot((False, 0, COLS - 2)).play(g)
    assert g.score > 0  # the aborted plan still hard-dropped the piece
