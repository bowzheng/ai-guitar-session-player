"""Locations shared by the source checkout and the standalone Codex skill."""

import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
if HERE == ROOT / "src/cli":
    BIN = Path(os.environ.get("VG_BUILD_DIR", ROOT / "build")).resolve() / "bin"
    SCORES = ROOT / "examples/scores"
else:
    # The installed skill is self-contained, even when the checkout is offline.
    BIN = SCORES = HERE


def executable(name):
    path = BIN / name
    if not path.is_file():
        raise FileNotFoundError(f"Missing {path}. Run bash install.sh --tools from the checkout.")
    return path
