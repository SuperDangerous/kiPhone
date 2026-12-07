"""Archive the exact H707 initial-provisioning images and their flash locations."""

import argparse
import hashlib
import json
import os
import subprocess
import tempfile
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

root = Path(__file__).resolve().parent

parser = argparse.ArgumentParser()
parser.add_argument(
    "--environment", choices=["h707", "h707_b29", "h707_b29_lte", "h707_b31", "h707_b31_lte"], default="h707_b31"
)
parser.add_argument("--output-dir", type=Path, default=root / "dist")
args = parser.parse_args()
env = args.environment
build = Path(os.environ.get("PLATFORMIO_BUILD_DIR", root / ".pio/build")) / env
output = args.output_dir
output.mkdir(parents=True, exist_ok=True)
archive_path = (
    output
    / {
        "h707": "kiPhone-H707-bench.zip",
        "h707_b31": "kiPhone-H707-B31-bench.zip",
        "h707_b31_lte": "kiPhone-H707-B31-LTE.zip",
        "h707_b29": "kiPhone-H707-B29-bench.zip",
        "h707_b29_lte": "kiPhone-H707-B29-LTE.zip",
    }[env]
)
packages = (
    Path(os.environ.get("PLATFORMIO_CORE_DIR", Path.home() / ".platformio"))
    / "packages"
)
files = [
    (0, build / "bootloader.bin"),
    (0x8000, build / "partitions.bin"),
    (0xE000, packages / "framework-arduinoespressif32/tools/partitions/boot_app0.bin"),
    (0x10000, build / "firmware.bin"),
    (0x610000, build / "littlefs.bin"),
]
# Accept exactly the public audio assets even if a workstation has private additions.
expected = {Path("version.txt")}
expected.update(Path("cues") / (name + ".wav") for name in
                ("ask", "mom", "dad", "messages", "sent", "back", "more", "tools", "where-am-i", "stop-looking"))
with tempfile.TemporaryDirectory() as readback:
    subprocess.run(
        [
            packages / "tool-mklittlefs/mklittlefs",
            "-u",
            readback,
            "-b",
            "4096",
            "-p",
            "256",
            "-s",
            str(0x9E0000),
            files[-1][1],
        ],
        check=True,
        capture_output=True,
    )
    directory = Path(readback)
    actual = {f.relative_to(directory) for f in directory.rglob("*") if f.is_file()}
    if actual != expected or any(
        (directory / f).read_bytes() != (root / "data" / f).read_bytes()
        for f in expected
    ):
        raise ValueError(
            "The built generic filesystem differs from the distributed cues and version"
        )

with tempfile.TemporaryDirectory(dir=output) as stage:
    candidate = Path(stage) / archive_path.name
    with ZipFile(candidate, "w", ZIP_DEFLATED) as archive:
        manifest = []
        for address, path in files:
            raw = path.read_bytes()
            manifest.append(
                dict(
                    file=path.name,
                    offset=hex(address),
                    length=len(raw),
                    sha256=hashlib.sha256(raw).hexdigest(),
                )
            )
            archive.writestr(path.name, raw)
        archive.write(root / "README.md", "README.md")
        archive.write(root / "fonts/LICENSE-DejaVu.txt", "licenses/DejaVu.txt")
        archive.write(root.parent / "licenses/firmware.md", "licenses/firmware.md")
        libraries = Path(os.environ.get("PLATFORMIO_LIBDEPS_DIR", root / ".pio/libdeps")) / env
        notices = {
            "GxEPD2": "LICENSE",
            "Adafruit GFX Library": "license.txt",
            "Adafruit BusIO": "LICENSE",
        }
        if env.endswith("_lte"):
            notices.update({"TinyGSM Fork": "LICENSE", "ESP_SSLClient": "LICENSE"})
        for library, notice in notices.items():
            archive.write(libraries / library / notice, "licenses/" + library + ".txt")
        archive.writestr(
            "manifest.json",
            json.dumps(
                dict(
                    board="LILYGO T-SIM7670G-S3 H707/V1.1",
                    chip="esp32s3",
                    flash="16 MiB",
                    environment=env,
                    images=manifest,
                ),
                indent=2,
            ),
        )
    with ZipFile(candidate) as archive:
        assert archive.testzip() is None
        for entry in manifest:
            assert (
                hashlib.sha256(archive.read(entry["file"])).hexdigest() == entry["sha256"]
            )
    candidate.replace(archive_path)
