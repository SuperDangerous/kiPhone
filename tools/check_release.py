"""Check static links, model structure, package contents and release hygiene without dependencies."""
import json
import struct
import subprocess
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls, self.ids = [], set()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.urls.extend(attrs[k] for k in ("href", "src") if attrs.get(k))
        if "id" in attrs:
            assert attrs["id"] not in self.ids, f"Duplicate ID: {attrs['id']}"
            self.ids.add(attrs["id"])


def check_pages():
    pages = {}
    for file in SITE.rglob("*.html"):
        page = Page()
        page.feed(file.read_text())
        pages[file] = page
    assert {SITE / "index.html", SITE / "build.html", SITE / "simulator/index.html"} <= pages.keys()
    for file, page in pages.items():
        for url in page.urls:
            parts = urlsplit(url)
            if parts.netloc == "github.com" and parts.path.startswith("/SuperDangerous/kiPhone/"):
                for kind in ("blob", "tree"):
                    prefix = f"/SuperDangerous/kiPhone/{kind}/main/"
                    if parts.path.startswith(prefix):
                        target = ROOT / unquote(parts.path[len(prefix):])
                        assert (target.is_file() if kind == "blob" else target.is_dir()), url
            if parts.scheme in {"https", "http", "mailto", "data"}:
                continue
            assert not parts.netloc and not url.startswith("/"), f"Host-specific URL in {file.name}: {url}"
            dest = (file.parent / unquote(parts.path)).resolve() if parts.path else file
            if dest.is_dir():
                dest /= "index.html"
            assert dest.is_relative_to(SITE) and dest.is_file(), f"Missing static file: {url} in {file.name}"
            if parts.fragment and dest in pages:
                assert unquote(parts.fragment) in pages[dest].ids, f"Missing anchor {url}"


def check_model():
    data = (SITE / "assets/handset.glb").read_bytes()
    magic, version, length, json_size, kind = struct.unpack_from("<4sIII4s", data)
    assert (magic, version, length, kind) == (b"glTF", 2, len(data), b"JSON")
    model = json.loads(data[20:20 + json_size])
    names = {node["name"] for node in model["nodes"] if "mesh" in node}
    assert len(names) == 64
    assert {name for name in names if name.startswith("Board screw ")} == {f"Board screw {i}" for i in (1, 2, 3)}
    assert not any(name.startswith("Board nut ") for name in names)
    assert not {"Switch rail", "Nut keeper L", "Nut keeper R"} & names
    assert not {"GNSS cradle", "Speaker cup", "Speaker mouth seal"} & names
    assert {"Front shell", "Rear shell", "Talk key", "Up key", "Select key", "Down key", "LILYGO H707", "FPC contacts", "Loom Mic data", "Loom Talk", "Loom Speaker +", "Loom Speaker -", "Speaker rim foam", "Same Sky speaker", "Adafruit 1201 vibration motor", "Pololu 2990 driver", "Haptic logic", "GNSS coax and plug", "Siretta Echo 27 GPS patch"} <= names
    assert all("uri" not in source for source in model["buffers"] + model["images"])


def check_downloads():
    with ZipFile(SITE / "downloads/b31-parts.zip") as parts:
        assert parts.testzip() is None
        files = [p for p in parts.namelist() if p.endswith(".stl")]
        assert len(files) == 19
        assert {"rear.stl", "vibration-motor-gauge.stl", "motor-driver-gauge.stl"} <= set(files)
        assert not {"gnss-cradle.stl", "speaker-cup.stl"}.intersection(files)
        for path in files:
            data = parts.read(path)
            count = struct.unpack_from("<I", data, 80)[0]
            assert count > 0 and len(data) == 84 + 50 * count, path
    for filename, count in (("b31-kit.3mf", 22), ("b31-enclosure.3mf", 7), ("b31-fit-test.3mf", 4), ("b31-gps.3mf", 2)):
        with ZipFile(SITE / "downloads" / filename) as kit:
            assert kit.testzip() is None
            for name in kit.namelist():
                assert not name.startswith("/") and ".." not in PurePosixPath(name).parts
            document = ElementTree.fromstring(kit.read("3D/3dmodel.model"))
            assert len(document.findall(".//{*}build/{*}item")) == count
            settings = ElementTree.fromstring(kit.read("Metadata/model_settings.config"))
            names = {PurePosixPath(item.get("value")).stem
                     for item in settings.findall("./object/part/metadata[@key='source_file']")}
            if filename == "b31-gps.3mf":
                assert names == {"gnss-cradle", "gps-patch-gauge"}
            elif filename == "b31-enclosure.3mf":
                assert names == {"front", "rear", "talk-key", "up-key", "select-key", "down-key", "display-carrier"}
            elif filename == "b31-fit-test.3mf":
                assert names == {"front-sample", "rear-sample", "down-key", "speaker-gauge"}
            else:
                assert not any(any(term in name for term in ("screw", "bolt", "nut", "fit-pin", "keeper", "switch-rail")) for name in names)
                assert {"rear", "gps-patch-gauge", "vibration-motor-gauge", "motor-driver-gauge"} <= names
                assert not {"gnss-cradle", "speaker-cup"} & names


def check_tree():
    try:
        files = subprocess.check_output(["git", "-C", ROOT, "ls-files", "-z"], stderr=subprocess.DEVNULL)
    except (OSError, subprocess.CalledProcessError):
        return  # Downloaded source archives do not include Git metadata.
    blocked = {".pio", "__pycache__", "node_modules", ".DS_Store", "wan.cfg", "family-keys.json", ".env"}
    for record in files.decode().split("\0"):
        p = Path(record)
        assert not blocked.intersection(p.parts), record
        assert p.suffix not in {".pem", ".key", ".sqlite", ".dylib", ".pyc"}, record
        assert p.parts[:2] != ("hardware", "build"), record


if __name__ == "__main__":
    check_pages()
    check_model()
    check_downloads()
    check_tree()
    print("Static links, B31 assembly, 22-piece kit, 7-piece enclosure, 4-piece speaker, switch and nut sample, 2-piece GPS retrofit, 19 STLs and tracked paths passed.")
