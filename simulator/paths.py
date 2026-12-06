"""Private per-user storage for the local audio relay."""

import os
from pathlib import Path
import sys


def data_directory():
    if os.environ.get("POCKET_DATA"):
        return Path(os.environ["POCKET_DATA"]).expanduser()
    if sys.platform == "darwin":
        return Path.home() / "Library/Application Support/Pocket Relay"
    return Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "pocket-relay"
