"""Export the assembled handset, angled opening pose and dimensionally checked STLs."""

import argparse
from pathlib import Path

import numpy as np
import trimesh
from handset import KEYS, OUT, assemble, base, box, pad
from kinematics import MOBILE, PIVOT, pose
from PIL import Image
from screen import screen

FILES = {
    "Switch rail": "switch-rail",
    "Front shell": "front",
    "Rear shell": "rear",
    "Display carrier": "display-carrier",
    "Speaker cup": "speaker-cup",
    "Nut keeper L": "keeper-left",
    "Nut keeper R": "keeper-right",
    "LILYGO H707": "h707-gauge",
    "LP803860 battery gauge": "battery-gauge",
    "Adafruit 3421 mic": "microphone-gauge",
    "MAX98357A": "amplifier-gauge",
    "Panel glass": "display-gauge",
    "Same Sky speaker": "speaker-gauge",
}
FILES.update({n + " key": n.lower() + "-key" for n, y, length in KEYS})


def save_mesh(name, solid):
    target = OUT / "parts" / (name + ".stl")
    part = base.mesh(solid)
    part.export(target)
    read = trimesh.load_mesh(target)
    assert read.is_volume and len(read.split(only_watertight=False)) == 1, (
        name,
        read.is_watertight,
        len(read.split(only_watertight=False)),
    )
    assert np.allclose(read.bounds.flatten(), solid.bounding_box(), atol=0.0002), name


def export_scene(parts, display_frame, opened=False, trial=False):
    scene = trimesh.Scene()
    for name, (solid, color) in parts.items():
        if opened:
            if name in MOBILE:
                solid = pose(solid, 16)
            if name.startswith("M2 screw "):
                solid = solid.translate((0, -11, 0))
        m = base.mesh(solid)
        # A native CAD frame is in millimetres. glTF vertices use metres.
        srgb = np.array([int(color[i : i + 2], 16) for i in (1, 3, 5)]) / 255
        linear = np.where(
            srgb <= 0.04045, srgb / 12.92, ((srgb + 0.055) / 1.055) ** 2.4
        )
        mat = trimesh.visual.material.PBRMaterial(
            name=name,
            baseColorFactor=[*np.rint(linear * 255).astype(int).tolist(), 255],
            metallicFactor=0.48 if ("screw" in name or "nut" in name) else 0.0,
            roughnessFactor=0.48,
        )
        if name == "E-paper active":
            uv = m.vertices[:, :2] / [55.68, 92.8] + 0.5
            if opened:
                # Restore neutral display coordinates after the rigid rotation.
                from scipy.spatial.transform import Rotation

                uv = (
                    Rotation.from_euler("x", 16, degrees=True).apply(
                        m.vertices - np.array(PIVOT)
                    )
                    + np.array(PIVOT)
                )[:, :2] / [55.68, 92.8] + 0.5
            mat.baseColorFactor = [255, 255, 255, 255]
            mat.baseColorTexture = display_frame
            m.visual = trimesh.visual.TextureVisuals(uv=uv, material=mat)
        else:
            m.visual = trimesh.visual.TextureVisuals(material=mat)
        m.apply_scale(0.001)
        scene.add_geometry(m, node_name=name, geom_name=name)
    path = OUT / (
        "grip-trial.glb" if trial else ("open.glb" if opened else "handset.glb")
    )
    scene.export(path)
    assert len(trimesh.load(path, force="scene").geometry) == len(parts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--screen", type=Path, help="Native 480 × 800 display PNG")
    args = parser.parse_args()
    display_frame = screen()
    if args.screen:
        with Image.open(args.screen) as frame:
            if frame.size != (480, 800):
                parser.error("--screen requires a 480 × 800 portrait image")
            display_frame = frame.convert("RGB")
    (OUT / "parts").mkdir(parents=True, exist_ok=True)
    p, skin, _ = assemble()
    for name, file in FILES.items():
        save_mesh(file, p[name][0])
    save_mesh(
        "adapter-gauge",
        sum(
            (p[n][0] for n in ("DESPI low profile parts", "DESPI ZIF envelope")),
            p["DESPI-C02 PCB"][0],
        ),
    )
    # A full-length left side preserves hinge-to-screw leverage, button pitch,
    # keeper access and the exact printed mating features of both production shells.
    crop = (
        box(-30.1, 0, 0, 15.0, 133, 35)
        + box(-22.0, 57.85, 0, 27.2, 15.3, 35)
        + box(-22.0, -57.85, 0, 27.2, 15.3, 35)
    )
    left_front = p["Front shell"][0] ^ crop
    save_mesh("rail-front", left_front)
    # An opposing full-thickness palm pad preserves real hand span for the
    # button test. Only the trial has this solid section through the USB area.
    crosspiece = pad(3.0, -8.0, -15.0, 66.4, 47.0, 32.0, 6.0)
    palm = skin ^ pad(34.85, -8.0, -15.0, 11.6, 42.0, 30.0, 4.0)
    trial = (p["Rear shell"][0] ^ (crop + crosspiece)) + palm
    save_mesh("rail-rear", trial)
    members = [n + k for n, _, _ in KEYS for k in (" key", " switch")] + [
        "M2 screw L",
        "M2 nut L",
        "Nut keeper L",
        "Switch rail",
    ]
    trial_parts = {n: p[n] for n in members}
    trial_parts.update(
        {
            "Front shell": (left_front, p["Front shell"][1]),
            "Rear shell": (trial, p["Rear shell"][1]),
        }
    )
    from itertools import combinations

    for (a, (s, _)), (b, (t, _)) in combinations(trial_parts.items(), 2):
        assert (s ^ t).volume() < 0.0001, (a, b)
    export_scene(trial_parts, display_frame, trial=True)
    export_scene(p, display_frame)
    export_scene(p, display_frame, opened=True)


if __name__ == "__main__":
    main()
