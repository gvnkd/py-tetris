"""Shared test helpers.

Importable as `helpers` thanks to the `pythonpath` pytest ini option
(see pyproject.toml). Games are built with `highscore=0` so tests never
touch the real ~/.config high score.
"""

from py_tetris.constants import COLS, ROWS, Color
from py_tetris.game import Game
from py_tetris.pieces import BOX, Piece, rotate_cells


def make_game(piece_kind: str = "O") -> Game:
    """A fresh game whose current piece is forced to `piece_kind`."""
    g = Game(highscore=0)
    g.piece = Piece(piece_kind)
    return g


def fill_rows(g: Game, bottom_n: int, color: Color = (9, 9, 9)) -> None:
    """Fill the bottom `bottom_n` rows with `color`."""
    for row in range(ROWS - bottom_n, ROWS):
        for x in range(COLS):
            g.board[row][x] = color


def fill_top_rows(g: Game, top_n: int, color: Color = (9, 9, 9)) -> None:
    """Fill the top `top_n` rows with `color`."""
    for row in range(top_n):
        for x in range(COLS):
            g.board[row][x] = color


def setup_tspin_double(g: Game) -> None:
    """Classic T-spin double slot: T (state 2, facing down) at x=1, y=ROWS-3."""
    c = (5, 5, 5)
    for x in (0, 1, 3, 4):  # overhang above
        g.board[ROWS - 3][x] = c
    for x in (0, 4, 5, 6, 7, 8, 9):
        g.board[ROWS - 2][x] = c
    for x in (0, 1, 3, 4, 5, 6, 7, 8, 9):
        g.board[ROWS - 1][x] = c
    p = Piece("T")
    p.cells = rotate_cells(rotate_cells(p.cells, 1, BOX["T"]), 1, BOX["T"])
    p.state = 2
    p.x, p.y = 1, ROWS - 3
    g.piece = p
    g.last_action = "rotate"


def setup_tetris(g: Game, gap: tuple[int, ...] = (3, 4, 5, 6)) -> None:
    """Four rows ready for a TETRIS: the I piece completes the bottom row."""
    c = (5, 5, 5)
    for row in (ROWS - 4, ROWS - 3, ROWS - 2):
        for x in range(COLS):
            g.board[row][x] = c
    for x in range(COLS):
        if x not in gap:
            g.board[ROWS - 1][x] = c
    p = Piece("I")
    p.x, p.y = min(gap), ROWS - 2
    g.piece = p
    g.last_action = "drop"
