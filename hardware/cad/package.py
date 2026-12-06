"""Arrange and slice a disposable proof, then export an editable one-plate 3MF and STL pack."""

import argparse
import hashlib
import json
import re
import subprocess
import tempfile
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import geometry
import numpy as np
import trimesh
from handset import OUT

HARDWARE = OUT.parent
STUDIO = Path("/Applications/BambuStudio.app/Contents")
PROCESS = {
    "enable_support": "1",
    "support_on_build_plate_only": "0",
    "support_top_z_distance": "0.28",
    "support_type": "normal(auto)",
    "wall_loops": "3",
    "sparse_infill_density": "16%",
    "brim_type": "outer_only",
    "brim_width": "3",
    "wall_generator": "arachne",
}
# Orient in the CAD frame before translating each piece onto the bed.
FITTINGS = {
    "display-carrier": ("x", -90),
    "switch-rail": None,
    "speaker-cup": ("y", 90),
    "keeper-left": ("y", 90),
    "keeper-right": ("y", -90),
    **{f"{n}-key": ("y", 90) for n in ("talk", "up", "select", "down")},
}
GAUGES = {
    "h707-gauge": ("y", -90),
    "battery-gauge": None,
    "microphone-gauge": None,
    "amplifier-gauge": ("x", 180),
    "display-gauge": None,
    "adapter-gauge": ("x", 180),
    "speaker-gauge": ("y", 90),
}
SHELLS = {"front": ("x", 180), "rear": None}


def fit_hardware(shank, head, head_height, length, flats, nut_height):
    cylinder = geometry.M.cylinder
    cap = cylinder(head_height, head / 2, head / 2, 48)
    post = cylinder(length - 0.43, shank / 2, shank / 2, 36).translate(
        (0, 0, head_height - 0.02)
    )
    tip = cylinder(0.45, shank / 2, shank / 2 - 0.15, 36).translate(
        (0, 0, head_height + length - 0.45)
    )
    nut = cylinder(nut_height, flats / np.sqrt(3), flats / np.sqrt(3), 6)
    nut -= cylinder(nut_height + 0.2, shank / 2 + 0.18, shank / 2 + 0.18, 36).translate(
        (0, 0, -0.1)
    )
    return geometry.mesh(cap + post + tip), geometry.mesh(nut)


def fit_blanks():
    body = geometry.mesh(geometry.switch(press=0, terminals=False))
    result = {f"switch-blank-{key}": body for key in ("talk", "up", "select", "down")}
    result["antenna-pattern"] = geometry.mesh(
        geometry.pad(0, 0, 0, 43, 12.1, 0.20, 0.40)
    )
    for label, dimensions in (
        ("heel", (1.86, 3.8, 2.0, 6.0, 3.92, 1.56)),
        ("pcb", (1.46, 3.0, 1.60, 6.0, 3.12, 1.26)),
    ):
        pin, nut = fit_hardware(*dimensions)
        for side in ("a", "b"):
            result[f"{label}-fit-pin-{side}"] = pin
            result[f"{label}-nut-blank-{side}"] = nut
    return result


def preset(folder, name):
    """Expand only presets from the local Studio installation."""
    layer = json.loads((folder / f"{name}.json").read_text())
    values = {}
    if parent := layer.pop("inherits", None):
        values.update(preset(folder, parent))
    for dependency in layer.pop("include", []):
        values.update(preset(folder, dependency))
    values.update(layer)
    return values


def slice_plate(studio, profiles, tmp):
    local = []
    for kind, name in (
        ("machine", "Bambu Lab H2D 0.4 nozzle"),
        ("process", "0.20mm Standard @BBL H2D"),
        ("filament", "Generic PLA @BBL H2D"),
    ):
        values = preset(profiles / kind, name)
        if kind == "process":
            values.update(PROCESS)
        if kind == "filament":
            values.update(
                default_filament_colour=["#AA8DCD"], filament_colour=["#AA8DCD"]
            )
        dest = tmp / f"{kind}.json"
        dest.write_text(json.dumps(values))
        local.append(str(dest))
    blanks = fit_blanks()
    items = SHELLS | FITTINGS | GAUGES | dict.fromkeys(blanks)
    objects = []
    for name, rotation in items.items():
        mesh = (
            blanks[name].copy()
            if name in blanks
            else trimesh.load_mesh(OUT / "parts" / f"{name}.stl")
        )
        assert mesh.is_volume and len(mesh.split(only_watertight=False)) == 1, name
        if rotation:
            axis = [int(c == rotation[0]) for c in "xyz"]
            mesh.apply_transform(
                trimesh.transformations.rotation_matrix(np.deg2rad(rotation[1]), axis)
            )
        mesh.apply_translation(-mesh.bounds[0])
        path = tmp / f"{name}.stl"
        mesh.export(path)
        objects.append(
            {
                "path": str(path),
                "filaments": [1],
                "count": 1,
                "print_params": {
                    "enable_support": str(int(name in FITTINGS or name in GAUGES))
                },
            }
        )
    spec = tmp / "assembly.json"
    spec.write_text(
        json.dumps(
            {
                "plates": [
                    {
                        "plate_name": "B31 handset kit",
                        "need_arrange": True,
                        "objects": objects,
                    }
                ]
            }
        )
    )
    output = "slicer-proof.3mf"
    subprocess.run(
        [
            str(studio),
            "--debug",
            "2",
            "--datadir",
            str(tmp / "config"),
            "--load-settings",
            ";".join(local[:2]),
            "--load-filaments",
            local[2],
            "--curr-bed-type",
            "Textured PEI Plate",
            "--orient",
            "0",
            "--load-assemble-list",
            str(spec),
            "--slice",
            "0",
            "--outputdir",
            str(tmp),
            "--export-3mf",
            output,
        ],
        check=True,
        cwd=tmp,
    )
    return tmp / output


