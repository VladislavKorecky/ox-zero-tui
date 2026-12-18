"""The rules, from oxox: what the shown position allows and how the game stands."""

from dataclasses import dataclass

from oxox import Mark, Result, empty_position, from_row_col, legal_moves, play, to_move, to_row_col

from ox_zero_tui.history import Move

MARK_NAMES = {Mark.X: "x", Mark.O: "o"}


@dataclass(frozen=True)
class Status:
    """How the game stands after some moves: the result, the side to move and the legal moves."""

    result: Result
    to_move: str | None
    """`x` or `o`, or None once the game has ended."""
    legal: frozenset[Move]


def status(moves: tuple[Move, ...], n: int) -> Status:
    """The status of the position reached by playing legal `moves` on the empty N×N board."""
    position = empty_position(n)
    for row, col in moves:
        position = play(position, from_row_col(row, col, n))
    mover = to_move(position)
    return Status(
        position.result,
        None if mover is None else MARK_NAMES[mover],
        frozenset(to_row_col(move, n) for move in legal_moves(position)),
    )
