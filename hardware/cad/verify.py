"""Audit the assembled CAD and service paths in millimetres. Positive interference is solid volume."""

import json
from itertools import combinations, product

import gnss
import haptics
import loom
import numpy as np
import speaker
import trimesh
from build import FILES
from handset import (
    AMP_STAKE,
    AMP_TOP,
    AXIS,
    BEARING,
    BOARD_PILOT,
    BOARD_SEAT,
    CAP_LOAD_X,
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
    switch_bank,
)
from kinematics import MOBILE, pose


def check_panel_tail(shapes):
    """Measure the exported solid against Good Display's mechanical drawing, p. 5."""
    contacts = shapes["FPC contacts"]
    flex = shapes["Display flex envelope"] + contacts
    glass = shapes["Panel glass"].bounding_box()
    tail_y = flex.bounding_box()[1]
    root = (
        flex ^ box(0, glass[4] + 0.02, glass[5] - 0.5, 65, 0.02, 0.5)
    ).bounding_box()
    tip = (flex ^ box(0, tail_y + 0.04, 4.56, 65, 0.02, 0.5)).bounding_box()
    bare = root[5] - root[2]
    neutral_radius = ((root[2] + root[5]) / 2 - (tip[2] + bare / 2)) / 2
    straight = flex.bounding_box()[4] - bare / 2 - neutral_radius - glass[4]
    assert 1.0 <= straight <= 1.5, "Panel bend start outside Good Display guidance"
    developed = 2 * straight + np.pi * neutral_radius + glass[4] - tail_y
    measured = [
        developed,
        root[3] - root[0],
        glass[3] - root[3],
        tip[3] - tip[0],
        glass[3] - tip[3],
        tip[5] - tip[2],
    ]
    np.testing.assert_allclose(
        measured, [24, 23.50, 17.84, 12.50, 24.85, 0.30], atol=0.005
    )
    pads = sorted([s.bounding_box() for s in contacts.decompose()], reverse=True)
    assert len(pads) == 24
    for i, (x0, y0, z0, x1, y1, _) in enumerate(pads):
        np.testing.assert_allclose(
            [tip[3] - (x0 + x1) / 2, x1 - x0, y0 - tail_y, y1 - y0, z0 - tip[2]],
            [0.50 + i * 0.50, 0.35, 0, 3.15, 0],
            atol=0.001,
        )
    zif = shapes["DESPI ZIF envelope"]
    engagement = zif.bounding_box()[4] - tail_y
    assert 2.1 < engagement < 2.3 and flex.min_gap(zif, 1) > 0.035
    return dict(
        zip(
            (
                "developed_length_mm",
                "root_width_mm",
                "root_offset_mm",
                "terminal_width_mm",
                "terminal_offset_mm",
                "terminal_thickness_mm",
            ),
            np.round(measured, 3),
        )
    ) | {
        "contacts": len(pads),
        "bend_start_from_glass_edge_mm": round(straight, 3),
        "pitch_mm": 0.5,
        "packaging_bend_radius_mm": round(neutral_radius, 3),
        "modeled_socket_insertion_mm": round(engagement, 3),
    }


