"""Assembly datums, enclosure primitives and packaging models. Dimensions are millimetres."""

import math
from itertools import pairwise
from pathlib import Path

import manifold3d as md
import numpy as np
import trimesh

HERE = Path(__file__).resolve().parent
M, C = md.Manifold, md.CrossSection
BACK, FACE = -11.9, 10.8
# Centres of the four 2.0 mm plated holes in the H707 STEP, PCB-local XY.
BOARD_HOLES = (
    (-13.8557, 52.6034),
    (13.8557, -52.9844),
    (13.8557, 52.6034),
    (-13.8557, -52.9844),
)
# Use both USB-side holes and the opposite crown hole. Leave the fourth
# factory hole empty above the heel antenna and its coax connection.
BOARD_MOUNTS = (1, 2, 3)


def box(x, y, z, w, h, d):
    return M.cube((w, h, d), True).translate((x, y, z))


def rr(w, h, r):
    return C.square((w - 2 * r, h - 2 * r), True).offset(r, circular_segments=96)


def pad(x, y, z, w, h, d, r):
    return rr(w, h, r).extrude(d).translate((x, y, z))


def cyl(x, y, z, r, h, n=72):
    return M.cylinder(h, r, r, n).translate((x, y, z))


def xr(x0, x1, y, z, w, h, r):
    return (
        rr(w, h, r)
        .extrude(x1 - x0)
        .transform([[0, 0, 1, x0], [1, 0, 0, y], [0, 1, 0, z]])
    )


def join(shapes):
    return M.batch_boolean(shapes, md.OpType.Add)


def rounded_skin(w, h, r, z0, z1, roll):
    # Constant-radius cross sections rolled into the two planar faces.
    levels = [
        (z0 + roll * (1 - math.cos(a)), roll * (1 - math.sin(a)))
        for a in np.linspace(0, np.pi / 2, 13)
    ]
    levels += [(z1 - (z - z0), s) for z, s in levels[::-1]]
    rings = [pad(0, 0, z, w - 2 * s, h - 2 * s, 0.001, r - s) for z, s in levels]
    return join([M.batch_hull([a, b]) for a, b in pairwise(rings)])


def mesh(s):
    data = s.to_mesh()
    m = trimesh.Trimesh(data.vert_properties[:, :3], data.tri_verts, process=True)
    m.update_faces(m.nondegenerate_faces(height=1e-8))
    m.remove_unreferenced_vertices()
    return m


def to_solid(m):
    return M(
        md.Mesh(
            np.ascontiguousarray(m.vertices, np.float32),
            np.ascontiguousarray(m.faces, np.uint32),
        )
    )


def rounded_key(y, length):
    cap = xr(-35.42, -33.95, y, 2.4, length, 5.25, 2.15)
    crown = xr(-35.94, -35.4, y, 2.4, length - 0.9, 4.35, 1.8)
    return (
        M.batch_hull([cap, crown])
        + xr(-34.10, -32.72, y, 2.4, length, 5.25, 2.15)
        + xr(-33.15, -32.07, y, 2.4, length + 1.65, 6.45, 2.65)
    )


def flex_edges(t):
    """GDEY0426T82 front view, crown up. Pin 1 is nearest +X."""
    right = 62.37 / 2 - np.interp(t, [13.60, 16.43], [17.84, 24.85])
    left = 62.37 / 2 - np.interp(t, [14.89, 16.43], [17.84 + 23.50, 24.85 + 12.50])
    return left, right


def flex_path(y, z, r, terminal_y):
    # Ribbon wraps at the crown with a straight stiffened terminal.
    straight = (24.0 - math.pi * r - (y - terminal_y)) / 2
    # Parameterise by developed length so the neck, PI and contact end have
    # their own stations. Front view of the drawing is rotated with flex up.
    turn_end = straight + math.pi * r
    stations = np.unique(
        np.r_[
            0,
            straight,
            np.linspace(straight, turn_end, 69),
            turn_end,
            13.60,
            14.89,
            16.43,
            20.449,
            20.45,
            24.0,
        ]
    )
    vertices = []
    for t in stations:
        if t < straight:
            yz, normal = (y + t, z), (0, 1)
        elif t <= turn_end:
            a = (t - straight) / r
            yz = (y + straight + r * math.sin(a), z - r + r * math.cos(a))
            normal = (math.sin(a), math.cos(a))
        else:
            yz, normal = (y + straight - (t - turn_end), z - 2 * r), (0, -1)
        left, right = flex_edges(t)
        # PI builds up on the back only. The copper side stays coplanar as
        # it enters the ZIF; +normal is the contact face after folding.
        back = -0.225 if t >= 20.45 else -0.075
        for x, offset in [(left, back), (right, back), (right, 0.075), (left, 0.075)]:
            vertices.append([x, *(np.array(yz) + offset * np.array(normal))])
    faces = [[0, 1, 2], [0, 2, 3]]
    for i in range(len(stations) - 1):
        for j in range(4):
            a = 4 * i + j
            b = 4 * i + (j + 1) % 4
            faces.extend([[a, a + 4, b], [b, a + 4, b + 4]])
    a = len(vertices) - 4
    faces.extend([[a, a + 2, a + 1], [a, a + 3, a + 2]])
    m = trimesh.Trimesh(vertices, faces)
    m.fix_normals()
    return to_solid(m)


def cable(points, r):
    balls = [M.sphere(r, 16).translate(p) for p in points]
    return join([M.batch_hull([a, b]) for a, b in pairwise(balls)])


def register(parts, name, part, color):
    assert part.status() == md.Error.NoError and not part.is_empty(), name
    parts[name] = (part, color)


