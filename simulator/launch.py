"""Open kiPhone and start its loopback appliance if needed."""

import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
import webbrowser
from pathlib import Path
from paths import env_setting


def ready(url):
    try:
        with urllib.request.urlopen(url + "/api/health", timeout=1) as response:
            return json.load(response).get("service") == "kiphone"
    except (OSError, ValueError):
        return False


def main():
    base = Path(__file__).resolve().parent
    port = int(env_setting("PORT", "18773"))
    url = f"http://127.0.0.1:{port}"
    if not ready(url):
        env = os.environ.copy()
        from paths import data_directory
        store = data_directory()
        store.mkdir(mode=0o700, parents=True, exist_ok=True)
        python = shutil.which("python3", path=env["PATH"]) or sys.executable
        with (store / "service.log").open("ab") as log:
            proc = subprocess.Popen(
                [python, base / "server.py", "--port", str(port)],
                stdin=subprocess.DEVNULL,
                stdout=log,
                stderr=log,
                env=env,
                start_new_session=True,
            )
        for _ in range(100):
            if ready(url):
                break
            if proc.poll() is not None:
                raise SystemExit(
                    f"kiPhone could not start. Check {store / 'service.log'}"
                )
            time.sleep(0.15)
        else:
            raise SystemExit(f"kiPhone is still starting. Check {store / 'service.log'}")
    if "--no-open" not in sys.argv:
        webbrowser.open(url)
    print(url)


if __name__ == "__main__":
    main()
