"""Check static links, model structure, package contents and release hygiene without dependencies."""
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit
from zipfile import ZipFile
from xml.etree import ElementTree
import json
import struct
import subprocess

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
    assert len(names) == 37
    assert {"Front shell", "Rear shell", "Talk key", "Up key", "Select key", "Down key", "LILYGO H707"} <= names
    assert all("uri" not in source for source in model["buffers"] + model["images"])


def check_downloads():
    with ZipFile(SITE / "downloads/b31-parts.zip") as parts:
        assert parts.testzip() is None
        files = [p for p in parts.namelist() if p.endswith(".stl")]
        assert len(files) == 20
        for path in files:
            data = parts.read(path)
            count = struct.unpack_from("<I", data, 80)[0]
            assert count > 0 and len(data) == 84 + 50 * count, path
    with ZipFile(SITE / "downloads/b31-kit.3mf") as kit:
        assert kit.testzip() is None
        for name in kit.namelist():
            assert not name.startswith("/") and ".." not in PurePosixPath(name).parts
        document = ElementTree.fromstring(kit.read("3D/3dmodel.model"))
        assert len(document.findall(".//{*}build/{*}item")) == 31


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
    print("Static links, B31 assembly, 31 plate objects, 20 STLs and tracked paths passed.")
