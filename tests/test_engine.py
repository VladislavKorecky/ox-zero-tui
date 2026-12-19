"""Engine client tests. Expected values come from ox-zero's CLI protocol (docs/design/cli.md
in ox-zero): its errors, `analyse` reports and `info`.

Tests taking `engine_command` are contract tests: they run against the mock engine and, with
`-m integration`, against a real build.
"""

import asyncio
import contextlib
import os
import shlex
import time

import pytest
from conftest import MOCK_ENGINE

from ox_zero_tui.engine import EngineClient, EngineError, Info, Report


def answering(line: str) -> EngineClient:
    """A fake engine that prints `line` whatever it is asked."""
    return EngineClient(["sh", "-c", f"printf '%s\\n' '{line}'", "fake-engine"])


def test_a_missing_engine_command_is_an_engine_error() -> None:
    with pytest.raises(EngineError):
        asyncio.run(collect(EngineClient(["ox-zero-does-not-exist"]), (), 1))


def test_output_that_is_not_an_answer_is_an_engine_error() -> None:
    with pytest.raises(EngineError):
        asyncio.run(collect(EngineClient(["echo", "hello"]), (), 1))


@pytest.mark.parametrize(
    "line",
    [
        '{"final": true, "error": "oops"}',  # error that isn't an object
        '{"final": true, "error": {}}',  # error without code and message
    ],
)
def test_an_error_of_the_wrong_shape_is_an_engine_error(line: str) -> None:
    with pytest.raises(EngineError) as error:
        asyncio.run(collect(answering(line), (), 1))
    assert error.value.code == "bad_answer"


def test_no_answer_reports_the_exit_code() -> None:
    engine = EngineClient(["sh", "-c", "echo crashed; echo ' ' >&2; exit 7", "fake-engine"])
    with pytest.raises(EngineError) as error:
        asyncio.run(collect(engine, (), 1))
    assert "crashed" in error.value.message
    assert "7" in error.value.message


# --- analyse -------------------------------------------------------------------------------


async def collect(engine: EngineClient, moves, count: int, name: str = "mock-1") -> list[Report]:
    """Run an analysis until it has sent `count` reports or ended, then cancel it."""
    reports: list[Report] = []
    done = asyncio.Event()

    def on_report(report: Report) -> None:
        reports.append(report)
        if len(reports) >= count:
            done.set()

    task = asyncio.create_task(engine.analyse(moves, name, on_report))
    waiter = asyncio.create_task(done.wait())
    await asyncio.wait([task, waiter], timeout=10, return_when=asyncio.FIRST_COMPLETED)
    task.cancel()
    waiter.cancel()
    with contextlib.suppress(asyncio.CancelledError):
        await task
    return reports


def first_engine(command: list[str]) -> str:
    """The first engine the build at `command` ships."""
    return asyncio.run(EngineClient(command).info()).engines[0]


def test_analyse_streams_progress_reports(engine_command) -> None:
    client = EngineClient(engine_command)
    reports = asyncio.run(collect(client, ((5, 5),), 2, first_engine(engine_command)))
    assert len(reports) == 2
    report = reports[-1]
    assert report.final is False
    assert report.status == "ongoing"
    assert -1 <= report.eval <= 1
    assert report.best == report.line[0] == report.moves[0].move
    assert report.sims >= 1
    assert len(report.moves) == 143
    visits = [stat.visits for stat in report.moves]
    assert visits == sorted(visits, reverse=True)
    assert sum(stat.prob for stat in report.moves) == pytest.approx(1)


def test_analyse_of_a_finished_game_is_one_final_answer(engine_command) -> None:
    client, name = EngineClient(engine_command), first_engine(engine_command)
    reports = asyncio.run(collect(client, ((5, 5), (5, 6), (5, 7)), 2, name))
    assert reports == [
        Report(
            final=True,
            status="x_wins",
            eval=1.0,
            best=None,
            line=(),
            sims=None,
            time=None,
            moves=(),
        )
    ]


def test_analyse_errors_are_raised(engine_command) -> None:
    with pytest.raises(EngineError) as error:
        asyncio.run(
            collect(EngineClient(engine_command), ((5, 5), (5, 5)), 1, first_engine(engine_command))
        )
    assert error.value.code == "illegal_move"


