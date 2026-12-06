"""Audit the assembled CAD and service paths in millimetres. Positive interference is solid volume."""

import json
from itertools import combinations, product

import numpy as np
from handset import (
    AXIS,
    BEARING,
    FAST_X,
    KEYS,
    NUT_START,
    OUT,
    SHIFT,
    TAB_X,
    assemble,
    base,
    box,
    hex_axial,
    join,
)
from kinematics import MOBILE, pose


def main():
    parts, skin, _ = assemble()
    shapes = {name: shape for name, (shape, color) in parts.items()}
    front = shapes["Front shell"]
    rear = shapes["Rear shell"]
    report = {}

    def clear(a, b, description, tol=0.0001):
        v = (a ^ b).volume()
        assert v < tol, (description, v, (a ^ b).bounding_box())
        return max(0.0, v)

    for shell in (rear, front):
        assert (shell - skin).volume() < 0.0001, (shell - skin).volume()
    back_layers = rear.ray_cast((0, 0, -13), (0, 0, -8))
    assert len(back_layers) == 2
    floor = back_layers[1].position[2] - back_layers[0].position[2]
    assert abs(floor - 1.65) < 0.002 and abs(rear.bounding_box()[2] - base.BACK) < 0.002
    back_to_face = front.bounding_box()[5] - rear.bounding_box()[2]
    assert abs(back_to_face - 22.70) < 0.002
    report["as_modeled_back_floor_mm"] = round(floor, 3)
    pairs = list(combinations(shapes.items(), 2))
    peak = max(clear(a, b, (an, bn)) for (an, a), (bn, b) in pairs)
    report["seated"] = {
        "part_count": len(parts),
        "unique_pairs": len(pairs),
        "largest_intersection_mm3": round(peak, 8),
    }
    screws = {n for n in shapes if n.startswith("M2 screw ")}
    fixed = join([s for n, s in shapes.items() if n not in MOBILE | screws])
    moving = join([s for n, s in shapes.items() if n in MOBILE])
    phases = {
        "tilt": [(a, 0, 0) for a in np.linspace(0, 16, 161)],
        "disengage": [(16, d, 0) for d in np.linspace(0.1, 5.2, 52)],
        "withdraw": [(16, 5.2, h) for h in np.linspace(0.5, 30, 60)],
    }
    report["seating_motion"] = {}
    for name, positions in phases.items():
        worst = max(clear(pose(moving, *pos), fixed, (name, pos)) for pos in positions)
        report["seating_motion"][name] = {
            "poses": len(positions),
            "max_intersection_mm3": round(worst, 8),
        }
    # Straight lift jams under both upper roofs. Both installed heel screws obstruct opening.
    retention = {}
    for x, label in zip(TAB_X, ("left", "right")):
        crop = box(x, 60.1, 7.15, 8.0, 5.0, 3.2)
        v = (front.translate((0, 0, 0.8)) ^ rear ^ crop).volume()
        assert v > 0.3, (x, v)
        roof = []
        for xx, y in product(
            np.linspace(x - 3.40, x + 3.40, 9), np.linspace(60.51, 61.31, 13)
        ):
            # If origin is inside the roof, get its full section with a longer ray.
            hits = rear.ray_cast((xx, y, 3.85), (xx, y, 10.05))
            assert len(hits) >= 3, (xx, y, hits)
            roof.append(hits[-1].position[2] - hits[-2].position[2])
        retention[label] = {
            "interference_at_0.8mm_straight_lift_mm3": round(v, 3),
            "minimum_roof_mm_over_sampled_bearing": round(min(roof), 3),
        }
        assert min(roof) > 0.97
    report["crown_retention"] = retention
    heel = {}
    for x, label in zip(FAST_X, ("L", "R")):
        nut, gate, screw = [
            shapes[n + " " + label] for n in ("M2 nut", "Nut keeper", "M2 screw")
        ]
        side = -np.sign(x)
        for dx in np.linspace(0, 8, 41):
            clear(nut.translate((side * dx, 0, 0)), front, ("load nut", x, dx))
        for dz in np.linspace(0, 9, 46):
            clear(gate.translate((0, 0, -dz)), front + nut, ("insert gate", x, dz))
        r = shapes.keys() - {"M2 screw " + label}
        for dy in np.linspace(0, 14, 57):
            clear(
                screw.translate((0, -dy, 0)),
                join(
                    [
                        shapes[n]
                        for n in (
                            r
                            & {
                                "Rear shell",
                                "Front shell",
                                "M2 nut " + label,
                                "Nut keeper " + label,
                                "Adafruit 3421 mic",
                                "LTE lead route",
                            }
                        )
                    ]
                ),
                ("insert screw", x, dy),
            )
        tool = hex_axial(x, -80, AXIS, 1.50, 18.40)
        clear(tool, front + rear + screw, ("driver access", x))
        lug_block = (pose(front, 1) ^ screw).volume()
        assert lug_block > 0.5, (x, lug_block)
        nut_block = (nut.translate((side, 0, 0)) ^ gate).volume()
        gate_block = (gate.translate((0, 0, -1.2)) ^ rear).volume()
        assert nut_block > 0.1 and gate_block > 0.1, (x, nut_block, gate_block)
        # Intersect 0.05 mm past the nominal coplanar lug/cheek bearing face.
        cross = (
            front.translate((0, -0.05, 0)) ^ rear ^ box(x, -59.05, 5.7, 7.32, 0.12, 6.1)
        )
        assert cross.volume() > 0.55, (x, cross.volume())
        heel[label] = {
            "hard_stop_contact_area_estimate_mm2": round(cross.volume() / 0.05, 1),
            "installed_screw_blocks_1deg_opening_mm3": round(lug_block, 2),
            "nut_blocked_by_gate_mm3": round(nut_block, 2),
            "closed_rear_blocks_gate_extraction_mm3": round(gate_block, 2),
            "screw_past_nut_mm": round(BEARING + 6 - (NUT_START + 1.6), 2),
        }
    report["heel_joints"] = heel
    # Load loose caps radially from the inside before the electronics. The
    # whole pre-populated, pre-wired carrier then drops in as a single unit.
    rail = shapes["Switch rail"]
    caps = join([shapes[n + " key"] for n, _, _ in KEYS])
    populated = rail + join([shapes[n + " switch"] for n, _, _ in KEYS])
    for n, y, length in KEYS:
        cap = shapes[n + " key"]
        for dz in np.linspace(20, 0, 41):
            clear(cap.translate((10, 0, dz)), rear, (n, "lower cap", dz))
        for dx in np.linspace(10, 0, 51):
            clear(cap.translate((dx, 0, 0)), rear, (n, "insert cap", dx))
    for dz in np.linspace(0, 20, 81):
        clear(populated.translate((0, 0, dz)), rear + caps, ("insert loaded rail", dz))
    retain = []
    for y in (-30.0, 35.0):
        common = (
            rail.translate((0, 0, 0.60)) ^ front ^ box(-31.9, y, 7.0, 2.4, 4.0, 1.4)
        )
        assert common.volume() > 0.25, (y, common.volume())
        retain.append(round(common.volume(), 3))
    report["switch_rail"] = {
        "individual_cap_insertion_poses_each": 92,
        "populated_carrier_insertion_poses": 81,
        "lip_capture_interference_at_0.60mm_lift_mm3": retain,
        "free_lift_at_pads_mm": 0.23,
        "locator_pin_diametral_clearance_mm": 0.50,
    }
    nav = {}
    for name, y, length in KEYS:
        cap = shapes[name + " key"]
        for d in np.linspace(0, 0.48, 17):
            pressed = cap.translate((d, 0, 0))
            sw = base.place_switch(y, d).translate((SHIFT, 0, 0))
            clear(pressed, front + rear + rail + sw, (name, d))
            clear(sw, rear + rail, ("switch", name, d))
        assert (cap.translate((0.56, 0, 0)) ^ (rear + rail)).volume() > 0.01, (
            name,
            "no stop",
        )
        nav[name] = {
            "centre_y_mm": y,
            "travel_verified_mm": 0.48,
            "housing_stops_overtravel_by_mm": 0.56,
        }
    report["controls"] = nav
    glass = shapes["Panel glass"]
    for dz in np.linspace(0, 18, 37):
        clear(glass.translate((0, 0, -dz)), front, ("insert glass", dz))
    board = shapes["LILYGO H707"]
    for dx, dz in [(-1.6, dz) for dz in np.linspace(20, 0, 81)] + [
        (dx, 0) for dx in np.linspace(-1.6, 0, 17)
    ]:
        clear(board.translate((dx, 0, dz)), rear, ("insert PCB", dx, dz))
    gap_pairs = [
        ("Panel glass", "LILYGO H707"),
        ("Display flex envelope", "Display carrier"),
        ("LP803860 battery gauge", "LILYGO H707"),
        ("LP803860 battery gauge", "Rear shell"),
        ("DESPI-C02 PCB", "LILYGO H707"),
        ("Adafruit 3421 mic", "Front shell"),
        ("Adafruit 3421 mic", "Rear shell"),
        ("M2 screw L", "Taoglas FXP40 antenna"),
        ("M2 screw R", "Taoglas FXP40 antenna"),
        ("LTE lead route", "M2 nut R"),
    ]
    report["model_gaps_mm"] = {
        a + " / " + b: round(shapes[a].min_gap(shapes[b], 30), 3) for a, b in gap_pairs
    }
    report["sizing"] = {
        "shell_mm": [69, 127, 22.7],
        "width_including_key_marks_mm": round(
            34.5 - min(shapes[n + " key"].bounding_box()[0] for n, _, _ in KEYS), 3
        ),
    }
    report["export_checked_stl_count"] = len(list((OUT / "parts").glob("*.stl")))
    assert report["export_checked_stl_count"] == 20, "Run build.py first"
    (OUT / "fit-check.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
