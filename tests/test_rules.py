"""Status tests. Expected values come from the rules of OXOX (oxox's docs/game-rules.md)."""

from oxox import Result

from ox_zero_tui.rules import Status, status


def test_the_empty_board_has_x_to_move_and_every_cell_legal() -> None:
    shown = status((), 12)
    assert shown.result is Result.ONGOING
    assert shown.to_move == "x"
    assert len(shown.legal) == 144
    assert (0, 0) in shown.legal and (11, 11) in shown.legal


def test_moves_fill_cells_and_pass_the_turn() -> None:
    shown = status(((5, 5), (5, 6)), 12)
    assert shown.to_move == "x"
    assert (5, 5) not in shown.legal and (5, 6) not in shown.legal
    assert len(shown.legal) == 142


def test_a_pattern_ends_the_game() -> None:
    # X, O beside it, X beyond the O: `X O X` in row 5.
    assert status(((5, 5), (5, 6), (5, 7)), 12) == Status(Result.X_WINS, None, frozenset())
