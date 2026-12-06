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


def flex_path(y, z, r, terminal_y):
    # Ribbon wraps at the crown with a straight stiffened terminal.
    straight = 1.205
    pts = [(y, z), (y + straight, z)]
    pts += [
        (y + straight + r * math.sin(a), z - r + r * math.cos(a))
        for a in np.linspace(0.035, np.pi, 45)
    ]
    pts += [(v, z - 2 * r) for v in np.linspace(y + straight - 0.30, terminal_y, 70)]
    pts = np.array(pts)
    lengths = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    tangent = np.gradient(pts, axis=0)
    tangent /= np.linalg.norm(tangent, axis=1)[:, None]
    normals = tangent[:, ::-1] * [-1, 1]
    vertices = []
    for yz, n, t in zip(pts, normals, lengths):
        width = np.interp(t, [0, 9, 16, 24], [31.5, 31.5, 12.5, 12.5])
        thick = 0.30 if t >= lengths[-1] - 3.55 else 0.15
        for sign, face in [(-1, -1), (1, -1), (1, 1), (-1, 1)]:
            vertices.append([-0.085 + sign * width / 2, *(yz + face * n * thick / 2)])
    faces = [[0, 1, 2], [0, 2, 3]]
    for i in range(len(pts) - 1):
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
    register(
        parts, "Display flex envelope", flex_path(56.19, 8.91, 2.175, 41.45), "#c78c42"
    )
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
    for xx, yy in ((-13.8557, 52.6034), (13.8557, -52.9844)):
        x = xx + board_dx
        # A side-loading nut sits beneath the board support plane.
        post = cyl(x, yy, BACK + 1.2, 3.2, (board_dz - 1.20) - (BACK + 1.2))
        nut_z = board_dz - 4.95
        pocket = cyl(x, yy, nut_z, 3.43 / math.sqrt(3), 1.60, 6) + box(
            x - 2.4, yy, nut_z + 0.80, 4.8, 3.43, 1.60
        )
        post -= pocket + cyl(x, yy, board_dz - 6.1, 0.94, 7.5)
        register(parts, "Board support " + str(1 if yy > 0 else 2), post, "#2c5964")
        num = 1 if yy > 0 else 2
        # M1.6 x 6 nominal screw and 3.2 mm across-flats steel nut.
        headbase = board_dz + 0.02
        screw = cyl(x, yy, headbase - 6, 0.80, 6.00) + cyl(x, yy, headbase, 1.50, 1.60)
        screw -= cyl(x, yy, headbase + 0.80, 0.75 / math.cos(math.pi / 6), 1.0, 6)
        nut = cyl(x, yy, nut_z + 0.12, 3.2 / math.sqrt(3), 1.30, 6) - cyl(
            x, yy, nut_z, 0.815, 1.8
        )
        register(parts, "Board screw " + str(num), screw, "#89969c")
        register(parts, "Board nut " + str(num), nut, "#89969c")
    sy, sz = -43.0, -1.85
    spk = xr(-32.30, -29.30, sy, sz, 15, 11, 0.8)
    register(parts, "Same Sky speaker", spk, "#4e585b")
    foam = xr(-32.60, -32.30, sy, sz, 15, 11, 0.8) - xr(
        -33, -32, sy, sz, 13.1, 9.1, 0.6
    )
    register(parts, "Speaker rim foam", foam, "#35393a")
    cup = xr(-32.55, -21.95, sy, sz, 18.55, 14.55, 1.6) - xr(
        -33, -23.40, sy, sz, 15.65, 11.65, 0.88
    )
    cup -= box(-24.4, sy + 7.7, sz, 2.0, 4, 0.95)
    register(parts, "Speaker cup", cup, "#667d81")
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