def check_speaker(shapes, clear):
    rear, front = (shapes[n] for n in ("Rear shell", "Front shell"))
    rim = shapes["Speaker rim foam"]
    wires = shapes["Loom Speaker +"] + shapes["Loom Speaker -"]
    tails = wires ^ box(-31, -35.3, -1.5, 6, 2.4, 14)
    # Include the supplier maximum body, conservative square corners, foam
    # and local pigtails. Lower it clear of the tape, then press toward the grille.
    face_x = speaker.WALL_X + 0.30
    largest = box(face_x + 1.6, -43, -1.85, 3.2, 15.2, 11.2) + rim + tails
    poses = 0
    for preload, dy in product((1.0, 3.0), (-0.10, 0.10)):
        path = [(preload, z) for z in np.linspace(20, 0, 81)]
        path.extend((x, 0) for x in np.linspace(preload, 0, 12))
        for x, z in path:
            clear(largest.translate((x, dy, z)), rear, ("speaker insertion", x, dy, z))
        poses += len(path)
    for dy in (-4.2, 0, 4.2):
        clear(rear, box(-33.7, -43 + dy, -1.85, 2.6, 1.2, 5), ("grille port", dy))
    # The speaker and a tool can both approach from the open side. This
    # clear prism would catch a roof, inboard wall or cap over the driver.
    clear(
        rear + front, box(-26.1, -43, 0.70, 5.9, 15.4, 16.3), "speaker open rear access"
    )
    rim_contact = (rim.translate((-0.02, 0, 0)) ^ rear).volume() / 0.02
    assert rim_contact > 0.99 * rim.volume() / 0.30
    assert (largest.translate((0, 0, -0.16)) ^ rear).volume() > 0.1
    assert (largest.translate((0, -0.50, 0)) ^ rear).volume() > 0.1
    return {
        "maximum_speaker_mm": [15.2, 11.2, 3.2],
        "loading_poses_including_local_tails": poses,
        "open_press_approach_mm": 3.0,
        "rim_open_ports_checked": 3,
        "driver_rim_land_contact_mm2": round(rim_contact, 2),
    }


