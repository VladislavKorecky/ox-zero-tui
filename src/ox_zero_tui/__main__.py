"""Starts the TUI: `ox-zero-tui` or `python -m ox_zero_tui`."""

import argparse
import sys

ENGINE_COMMAND = ["ox-zero"]
"""The engine the TUI runs: `ox-zero` from the PATH (docs/design.md#starting-it)."""


def main(argv: list[str] | None = None) -> None:
    """Run the TUI. It takes no flags beyond `--help`, which argparse answers, as it does
    anything else with a usage error and exit code 2."""
    parser = argparse.ArgumentParser(
        prog="ox-zero-tui",
        description=(
            "An open analysis board for OXOX. Runs ox-zero 1.0.0 or later from the PATH; "
            "pick its engine in the app."
        ),
    )
    parser.parse_args(sys.argv[1:] if argv is None else argv)
    run_app(ENGINE_COMMAND)


def run_app(command: list[str]) -> None:
    """Run the app against the engine `command`. Textual is imported only here, so `--help`
    answers at once."""
    from ox_zero_tui.app import OxZeroApp

    OxZeroApp(command).run()


if __name__ == "__main__":
    main()
