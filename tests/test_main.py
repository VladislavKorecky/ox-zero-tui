"""Entry point tests. Expected behaviour comes from docs/design.md#starting-it."""

import pytest

import ox_zero_tui.__main__ as entry


def test_it_runs_ox_zero_from_the_path(monkeypatch) -> None:
    started = []
    monkeypatch.setattr(entry, "run_app", started.append)
    entry.main([])
    assert started == [["ox-zero"]]


def test_help_needs_no_engine(capsys) -> None:
    with pytest.raises(SystemExit) as exit_:
        entry.main(["--help"])
    assert exit_.value.code == 0
    assert "usage: ox-zero-tui" in capsys.readouterr().out


@pytest.mark.parametrize("argv", [["--engine", "1.0.0"], ["stray"]])
def test_flags_and_arguments_are_usage_errors(argv) -> None:
    with pytest.raises(SystemExit) as exit_:
        entry.main(argv)
    assert exit_.value.code == 2
