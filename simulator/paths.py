"""Private per-user storage for the local audio relay."""

import os
from pathlib import Path
import sys


def env_setting(name, default=None):
    """Read KIPHONE_<name>, falling back to the older POCKET_<name>."""
    for prefix in ("KIPHONE_", "POCKET_"):
        value = os.environ.get(prefix + name)
        if value is not None:
            return value
    return default


def data_directory():
    if configured := env_setting("DATA"):
        return Path(configured).expanduser()
    if sys.platform == "darwin":
        base = Path.home() / "Library/Application Support"
        current, previous = base / "kiPhone", base / "Pocket Relay"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share"))
        current, previous = base / "kiphone", base / "pocket-relay"
    # Keep an existing mailbox on its original path, including any open SQLite WAL.
    return previous if previous.is_dir() and not current.exists() else current
