"""Private per-user storage for the local audio relay."""

import os
from pathlib import Path
import sys


def data_directory():
    if os.environ.get("POCKET_DATA"):
        return Path(os.environ["POCKET_DATA"]).expanduser()
    if sys.platform == "darwin":
        base = Path.home() / "Library/Application Support"
        current, previous = base / "kiPhone", base / "Pocket Relay"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share"))
        current, previous = base / "kiphone", base / "pocket-relay"
    # Keep an existing mailbox on its original path, including any open SQLite WAL.
    return previous if previous.is_dir() and not current.exists() else current
