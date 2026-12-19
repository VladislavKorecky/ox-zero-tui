"""A stand-in for `ox-zero`, speaking the part of its CLI protocol that the TUI uses.

Run as `python mock_engine.py …`. It plays no OXOX: the rules come from oxox, and every
search is fake but well-formed.

- `info --format json` answers version 1.0.0 and the engines `mock-1` and `mock-2`.
- `analyse --engine NAME --format json --verbosity 2 [--moves r,c …]` prints a progress
  report every `REPORT_SECONDS` until it is stopped with SIGINT or SIGTERM, then a final
  answer. A finished
  game gets its final answer at once, with the exact evaluation. Every legal move is in
  `moves`, with visits falling in flat-index order, so the best move is the first legal one.
- Anything else, such as an engine it doesn't ship, is a `usage_error`; a bad move is an
  `illegal_move`.

The contract tests in test_engine.py run against this and, with `-m integration`, against a
real build, which keeps the two in step.
"""

import json
import signal
import sys
import time

from oxox import (
    SCORE_FOR_X,
    IllegalMoveError,
    Result,
    empty_position,
    legal_moves,
    parse_move,
    play,
    to_row_col,
)

VERSION = "1.0.0"
ENGINES = ["mock-1", "mock-2"]
BOARD_SIZE = 12
REPORT_SECONDS = 0.02
EXIT_CODES = {"usage_error": 2, "illegal_move": 4}


def main(argv: list[str]) -> None:
    """Answer one request, as `ox-zero` would."""
    if argv == ["info", "--format", "json"]:
        answer({"version": VERSION, "engines": ENGINES})
        return
    if argv[:2] != ["analyse", "--engine"] or argv[3:7] != [
        "--format", "json", "--verbosity", "2"
    ]:  # fmt: skip
        fail("usage_error", f"the mock engine can't answer {argv}")
    if argv[2] not in ENGINES:
        fail("usage_error", f"no engine {argv[2]!r}; choose from {', '.join(ENGINES)}")
    rest = argv[7:]
    if rest and rest[0] != "--moves":
        fail("usage_error", f"unknown flags {rest}")
    position = empty_position(BOARD_SIZE)
    for text in rest[1:]:
        try:
            position = play(position, parse_move(text, BOARD_SIZE))
        except IllegalMoveError as error:
            fail("illegal_move", str(error))
    if position.result is not Result.ONGOING:
        answer({"final": True, "status": position.result.value})
        return
    analyse(position)


def analyse(position) -> None:
    """Report a fake search until a stop signal, then give the final answer."""
    stopped = False

    def stop(*_) -> None:
        """Finish after the current report."""
        nonlocal stopped
        stopped = True

    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)
    sims = 0
    while not stopped:
        sims += 1
        answer(search(position, sims), final=False)
        time.sleep(REPORT_SECONDS)
    answer(search(position, sims))


def search(position, sims: int) -> dict:
    """A verbosity-2 report of a fake search after `sims` simulations."""
    moves = legal_moves(position)
    weights = list(range(len(moves), 0, -1))
    total = sum(weights)
    best = list(to_row_col(moves[0], position.n))
    return {
        "best": best,
        "eval": 0.0,
        "status": "ongoing",
        "line": [best],
        "sims": sims,
        "time": sims * int(REPORT_SECONDS * 1000),
        "moves": [
            {"move": list(to_row_col(move, position.n)), "prob": weight / total, "visits": weight}
            for move, weight in zip(moves, weights, strict=True)
        ],
    }


def answer(fields: dict, final: bool = True) -> None:
    """Print one JSON Lines answer. A finished game's answer gets its exact evaluation."""
    if final and "status" in fields and "best" not in fields:
        fields["eval"] = SCORE_FOR_X[Result(fields["status"])]
    print(json.dumps({"final": final, **fields}), flush=True)


def fail(code: str, message: str) -> None:
    """Answer with an error and exit with its code."""
    answer({"error": {"code": code, "message": message}})
    raise SystemExit(EXIT_CODES[code])


if __name__ == "__main__":
    main(sys.argv[1:])