@pytest.mark.parametrize(
    "line",
    [
        '{"final": false, "status": "ongoing", "eval": "high"}',
        '{"final": false, "status": "ongoing", "eval": NaN}',
        '{"final": false, "status": "ongoing", "eval": Infinity}',
        '{"final": false, "status": "ongoing", "eval": 1' + "0" * 400 + "}",
        '{"final": false, "status": "ongoing", "eval": 1' + "0" * 5000 + "}",
    ],
)
def test_analyse_rejects_reports_of_the_wrong_shape(line: str) -> None:
    with pytest.raises(EngineError):
        asyncio.run(collect(answering(line), (), 1))


def test_cancelling_an_analysis_ends_the_whole_engine_process_group(tmp_path) -> None:
    # A wrapper that keeps running while the real engine is its child, as `uvx` does.
    pid_file = tmp_path / "pid"
    engine = shlex.join(MOCK_ENGINE)
    wrapper = ["sh", "-c", f'{engine} "$@" & echo $! > {pid_file}; wait', "wrapper"]
    asyncio.run(collect(EngineClient(wrapper), (), 1))
    pid = int(pid_file.read_text())
    deadline = time.monotonic() + 5
    while _alive(pid) and time.monotonic() < deadline:
        time.sleep(0.05)
    assert not _alive(pid)


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


def test_an_output_line_over_the_limit_is_an_engine_error() -> None:
    engine = EngineClient(["sh", "-c", "head -c 2000000 /dev/zero | tr '\\0' x; echo", "huge"])
    with pytest.raises(EngineError):
        asyncio.run(collect(engine, (), 1))


def test_analyse_runs_the_named_engine(tmp_path) -> None:
    log = tmp_path / "argv"
    script = f'echo "$@" > {log}; exec {shlex.join(MOCK_ENGINE)} "$@"'
    asyncio.run(collect(EngineClient(["sh", "-c", script, "logging"]), (), 1, "mock-2"))
    assert "--engine mock-2" in log.read_text()


def test_an_unknown_engine_is_an_engine_error() -> None:
    with pytest.raises(EngineError) as error:
        asyncio.run(collect(EngineClient(MOCK_ENGINE), (), 1, "large-9"))
    assert error.value.code == "usage_error"


# --- info ----------------------------------------------------------------------------------


def test_info_names_the_version_and_engines() -> None:
    assert asyncio.run(EngineClient(MOCK_ENGINE).info()) == Info("1.0.0", ("mock-1", "mock-2"))


def test_a_build_lists_its_engines(engine_command) -> None:
    info = asyncio.run(EngineClient(engine_command).info())
    assert info.version.count(".") == 2
    assert info.engines


@pytest.mark.parametrize(
    "command",
    [
        # A build from before 1.0.0, which has no `info` command.
        ["sh", "-c", 'echo \'{"final": true, "error": {"code": "usage_error", '
         '"message": "invalid choice"}}\'; exit 2', "old-build"],
    ],
)  # fmt: skip
def test_a_build_without_info_is_too_old(command: list[str]) -> None:
    with pytest.raises(EngineError) as error:
        asyncio.run(EngineClient(command).info())
    assert error.value.code == "too_old"
    assert "1.0.0" in error.value.message


@pytest.mark.parametrize(
    "line",
    [
        '{"final": true, "version": 1, "engines": []}',  # version isn't text
        '{"final": true, "version": "1.0.0", "engines": "x"}',  # engines isn't a list
        '{"final": true, "version": "1.0.0", "engines": []}',  # no engines
    ],
)
def test_info_of_the_wrong_shape_is_an_engine_error(line: str) -> None:
    with pytest.raises(EngineError) as error:
        asyncio.run(answering(line).info())
    assert error.value.code == "bad_answer"


def test_a_missing_engine_command_has_no_info() -> None:
    with pytest.raises(EngineError) as error:
        asyncio.run(EngineClient(["ox-zero-does-not-exist"]).info())
    assert error.value.code == "not_started"