def write_entry(archive, name, data):
    info = ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
    info.compress_type = ZIP_DEFLATED
    info.external_attr = 0o644 << 16
    archive.writestr(info, data)


def notices(archive, prefix="", studio=False):
    for path in (
        HARDWARE.parent / "licenses/CERN-OHL-P-2.0.txt",
        HARDWARE / "reference/LICENSE-LILYGO.txt",
    ):
        write_entry(archive, prefix + path.name, path.read_bytes())
    if studio:
        for name in ("LICENSE-BambuStudio.txt", "STUDIO-NOTICE.txt"):
            write_entry(
                archive, prefix + name, (HARDWARE / "reference" / name).read_bytes()
            )


def package_parts(dest):
    names = set(SHELLS) | set(FITTINGS) | set(GAUGES) | {"rail-front", "rail-rear"}
    with ZipFile(dest, "w") as archive:
        for name in sorted(names):
            write_entry(
                archive, name + ".stl", (OUT / "parts" / (name + ".stl")).read_bytes()
            )
        notices(archive)


def package_editable(source, dest):
    """Retain printable geometry, object placement, full stock profiles and previews."""
    with ZipFile(source) as src, ZipFile(dest, "w") as archive:
        assert src.testzip() is None
        gcode = src.read("Metadata/plate_1.gcode")
        assert (
            hashlib.md5(gcode).hexdigest()
            == src.read("Metadata/plate_1.gcode.md5").decode().strip().lower()
        )
        stats = ET.fromstring(src.read("Metadata/slice_info.config")).find("plate")
        fields = {m.get("key"): m.get("value") for m in stats.findall("metadata")}
        objects = stats.findall("object")
        assert len(objects) == 31 and fields["outside"] == "false"
        assert all(obj.get("skipped") == "false" for obj in objects)
        labels = {obj.get("identify_id") for obj in objects}
        assert labels == {
            x.decode()
            for x in re.findall(
                rb"; start printing object, unique label id: (\d+)", gcode
            )
        }
        config = json.loads(src.read("Metadata/project_settings.config"))
        assert config["printer_model"] == "Bambu Lab H2D" and config[
            "filament_type"
        ] == ["PLA"]
        assert (
            config["curr_bed_type"] == "Textured PEI Plate"
            and config["layer_height"] == "0.2"
        )
        assert config["nozzle_diameter"] == ["0.4", "0.4"]
        settings = ET.fromstring(src.read("Metadata/model_settings.config"))
        mapped = set()
        for obj in settings.findall("object"):
            stem = Path(
                obj.find("./part/metadata[@key='source_file']").get("value")
            ).stem
            override = obj.find("metadata[@key='enable_support']")
            enabled = (
                config["enable_support"] if override is None else override.get("value")
            )
            assert enabled == str(int(stem in FITTINGS or stem in GAUGES)), stem
            mapped.add(stem)
        assert mapped == set(SHELLS) | set(FITTINGS) | set(GAUGES) | set(fit_blanks())
        for name in sorted(src.namelist()):
            if not (
                name.startswith("3D/")
                or name.endswith(".png")
                or name
                in {
                    "[Content_Types].xml",
                    "_rels/.rels",
                    "Metadata/model_settings.config",
                    "Metadata/project_settings.config",
                }
            ):
                continue
            data = src.read(name)
            if name == "Metadata/model_settings.config":
                data = re.sub(rb'\s*<metadata key="gcode_file" [^>]+/>', b"", data)
            elif name == "[Content_Types].xml":
                data = data.replace(
                    b'<Default Extension="gcode" ContentType="text/x.gcode"/>',
                    b'<Default Extension="config" ContentType="application/octet-stream"/>'
                    b'<Default Extension="txt" ContentType="text/plain"/>',
                )
            elif name == "3D/3dmodel.model":
                data = data.replace(
                    b'<metadata name="License"></metadata>',
                    b'<metadata name="License">CERN-OHL-P-2.0; H707 includes MIT geometry. '
                    b"Bambu Studio profiles: AGPL-3.0.</metadata>",
                )
                data = data.replace(
                    b'<metadata name="Title"></metadata>',
                    b'<metadata name="Title">B31 handset kit</metadata>',
                )
            write_entry(archive, name, data)
        notices(archive, prefix="Metadata/", studio=True)
    return {
        "objects": len(objects),
        "seconds": int(fields["prediction"]),
        "grams": float(fields["weight"]),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--studio", type=Path, default=STUDIO / "MacOS/BambuStudio")
    parser.add_argument(
        "--profiles", type=Path, default=STUDIO / "Resources/profiles/BBL"
    )
    args = parser.parse_args()
    dest = OUT / "downloads"
    dest.mkdir(parents=True, exist_ok=True)
    package_parts(dest / "b31-parts.zip")
    with tempfile.TemporaryDirectory() as work:
        native = slice_plate(args.studio.resolve(), args.profiles.resolve(), Path(work))
        stats = package_editable(native, dest / "b31-kit.3mf")
    print(json.dumps(stats))
    print(dest)


if __name__ == "__main__":
    main()