def rounded(w, l, r, z, h, u=0, v=0):
    shape = C.square((w - 2 * r, l - 2 * r), True).offset(r, circular_segments=56)
    return shape.extrude(h).translate((u, v, z))


def post(u, v, z, r, h, r2=None):
    return M.cylinder(h, r, r if r2 is None else r2, 40).translate((u, v, z))


def switch(press=0, terminals=True):
    """Omron B3F-1000 external drawing p4. Bent terminals follow the dimensioned
    seating plane, tip pitch and maximum nominal splay. The sealed disc is internal."""
    body = rounded(6, 6, 0.22, 0, 3.5)
    body += post(0, 0, 3.48, 1.75, 0.82 - press)
    if terminals:
        for side in (-1, 1):
            for y in (-2.25, 2.25):
                path = [
                    (2.85, 0.65),
                    (3.24, 0.12),
                    (3.70, -1.18),
                    (3.10, -2.22),
                    (3.25, -3.4),
                ]
                sections = [
                    rounded(0.30, 0.7, 0.07, z, 0.06, side * x, y) for x, z in path
                ]
                for a, b in pairwise(sections):
                    body += M.batch_hull([a, b])
    return body


def place_switch(y, press=0):
    return switch(press).transform([[0, 0, -1, -27.77], [1, 0, 0, y], [0, 1, 0, 2.4]])


def component_envelope(name):
    with np.load(
        HERE.parent / "reference" / (name + ".npz"), allow_pickle=False
    ) as data:
        return M(md.Mesh(data["vertices"], data["faces"]))


def electronics():
    parts = {}
    glass_y = 3.525
    register(
        parts,
        "Panel glass",
        pad(0, glass_y, 8.534, 62.37, 105.33, 0.926, 0.16),
        "#a1a39a",
    )
    register(parts, "E-paper active", box(0, 0, 9.466, 55.68, 92.8, 0.012), "#e8e7d8")
    tail_y = 41.45
    flex = flex_path(56.19, 8.91, 2.2125, tail_y)
    # The 24 exposed faces are flush with the 0.30 mm stiffened terminal.
    # After the return bend they face -Z. Pin 1 is nearest +X.
    fingers = join(
        [
            box(
                62.37 / 2 - 24.85 - 0.5 - i * 0.5,
                tail_y + 3.15 / 2,
                4.420,
                0.35,
                3.15,
                0.020,
            )
            for i in range(24)
        ]
    )
    register(parts, "Display flex envelope", flex - fingers, "#c78c42")
    register(parts, "FPC contacts", fingers, "#e7bf71")
    # ZIF faces the crown; 41 x 22 mm populated side faces the main PCB.
    register(parts, "DESPI-C02 PCB", pad(0, 33.15, 5.62, 41, 22, 1.6, 0.45), "#466c82")
    register(
        parts,
        "DESPI ZIF envelope",
        box(0, 41.85, 4.96, 15.2, 3.55, 1.32) - box(0, 43.25, 4.56, 13.2, 4.0, 0.38),
        "#473e36",
    )
    register(
        parts,
        "DESPI low profile parts",
        box(-11, 32.4, 4.42, 14.4, 12.4, 2.4),
        "#414b53",
    )
    board_dx, board_dz = 15.90, 1.58
    register(
        parts,
        "LILYGO H707",
        component_envelope("h707").translate((board_dx, 0, board_dz)),
        "#518676",
    )
    register(
        parts,
        "LP803860 battery gauge",
        component_envelope("battery").translate((-2.5, 12, 2.10)),
        "#d7ad73",
    )
    for num in BOARD_MOUNTS:
        xx, yy = BOARD_HOLES[num - 1]
        x = xx + board_dx
        # A straight post takes a 1.6 x 6 mm thread-forming screw. The
        # hand-built pilot and its formed-thread envelope share this axis.
        seat = board_dz - 1.20
        post = cyl(x, yy, BACK + 1.2, 3.2, seat - (BACK + 1.2))
        register(parts, "Board support " + str(num), post, "#2c5964")
        # Minischrauben TP pan head, maximum supplier head envelope. The shank
        # shows major diameter. Pitch and Phillips recess are not dimensioned.
        headbase = board_dz
        screw = cyl(x, yy, headbase - 6, 0.80, 6.00) + cyl(x, yy, headbase, 1.40, 0.85)
        slot = box(x, yy, headbase + 0.79, 1.50, 0.30, 0.40)
        screw -= slot + box(x, yy, headbase + 0.79, 0.30, 1.50, 0.40)
        register(parts, "Board screw " + str(num), screw, "#686b69")
    sy, sz = -43.0, -1.85
    spk = xr(-32.30, -29.30, sy, sz, 15, 11, 0.8)
    register(parts, "Same Sky speaker", spk, "#4e585b")
    foam = xr(-32.60, -32.30, sy, sz, 15, 11, 0.8) - xr(
        -33, -32, sy, sz, 13.1, 9.1, 0.6
    )
    register(parts, "Speaker rim foam", foam, "#35393a")
    mx, my = 0, -57.15
    mic = component_envelope("microphone").translate((mx + 16.75, my + 14.2, -1.12))
    register(parts, "Adafruit 3421 mic", mic, "#a16d58")
    amp = component_envelope("amplifier").rotate((0, 90, 0))
    b = np.array(amp.bounding_box()).reshape(2, 3)
    register(
        parts,
        "MAX98357A",
        amp.translate(np.array([-12, -41.8, -7.75]) - b.mean(axis=0)),
        "#80688b",
    )
    # Reserve the stock internal antenna envelope at the heel on the inside back.
    register(
        parts,
        "Taoglas FXP40 antenna",
        pad(0, -57.7, BACK + 1.65, 43, 12.1, 0.15, 0.4),
        "#b08d54",
    )
    return parts
