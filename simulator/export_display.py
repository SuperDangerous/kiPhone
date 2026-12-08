"""Rebuild the browser demo's screen assets directly from the B31 C++ renderer."""

import ctypes
import os
from pathlib import Path
import struct
import tempfile
import zlib


def chunk(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))


def png(bits):
    # The firmware writes MSB first, with set bits representing black ink.
    width, height = 480, 800
    rows = b"".join(b"\x00" + bits[n:n + 60] for n in range(0, len(bits), 60))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 1, 3, 0, 0, 0))
            + chunk(b"PLTE", bytes((241, 239, 228, 24, 35, 31)))
            + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b""))


# The published frames show a fixed time and a GPS fix, so the full status bar appears.
CLOCK = 8 * 60 + 30


def main():
    directory = Path(__file__).resolve().parents[1] / "site/simulator"
    (directory / "frames").mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as work:
        os.environ["KIPHONE_DATA"] = work
        from server import core

        for name, ptr, size in [
            ("paper-font.bin", core.radio_ink_font, core.radio_ink_font_bytes),
            ("menu-icons.bin", core.radio_menu_icons, core.radio_menu_icons_bytes),
            ("family-faces.bin", core.radio_family_faces, core.radio_family_faces_bytes),
        ]:
            (directory / name).write_bytes(ctypes.string_at(ptr(), size()))

        for channel, who in enumerate(("Dad", "Mom", "Ask")):
            core.radio_restore(1, channel)
            for variant in ("home", "unheard", "envelope", "reply"):
                if variant == "reply" and who == "Ask":
                    continue
                reply = channel if variant == "reply" else -1
                sender = (("From " + who) if who != "Ask" else "Answer").encode() if variant == "unheard" else b""
                bits = ctypes.string_at(core.radio_paper(
                    2, 0, int(variant in ("unheard", "envelope")), b"", sender, 4, 3, reply,
                    CLOCK, 2, -1,
                ), core.radio_paper_bytes())
                (directory / "frames" / f"{who.lower()}-{variant}.png").write_bytes(png(bits))


if __name__ == "__main__":
    main()
