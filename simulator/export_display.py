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
            ("eink-art.bin", core.radio_ink_art, core.radio_ink_art_bytes),
        ]:
            (directory / name).write_bytes(ctypes.string_at(ptr(), size()))

        for channel, who in enumerate(("Dad", "Mom", "Ask")):
            core.radio_restore(1, channel)
            for variant in ("home", "unheard", "unheard-2", "envelope", "reply"):
                if variant == "reply" and who == "Ask":
                    continue
                reply = channel if variant == "reply" else -1
                sender = (("From " + who) if who != "Ask" else "Answer").encode() if variant.startswith("unheard") else b""
                bits = ctypes.string_at(core.radio_paper(
                    2, 0, int(variant != "home" and variant != "reply"), b"", sender, 4, 3, reply,
                    CLOCK, 2, -1, -1, 2 if variant == "unheard-2" else int(variant == "unheard"),
                ), core.radio_paper_bytes())
                (directory / "frames" / f"{who.lower()}-{variant}.png").write_bytes(png(bits))

        def paper(unread=0, sender=b"", progress=-1, card=-1, fresh=0):
            return ctypes.string_at(core.radio_paper(2, 0, unread, b"", sender, 4, 3, -1, CLOCK, 2, progress, card, fresh),
                                    core.radio_paper_bytes())

        # The Messages and Tools cards complete the ring of five.
        core.radio_restore(1, 2)
        for name, card, unread in (("messages", 3, 0), ("messages-new", 3, 1), ("tools", 4, 0)):
            (directory / "frames" / f"card-{name}.png").write_bytes(png(paper(unread, card=card, fresh=unread)))
        # Talking and playing count four coarse steps; the site's story shows each one.
        core.radio_restore(1, 1)
        core.radio_event(2, 0, 0)
        for step in range(5):
            (directory / "frames" / f"mom-talking-{step}.png").write_bytes(png(paper(progress=step)))
        core.radio_event(3, 1000, 0)
        core.radio_restore(1, 1)
        core.radio_event(4, 0, 1)
        core.radio_event(5, 10, 1)
        for step in range(4):
            (directory / "frames" / f"mom-playing-{step}.png").write_bytes(png(paper(1, b"From Mom", step)))
        core.radio_restore(1, 2)
        # The lists, drawn by the firmware's own listB31.
        core.radio_list_paper.restype = ctypes.POINTER(ctypes.c_uint8)
        core.radio_list_paper.argtypes = [ctypes.c_char_p] * 4 + [ctypes.c_int] * 4
        for name, title, rows, icons, fresh, unread in (
            ("messages", b"Messages", b"Mom\nDad\nAsk\nMom", b"1021", b"1000", 1),
            ("tools", b"Tools", b"Where am I?\n3D fix\nLat 48.85837\nLon 2.29448\nMemory card 2.0 GB", b"----_", b"00000", 0),
        ):
            bits = ctypes.string_at(core.radio_list_paper(title, rows, icons, fresh, 0, unread, CLOCK, 2),
                                    core.radio_paper_bytes())
            (directory / "frames" / f"list-{name}.png").write_bytes(png(bits))


if __name__ == "__main__":
    main()
