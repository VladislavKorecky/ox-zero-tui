# Development

How to set up the repository and check changes.

## Setup

The project is managed with [uv](https://docs.astral.sh/uv/). The Python version is pinned in `.python-version` and every dependency in `uv.lock`. One command installs both, plus the package itself in editable mode:

```
uv sync
```

It runs the `ox-zero` on the `PATH`. To run it against a local ox-zero checkout, put that checkout's environment first:

```
PATH="$PWD/../ox-zero/.venv/bin:$PATH" uv run ox-zero-tui
```

## Layout

- `src/ox_zero_tui/`: the app. `rules.py` wraps oxox, `engine.py` runs `ox-zero` commands, and the widgets each have a module.
- `tests/`: the pytest suite. `mock_engine.py` stands in for `ox-zero`, and `conftest.py` picks the engine each test runs against.

## Tests

```
uv run pytest
```

The suite runs against a **mock engine**: a small script that speaks the parts of the protocol the TUI uses, `info` and `analyse`, with two engines and fake searches. It keeps the tests fast, and independent of the engine's own bugs and of PyTorch.

**Contract tests** in `tests/test_engine.py` also run against a real ox-zero build, which keeps the mock in step with the protocol. They are integration tests, left out by default:

```
OX_ZERO_ENGINE=../ox-zero/.venv/bin/ox-zero uv run pytest -m integration
```

Without `OX_ZERO_ENGINE`, they run `ox-zero` from the `PATH`, and are skipped if there is none.

## Lint and format

[Ruff](https://docs.astral.sh/ruff/) does both. Its configuration lives in `pyproject.toml`.

```
uv run ruff check          # lint
uv run ruff format         # format in place
```

## CI

GitHub Actions runs the tests on Linux and macOS, plus lint and a format check, for every pull request and every push to `main`. It installs with `uv sync --locked`, so it fails when `uv.lock` is out of date with `pyproject.toml`; `uv lock` fixes that.
