"""Swap the e-paper texture inside site/assets/handset.glb for a firmware frame.

Run from the repository root:  python3 tools/brand/screen-texture.py [frame.png]
The frame defaults to site/simulator/frames/mom-unheard.png, the same frame
paint-screen.py puts on the studio render. Only the image bytes change; every
buffer view after it shifts so the binary chunk stays packed and aligned.
"""
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GLB = ROOT / "site/assets/handset.glb"
frame = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "site/simulator/frames/mom-unheard.png"

data = GLB.read_bytes()
size = struct.unpack("<I", data[12:16])[0]
doc = json.loads(data[20:20 + size])
start = 20 + size + 8
blob = data[start:start + struct.unpack("<I", data[20 + size:24 + size])[0]]
view = doc["bufferViews"][doc["images"][0]["bufferView"]]
offset, length = view.get("byteOffset", 0), view["byteLength"]
png = frame.read_bytes()
pad = (-len(png)) % 4
grow = len(png) + pad - length - ((-length) % 4)
for other in doc["bufferViews"]:
    if other.get("byteOffset", 0) > offset:
        other["byteOffset"] += grow
end = offset + length + ((-length) % 4)
blob = blob[:offset] + png + b"\0" * pad + blob[end:]
view["byteLength"] = len(png)
doc["buffers"][0]["byteLength"] = len(blob)
text = json.dumps(doc, separators=(",", ":")).encode()
text += b" " * ((-len(text)) % 4)
out = (struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(text) + 8 + len(blob))
       + struct.pack("<II", len(text), 0x4E4F534A) + text
       + struct.pack("<II", len(blob), 0x004E4942) + blob)
GLB.write_bytes(out)
print(f"Put {frame.name} on the handset model's screen ({len(png)} bytes)")
