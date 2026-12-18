"""The engines the tests run: the mock everywhere, and a real build for integration tests."""

import os
import shutil
import sys
from pathlib import Path

import pytest

MOCK_ENGINE = [sys.executable, str(Path(__file__).with_name("mock_engine.py"))]
"""The mock `ox-zero`, run with this interpreter so it can import oxox."""


def real_engine() -> list[str] | None:
    """A real ox-zero build: OX_ZERO_ENGINE if set, else `ox-zero` on the PATH, else None."""
    path = os.environ.get("OX_ZERO_ENGINE") or shutil.which("ox-zero")
    return None if path is None else [path]


@pytest.fixture(
    params=[
        pytest.param("mock"),
        pytest.param("real", marks=pytest.mark.integration),
    ]
)
def engine_command(request) -> list[str]:
    """The engine a contract test runs against: the mock, or with `-m integration` a real
    build, so the mock can't drift from the protocol unnoticed."""
    if request.param == "mock":
        return MOCK_ENGINE
    command = real_engine()
    if command is None:
        pytest.skip("no real engine: set OX_ZERO_ENGINE or put ox-zero on the PATH")
    return command
