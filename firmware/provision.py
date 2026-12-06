"""Build a private LittleFS image for first provisioning of a fresh H707. Never flashes a board."""

import argparse
import filecmp
import json
import os
from pathlib import Path
import re
import shutil
import ssl
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent


def build(keys, cert, hostname, port, apn, out):
    if keys.stat().st_mode & 0o077:
        raise ValueError("Keep the family credentials file private (0600)")
    token = json.loads(keys.read_text())["handset"]
    if not re.fullmatch(r"[A-Za-z0-9_-]{32,128}", token):
        raise ValueError("Invalid handset credential")
    if not re.fullmatch(r"[A-Za-z0-9.-]{1,253}", hostname) or not 1 <= port <= 65535:
        raise ValueError("Invalid relay address")
    if not re.fullmatch(r"[A-Za-z0-9.-]{1,100}", apn):
        raise ValueError("Enter the carrier's data APN")
    pem = cert.read_text()
    if not pem.startswith("-----BEGIN CERTIFICATE-----") or len(pem) > 8192:
        raise ValueError("Provide the relay CA certificate in PEM format")
    ssl.create_default_context(cadata=pem)
    if ROOT.parent in out.resolve().parents:
        raise ValueError("Save the image outside the project")
    core = Path(os.environ.get("PLATFORMIO_CORE_DIR", Path.home() / ".platformio"))
    default = core / "packages/tool-mklittlefs/mklittlefs"
    tool = default if default.exists() else shutil.which("mklittlefs")
    if not tool:
        raise ValueError("Install the same PlatformIO packages as the firmware build")
    with tempfile.TemporaryDirectory() as folder:
        d = Path(folder)
        files = d / "files"
        shutil.copytree(
            ROOT / "data", files, ignore=shutil.ignore_patterns("wan.cfg", "ca.pem")
        )
        (files / "wan.cfg").write_text(f"{hostname}\n{port}\n{apn}\n{token}\n")
        (files / "ca.pem").write_text(pem)
        img = d / "littlefs.bin"
        subprocess.run(
            [tool, "-c", files, "-b", "4096", "-p", "256", "-s", str(0x9E0000), img],
            check=True,
            capture_output=True,
        )
        if img.stat().st_size != 0x9E0000:
            raise ValueError(
                "Private filesystem size does not match the H707 partition"
            )
        extracted = d / "readback"
        extracted.mkdir()
        subprocess.run(
            [
                tool,
                "-u",
                extracted,
                "-b",
                "4096",
                "-p",
                "256",
                "-s",
                str(0x9E0000),
                img,
            ],
            check=True,
            capture_output=True,
        )
        for f in files.rglob("*"):
            if f.is_file() and not filecmp.cmp(
                f, extracted / f.relative_to(files), shallow=False
            ):
                raise ValueError(
                    "Private filesystem readback differs from the staged files"
                )
        # Publish only a complete, owner-readable image, without replacing an existing file.
        with tempfile.TemporaryDirectory(dir=out.parent) as private_stage:
            staged = Path(private_stage) / "handset.bin"
            with (
                os.fdopen(
                    os.open(staged, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb"
                ) as target,
                img.open("rb") as src,
            ):
                shutil.copyfileobj(src, target)
                target.flush()
                os.fsync(target.fileno())
            os.link(staged, out)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ("credentials", "ca", "output"):
        cli.add_argument("--" + k, type=Path, required=True)
    cli.add_argument("--host", required=True)
    cli.add_argument("--port", type=int, default=443)
    cli.add_argument("--apn", required=True)
    a = cli.parse_args()
    build(a.credentials, a.ca, a.host, a.port, a.apn, a.output)
