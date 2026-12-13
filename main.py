"""Backward-compatible CLI entrypoint shim delegating to backend/src/cli/commands.py."""

import sys
from pathlib import Path

_BACKEND_SRC = Path(__file__).resolve().parent / "backend" / "src"
if str(_BACKEND_SRC) not in sys.path:
    sys.path.insert(0, str(_BACKEND_SRC))

from cli.commands import cli  # noqa: E402

if __name__ == "__main__":
    cli()