def main():
    parts, skin, _ = assemble()
    shapes = {name: shape for name, (shape, color) in parts.items()}
    front = shapes["Front shell"]
    rear = shapes["Rear shell"]
    report = {"GDEY0426T82": check_panel_tail(shapes)}

    def clear(a, b, description, tol=0.0001):
        v = (a ^ b).volume()
        assert v < tol, (description, v, (a ^ b).bounding_box())
        return max(0.0, v)

    # Measure the actual print exports. Substituting the assembled rear would
    # silently manufacture a mushroomed stake and oversized screw pilots.
    raw = base.to_solid(trimesh.load_mesh(OUT / "parts/rear.stl"))
    sample = base.to_solid(trimesh.load_mesh(OUT / "fit-test/rear-sample.stl"))
    report["speaker_mount"] = check_speaker(shapes, clear)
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
            hits = rear.ray_cast((xx, y, -13), (xx, y, 10.05))
            assert len(hits) >= 4 and len(hits) % 2 == 0, (xx, y, hits)
            roof.append(hits[-1].position[2] - hits[-2].position[2])
        retention[label] = {
            "interference_at_0.8mm_straight_lift_mm3": round(v, 3),
            "minimum_roof_mm_over_sampled_bearing": round(min(roof), 3),
        }
        assert min(roof) > 1.50
    report["crown_retention"] = retention
    heel = {}
    for x, label in zip(FAST_X, ("L", "R")):
        nut = shapes["M2 nut " + label]
        screw = shapes["M2 screw " + label]
        for dx, dy in product((-0.15, 0.15), repeat=2):
            for dz in np.linspace(0, 12, 49):
                clear(
                    nut.translate((dx, dy, -dz)),
                    front,
                    ("lower square nut", x, dx, dy, dz),
                )
        cy = NUT_START + 0.60
        # The smallest DIN 562 stock also has to catch before a quarter turn.
        small = (
            box(0, 0, 0, 3.70, 0.80, 3.70).rotate((0, 45, 0)).translate((x, cy, AXIS))
        )
        anti_spin = (small ^ front).volume()
        assert anti_spin > 0.05, (x, anti_spin)
        near_screw = join(
            [front, rear, nut, shapes["Adafruit 3421 mic"], shapes["LTE lead route"]]
        )
        for dy in np.linspace(0, 14, 57):
            clear(screw.translate((0, -dy, 0)), near_screw, ("insert screw", x, dy))
        tool = hex_axial(x, -80, AXIS, 1.50, 18.40)
        clear(tool, front + rear + screw, ("driver access", x))
        lug_block = (pose(front, 1) ^ screw).volume()
        assert lug_block > 0.5, (x, lug_block)
        closed_stop = (nut.translate((0, 0, -0.5)) ^ rear).volume()
        assert closed_stop > 0.1, (x, closed_stop)
        # Intersect 0.05 mm past the nominal coplanar lug/cheek bearing face.
        cross = (
            front.translate((0, -0.05, 0)) ^ rear ^ box(x, -59.05, 5.7, 7.32, 0.12, 6.1)
        )
        assert cross.volume() > 0.55, (x, cross.volume())
        heel[label] = {
            "hard_stop_contact_area_estimate_mm2": round(cross.volume() / 0.05, 1),
            "installed_screw_blocks_1deg_opening_mm3": round(lug_block, 2),
            "closed_rear_stops_nut_at_0.5mm_lift_mm3": round(closed_stop, 2),
            "minimum_square_nut_rotation_block_at_45deg_mm3": round(anti_spin, 2),
            "screw_past_nut_mm": round(BEARING + 6 - (NUT_START + 1.20), 2),
        }
    report["heel_joints"] = heel
    cap_path = [(CAP_LOAD_X, z) for z in np.linspace(20, 0, 41)] + [
        (d, 0) for d in np.linspace(CAP_LOAD_X, 0, 45)
    ]
    caps = join([shapes[n + " key"] for n, _, _ in KEYS])
    key_wires = join(
        [
            shapes["Loom " + name]
            for name in ("Talk", "Keys ground", "Up", "Select", "Down")
        ]
    )
    bank = switch_bank()
    assert len(bank.decompose()) == 1
    assert bank.slice(base.BACK + 1.50).area() > 450
    report["switch_mount"] = {
        "floor_root_area_mm2": round(bank.slice(base.BACK + 1.50).area(), 1),
        "cap_loading_poses_per_key": len(cap_path) * 3,
        "switch_drop_poses_per_key": 81,
    }
    nav = {}
    for name, y, _ in KEYS:
        cap = shapes[name + " key"]
        switch = shapes[name + " switch"]
        for dy in (-0.10, 0, 0.10):
            for dx, dz in cap_path:
                clear(cap.translate((dx, dy, dz)), rear, (name, "load cap", dx, dy, dz))
        # Include the seated wire envelope at the solder tags in the drop test.
        tag_wires = key_wires ^ box(-24.6, y, 2.4, 5.2, 9.0, 9.0)
        wired_switch = switch + tag_wires
        for dz in np.linspace(0, 20, 81):
            clear(
                wired_switch.translate((0, 0, dz)),
                rear + caps,
                (name, "lower switch", dz),
            )
        for dx, dy, dz in ((0.12, 0, 0), (0, -0.50, 0), (0, 0.50, 0), (0, 0, -0.12)):
            assert (switch.translate((dx, dy, dz)) ^ rear).volume() > 0.10, (
                name,
                dx,
                dy,
                dz,
            )
        assert (switch.translate((0, 0, 0.50)) ^ front).volume() > 0.10, (name, "lift")
        for d in np.linspace(0, 0.48, 17):
            pressed = cap.translate((d, 0, 0))
            sw = base.place_switch(y, d).translate((SHIFT, 0, 0))
            clear(pressed, front + rear + sw, (name, d))
            clear(sw, rear, ("switch", name, d))
        assert (cap.translate((0.56, 0, 0)) ^ sw).volume() > 0.10, (
            name,
            "cap shoulder",
        )
        nav[name] = {
            "centre_y_mm": y,
            "travel_verified_mm": 0.48,
            "stop_verified_by_mm": 0.56,
        }
    report["controls"] = nav
    glass = shapes["Panel glass"]
    # Tuck the control-side margin under the four hold-downs, then lay the
    # opposite long edge down. The glass and its folded FPC move as one.
    glass_and_flex = glass + shapes["Display flex envelope"] + shapes["FPC contacts"]
    edge_x, _, edge_z = glass.bounding_box()[:3]
    glass_path = (
        [(7, 7, -1.4 - dz) for dz in np.linspace(20, 0, 81)]
        + [(7, dx, -0.2 * dx) for dx in np.linspace(7, 0, 41)]
        + [(angle, 0, 0) for angle in np.linspace(7, 0, 36)]
    )
    for angle, dx, dz in glass_path:
        panel = glass_and_flex.translate((-edge_x, 0, -edge_z)).rotate((0, angle, 0))
        clear(
            panel.translate((edge_x + dx, 0, edge_z + dz)),
            front,
            ("seat display", angle, dx, dz),
        )
    # At the released slicing height, every island in these support-free
    # solids must overlap material from the preceding layer.
    first_contact = {}
    print_solids = {"front": front.rotate((180, 0, 0)), "rear": raw}
    carrier = shapes["Display carrier"]
    assert carrier.min_gap(shapes["Display flex envelope"], 2) > 0.35
    for sign in (-1, 1):
        rail = carrier ^ box(sign * 16.51, 58.90, 7.42, 4, 0.10, 3)
        bounds = rail.bounding_box()
        assert bounds[3] - bounds[0] > 1.90 and bounds[5] - bounds[2] > 1.30
    print_solids["display-carrier"] = carrier.rotate((180, 0, 0))
    print_solids.update(
        {name: shapes[name + " key"].rotate((0, 90, 0)) for name, _, _ in KEYS}
    )
    for name, solid in print_solids.items():
        low, high = solid.bounding_box()[2::3]
        previous = None
        for z in np.arange(low + 0.1, high, 0.2):
            layer = solid.slice(z)
            if previous is None:
                first_contact[name] = round(layer.area(), 2)
            else:
                if name == "display-carrier":
                    assert (layer - previous.offset(0.01)).area() < 0.01
                for island in layer.decompose():
                    if island.area() > 0.025:
                        assert (island ^ previous).area() > 0.005, (
                            "unanchored layer island",
                            name,
                            z,
                        )
            previous = layer
    assert first_contact["display-carrier"] > 400
    report["first_layer_contact_mm2"] = first_contact
    report["panel_loading_poses"] = len(glass_path)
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
    # Nominal screws enter existing H707 STEP bores, with a continuous
    # bearing shoulder below each hole. Compare raw and formed screw bosses.
    board_mounts = []
    bearing_plane = rear.slice(0.37)
    assert len(base.BOARD_MOUNTS) == 3
    for i in base.BOARD_MOUNTS:
        hx, hy = base.BOARD_HOLES[i - 1]
        cx = hx + 15.90 - SHIFT
        bearing = (bearing_plane ^ base.C.circle(2.8, 96).translate((cx, hy))).area()
        assert bearing > 17.5, (i, bearing)
        clear(base.cyl(cx, hy, 0.39, 0.975, 1.16), board, ("PCB through-hole", i))
        # The printed pilot is smaller than the thread major diameter.
        # Check its cylindrical section, blind bottom, and closed boss wall.
        at_depth = raw.slice(BOARD_SEAT - 3.0)
        disk = base.C.circle(3.0, 96).translate((cx, hy))
        open_area = (disk - at_depth).area()
        assert abs(2 * np.sqrt(open_area / np.pi) - BOARD_PILOT) < 0.01
        if i == 2:  # The coupon includes the USB-side heel post.
            sample_pilot = disk - sample.slice(BOARD_SEAT - 3.0)
            assert abs(open_area - sample_pilot.area()) < 0.005
        hits = raw.ray_cast((cx, hy, BOARD_SEAT + 0.1), (cx, hy, base.BACK - 1))
        assert abs(hits[0].position[2] - (BOARD_SEAT - 6.2)) < 0.001
        screw = shapes[f"Board screw {i}"]
        assert screw.bounding_box()[2] - hits[0].position[2] > 1.3
        assert (screw ^ raw).volume() > 2.0
        for dz in np.linspace(0, 9, 19):
            clear(
                shapes[f"Board screw {i}"].translate((0, 0, dz)),
                board + rear,
                ("install board screw", i, dz),
            )
        board_mounts.append(round(bearing, 2))
    # The factory bore is still in the board gauge. Its former post and
    # floor brace must leave open space over the inside heel antenna.
    heel_x, heel_y = base.BOARD_HOLES[3]
    heel_x += 15.90 - SHIFT
    clear(base.cyl(heel_x, heel_y, 0.39, 0.975, 1.16), board, "unused factory hole")
    clear(
        base.cyl(heel_x, heel_y, base.BACK + 1.66, 3.20, 10.50),
        rear,
        "unused heel post",
    )
    clear(box(heel_x, -46.6, -7.10, 3.8, 7.0, 5.5), rear, "removed heel brace")
    report["board_pilot_mm"] = BOARD_PILOT
    report["pcb_mount_bearing_mm2"] = board_mounts
    lengths = {}
    endpoints = loom.pin_locations()
    routes = json.loads(loom.ROUTES.read_text())
    for _, a, b, radius in loom.connections():
        key = a + " to " + b
        points = loom.fitted_path([endpoints[a], *routes[key], endpoints[b]])
        lengths[key] = round(np.linalg.norm(np.diff(points, axis=0), axis=1).sum(), 1)
    report["loom_seated_centreline_mm"] = lengths
    for name, shape in shapes.items():
        if name.startswith(("Ladder ", "Loom ")):
            assert (shape - skin).volume() < 0.0001, name
    # Both auxiliary boards can be lowered onto the pins before the loom is dressed.
    for name in ("Adafruit 3421 mic", "MAX98357A"):
        for dz in np.linspace(0, 8, 17):
            clear(shapes[name].translate((0, 0, dz)), raw, (name, "drop onto pins", dz))
    # The amplifier can be glued with the stud unformed or permanently
    # staked. Try the tool before the cell, main board, antenna and loom go in.
    amp = shapes["MAX98357A"]
    cx, cy = AMP_STAKE
    tool = base.cyl(cx, cy, AMP_TOP + 0.70, 2.45, 28)
    clear(tool, rear + amp, "stake tool on formed post")
    clear(base.cyl(cx, cy, AMP_TOP + 1.51, 2.45, 28), raw + amp, "approach raw post")
    stud_zone = box(cx, cy, AMP_TOP + 1.5, 4, 4, 3)
    exposed = raw ^ stud_zone
    for stock in (raw, sample):
        projecting_post = stock ^ stud_zone
        assert abs(projecting_post.bounding_box()[5] - AMP_TOP - 1.50) < 0.005
        assert abs(projecting_post.volume() - np.pi * 1.075**2 * 1.50) < 0.03
    formed_head = rear ^ stud_zone
    assert abs(exposed.volume() - formed_head.volume()) < 0.03 * exposed.volume()
    for n, body in shapes.items():
        if n != "Rear shell":
            clear(exposed, body, ("unformed adhesive option", n))
    assert (amp.translate((0, 0, 0.20)) ^ rear).volume() > 0.6
    report["amp_stake"] = {
        "bore_mm": 2.5,
        "post_mm": 2.15,
        "proud_mm": 1.5,
        "formed_head_envelope_mm": [3.6, 0.69],
        "clear_tool_diameter_mm": 4.9,
    }
    # Load the rear-mounted items from its open face before fitting the H707.
    patch = shapes["Siretta Echo 27 GPS patch"]
    coax = shapes["GNSS coax and plug"]
    motor = shapes["Adafruit 1201 vibration motor"]
    driver = shapes["Pololu 2990 driver"]
    cell = shapes["LP803860 battery gauge"]
    bare_tray = rear + cell
    for part in (patch, motor, driver):
        for dz in np.linspace(0, 25, 51):
            clear(part.translate((0, 0, dz)), bare_tray, ("drop-in", dz))
    assembly = patch + motor + driver
    for dx, dz in [(-1.6, dz) for dz in np.linspace(20, 0, 41)] + [
        (dx, 0) for dx in np.linspace(-1.6, 0, 9)
    ]:
        clear(board.translate((dx, 0, dz)), assembly, ("seat H707", dx, dz))
    for shape in (patch, coax, motor, driver):
        assert (shape - skin).volume() < 0.0001
    assert len(rear.decompose()) == len(patch.decompose()) == len(coax.decompose()) == 1
    # Positive stock in the original floor below every printed locator.
    for feature in (gnss.shell_mount(), haptics.shell_mount()):
        for island in feature.decompose():
            assert island.slice(haptics.FLOOR - 0.15).area() > 2.0
            assert (island - rear).volume() < 0.0001
    for part in (motor, driver):
        assert abs(part.min_gap(rear, 1) - 0.2) < 0.002
        assert part.min_gap(cell, 10) > 3.0
        assert part.min_gap(board, 10) > 4.0
    shield = gnss.shield_land(-10.65)
    assert abs(patch.min_gap(shield, 1) - 0.20) < 0.002
    report["haptics"] = {
        "motor_to_battery_mm": round(motor.min_gap(cell, 10), 2),
        "driver_to_battery_mm": round(driver.min_gap(cell, 10), 2),
        "motor_to_H707_mm": round(motor.min_gap(board, 10), 2),
        "driver_to_H707_mm": round(driver.min_gap(board, 10), 2),
        "rear_film_allowance_mm": 0.20,
        "drop_in_positions_per_component": 51,
    }
    # The metal shield lands on the shelf first. A small negative Z motion
    # must engage it, while the ceramic directly above the floor stays clear.
    assert (patch.translate((0, 0, -0.05)) ^ rear).volume() > 0.6
    ceramic_floor_gap = patch.bounding_box()[2] - haptics.FLOOR
    assert abs(ceramic_floor_gap - 0.40) < 0.002
    trace = gnss.coax_path()
    v = np.diff(trace, axis=0)
    a, b = v[:-1], v[1:]
    denom = np.maximum(2 * np.linalg.norm(np.cross(a, b), axis=1), 1e-12)
    radii = (
        np.linalg.norm(a, axis=1)
        * np.linalg.norm(b, axis=1)
        * np.linalg.norm(a + b, axis=1)
        / denom
    )
    wire_length = np.linalg.norm(v, axis=1).sum()
    assert abs(wire_length - 100) < 0.20 and min(radii) > 6.0
    gx, gy, gz = gnss.SOCKET
    socket = board ^ box(gx, gy, gz, 2.1, 2.1, 0.10)
    np.testing.assert_allclose(socket.bounding_box()[5], gz, atol=0.005)
    gap_glass = coax.min_gap(glass, 3)
    assert gap_glass > 0.5
    report["gps_antenna"] = {
        "part": "Siretta ECHO27/0.1M/IPEX/S/S/15 V2",
        "body_mm": np.round(
            np.array(patch.bounding_box()[3:]) - patch.bounding_box()[:3], 2
        ).tolist(),
        "coax_centreline_mm": round(wire_length, 2),
        "smallest_modeled_coax_radius_mm": round(min(radii), 2),
        "coax_to_glass_mm": round(gap_glass, 2),
        "gps_patch_to_lte_foil_edge_gap_mm": round(
            patch.min_gap(shapes["Taoglas FXP40 antenna"], 150), 2
        ),
        "integral_land_to_shield_mm": round(patch.min_gap(shield, 1), 2),
        "patch_insertion_poses": 51,
        "ceramic_lower_edge_to_floor_mm": round(ceramic_floor_gap, 2),
    }
    report["model_gaps_mm"] = {
        a + " / " + b: round(shapes[a].min_gap(shapes[b], 30), 3) for a, b in gap_pairs
    }
    report["sizing"] = {
        "shell_mm": [69, 127, 22.7],
        "width_including_key_marks_mm": round(
            34.5 - min(shapes[n + " key"].bounding_box()[0] for n, _, _ in KEYS), 3
        ),
    }
    exports = set(FILES.values()) | {"adapter-gauge", "rail-front", "rail-rear"}
    for stem in exports:
        assert (OUT / "parts" / (stem + ".stl")).is_file(), ("Run build.py first", stem)
    report["export_checked_stl_count"] = len(exports)
    (OUT / "fit-check.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
