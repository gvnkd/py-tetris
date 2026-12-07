"""Piece geometry: rotation math and the SRS kick tables."""

from py_tetris.pieces import BOX, I_KICKS, JLSTZ_KICKS, SHAPES, rotate_cells

# --- rotation math -------------------------------------------------------------


def test_four_cw_rotations_are_identity() -> None:
    for kind, cells in SHAPES.items():
        r = frozenset(cells)
        for _ in range(4):
            r = rotate_cells(r, 1, BOX[kind])
        assert r == frozenset(cells), kind


def test_cw_then_ccw_is_identity() -> None:
    for kind, cells in SHAPES.items():
        r = rotate_cells(frozenset(cells), -1, BOX[kind])
        assert rotate_cells(r, 1, BOX[kind]) == frozenset(cells), kind


def test_rotation_changes_non_symmetric_pieces() -> None:
    for kind in ("I", "T", "S", "Z", "J", "L"):
        r = rotate_cells(frozenset(SHAPES[kind]), 1, BOX[kind])
        assert r != frozenset(SHAPES[kind]), kind


def test_rotated_cells_stay_in_box() -> None:
    for kind, cells in SHAPES.items():
        n = BOX[kind]
        for direction in (1, -1):
            for cx, cy in rotate_cells(frozenset(cells), direction, n):
                assert 0 <= cx < n and 0 <= cy < n, kind


# --- SRS kick tables -----------------------------------------------------------


def test_srs_kick_tables_match_spec() -> None:
    # canonical SRS values in board coordinates (+dy = down)
    assert JLSTZ_KICKS[(0, 1)] == ((0, 0), (-1, 0), (-1, -1), (0, 2), (-1, 2))
    assert JLSTZ_KICKS[(3, 0)] == ((0, 0), (-1, 0), (-1, 1), (0, -2), (-1, -2))
    assert I_KICKS[(0, 1)] == ((0, 0), (-2, 0), (1, 0), (-2, 1), (1, -2))
    assert I_KICKS[(1, 0)] == ((0, 0), (2, 0), (-1, 0), (2, -1), (-1, 2))


def test_srs_tables_are_inverse_consistent() -> None:
    for table in (JLSTZ_KICKS, I_KICKS):
        for (a, b), kicks in table.items():
            assert kicks[0] == (0, 0)
            back = table[(b, a)]
            assert back[0] == (0, 0)
            assert set(kicks[1:]) == {(-dx, -dy) for (dx, dy) in back[1:]}
