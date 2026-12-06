"""B31 handset. Millimetres; +Y is the crown, +Z is the display."""

import itertools
import math
from pathlib import Path

import geometry as base
import manifold3d as md
import numpy as np
from geometry import C, M, box, cyl, join, pad, rounded_skin, xr
from kinematics import pose
from scipy.interpolate import CubicSpline
from scipy.optimize import brentq

OUT = Path(__file__).resolve().parents[1] / "build"

W, H, BACK, FACE = 69.0, 127.0, base.BACK, base.FACE
SHIFT = (70 - W) / 2
PANEL_Y = 0.0
KEYS = [
    ("Talk", 22.5, 20.0),
    ("Up", 2.5, 8.2),
    ("Select", -10.0, 9.5),
    ("Down", -22.5, 8.2),
]
FAST_X = (-14.1, 14.1)
TAB_X = (-23.10, 23.10)
AXIS = 5.45
BEARING = -60.55
NUT_START = -57.28


def section_x(points, x0, width):
    return (
        C([points], md.FillRule.EvenOdd)
        .extrude(width)
        .transform([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0]])
    )


def axial(x, y, z, r, length, segments=72):
    return M.cylinder(length, r, r, segments).rotate((-90, 0, 0)).translate((x, y, z))


def hex_axial(x, y, z, af, length):
    return axial(x, y, z, af / math.sqrt(3), length, 6)


def mark(y, kind):
    # Raised tactile marks on the outside (-X) face. Y points towards the crown.
    if kind == "Select":
        return (
            M.cylinder(0.43, 0.88, 0.72, 40)
            .rotate((0, -90, 0))
            .translate((-35.88 + SHIFT, y, 2.4))
        )
    direction = 1 if kind == "Up" else -1
    points = [
        C.circle(0.45, 36).translate((y + direction * dy, 2.4 + dz))
        for dy, dz in [(-0.72, -1.15), (0.72, 0), (-0.72, 1.15)]
    ]
    chevron = C.batch_hull(points[:2]) + C.batch_hull(points[1:])
    return chevron.extrude(0.52).transform(
        [[0, 0, 1, -36.27 + SHIFT], [1, 0, 0, 0], [0, 1, 0, 0]]
    )


def mm2_screw(x):
    shaft = axial(x, BEARING, AXIS, 1, 6)
    head = axial(x, BEARING - 2, AXIS, 1.90, 2)
    return head + shaft - hex_axial(x, BEARING - 2.1, AXIS, 1.5, 1.10)


def entry(x):
    # Rolled 0.8 mm entry from bottom skin to a 4.4 mm counterbore.
    arc = [
        (2.2 + 0.8 - 0.8 * math.sin(t), 0.8 - 0.8 * math.cos(t))
        for t in np.linspace(0, np.pi / 2, 18)
    ]
    ring = C([[(0, -2), (3.0, -2), *arc, (2.2, BEARING + H / 2), (0, BEARING + H / 2)]])
    return M.revolve(ring, 96).rotate((-90, 0, 0)).translate((x, -H / 2, AXIS))


def nut_joint(x):
    # The sideways-loaded hex nut sits in a full bearing wall. A sliding cover
    # crosses its insertion slot; the rear cheek traps that cover on closure.
    sign = -np.sign(x)
    body = pad(x, -56.99, 2.85, 7.4, 4.12, 6.45, 1.0)
    root = pad(x, -55.65, 8.85, 9.7, 7.4, 0.75, 1.6)
    body += M.batch_hull([pad(x, -56.99, 7.40, 7.4, 4.12, 0.04, 1.0), root])
    throat = axial(x, -59.6, AXIS, 1.17, 5.6)
    socket = hex_axial(x, NUT_START - 0.13, AXIS, 4.23, 1.87)
    socket += box(x + sign * 2.35, NUT_START + 0.805, AXIS, 4.70, 1.87, 4.23)

    def key_outline(clear=0):
        points = [
            (2.57, -1.60),
            (3.36, -1.18),
            (3.93, -1.18),
            (3.93, 1.18),
            (3.36, 1.18),
            (2.57, 1.60),
        ]
        poly = C(
            [[(x + sign * u, NUT_START + 0.8 + v) for u, v in points]],
            md.FillRule.EvenOdd,
        )
        return poly.offset(clear, circular_segments=24) if clear else poly

    slot = key_outline(0.16).extrude(6.32).translate((0, 0, 2.3))
    keeper = key_outline().extrude(5.44).translate((0, 0, 3.00))
    flange = pad(x + sign * 3.22, NUT_START + 0.80, 2.16, 2.46, 3.40, 0.92, 0.35)
    keeper += flange
    body -= (
        slot
        + socket
        + throat
        + pad(x + sign * 3.22, NUT_START + 0.80, 2.65, 2.75, 3.68, 0.43, 0.4)
    )
    nut = hex_axial(x, NUT_START, AXIS, 4.0, 1.60) - axial(
        x, NUT_START - 0.2, AXIS, 1.015, 2.0
    )
    body -= box(x, -62.05, 5.55, 11.0, 6.0, 6.70)
    return body, nut, keeper


def fixture(x):
    collar = box(x, -60.90, AXIS, 7.3, 3.70, 6.75)
    collar += pad(x, -60.95, BACK + 1.92, 7.3, 3.4, AXIS - BACK - 3.70, 0.84)
    collar -= entry(x) + axial(x, -61.1, AXIS, 1.17, 3.0)
    # Cantilever the keeper stop off the heel wall, above the flexible antenna.
    centre = x - np.sign(x) * 3.22
    stop = M.batch_hull(
        [
            pad(centre, -61.45, -1.05, 2.8, 1.8, 2.75, 0.55),
            pad(centre, -57.75, 0.65, 2.8, 1.65, 1.05, 0.55),
        ]
    )
    return collar + stop


def new_carrier():
    carrier = pad(0, 53.35, 6.0, 44.4, 2.9, 1.6, 1.05)
    carrier += pad(0, 60.46, 7.80, 34.8, 1.55, 0.88, 0.74)
    for sign in (-1, 1):
        carrier += pad(sign * 21.57, 44.85, 5.28, 1.70, 18.4, 2.50, 0.72)
        carrier += pad(sign * 20.05, 40.5, 7.40, 4.35, 9.5, 0.65, 0.7)
        elbow = pad(sign * 20.55, 53.3, 6.84, 3.2, 2.6, 0.96, 0.78)
        runner = pad(sign * 16.82, 56.35, 7.28, 1.34, 2.0, 0.90, 0.62)
        carrier += M.batch_hull([elbow, runner])
        carrier += pad(sign * 16.82, 58.93, 7.28, 1.34, 4.65, 1.4, 0.62)
    return carrier


def crown_tab(x):
    # Thick, non-flexing shoe; rounded nose and concave root blend in YZ section.
    p = [
        (56.82, 9.45),
        (58.75, 9.45),
        (59.02, 8.70),
        (59.18, 8.35),
        (59.43, 8.16),
        (59.77, 8.10),
        (60.79, 8.10),
        (61.10, 8.03),
        (61.40, 7.85),
        (61.64, 7.58),
        (61.65, 7.23),
        (61.50, 6.96),
        (61.15, 6.76),
        (60.84, 6.68),
        (58.95, 6.68),
        (58.40, 6.75),
        (57.9, 6.98),
        (57.48, 7.4),
        (57.34, 8.15),
        (57.08, 8.64),
        (56.82, 8.76),
    ]
    return section_x(p, x - 3.85, 7.70)


def switch_mount(y, length):
    cradle = box(-26.88, y, 1.07, 1.49, 4.0, 8.05)
    for s in (-1, 1):
        cradle += box(-30.40, y + s * 3.68, 0.64, 2.20, 1.05, 5.62)
    cradle += box(-29.65, y, -2.64, 8.15, 9.45, 2.72)
    cradle += box(-29.10, y, -1.30, 4.7, 6.35, 1.16)
    for s in (-1, 1):
        offset = y + s * (length / 2 - 0.65)
        # For short caps the end stop must sit above/below the switch body.
        if length >= 9.4:
            cradle += box(-30.64, offset, 0.23, 1.8, 1.65, 5.6)
            cradle += box(-31.70, offset, -2.9, 3.8, 1.65, 1.4)
        else:
            cradle += box(-31.02, y + s * 4.32, 0.23, 1.02, 1.02, 5.12)
            cradle += box(-31.60, y + s * 4.32, -2.50, 2.1, 1.05, 1.80)
    cradle += M.batch_hull(
        [
            pad(-30.15, y, BACK + 1.15, 7.3, 11.8, 0.15, 1.3),
            pad(-29.95, y, -3.22, 7.15, 9.25, 0.25, 1.05),
        ]
    )
    return cradle.translate((SHIFT, 0, 0))


def assemble():
    equipment = base.electronics()
    p = {}

    def add(name, s, col):
        base.register(p, name, s, col)

    def reuse(name, dx=0, dy=0, dz=0):
        add(name, equipment[name][0].translate((dx, dy, dz)), equipment[name][1])

    skin = rounded_skin(W, H, 11.8, BACK, FACE, 3.30)
    inner = rounded_skin(W - 3.5, H - 3.5, 10.05, BACK + 1.65, FACE - 1.65, 2.1)
    rim_z, land = 6.75, 8.92
    rear = skin.trim_by_plane((0, 0, -1), -9.92) - inner.trim_by_plane(
        (0, 0, -1), -rim_z
    )
    # The bezel is a separate inset tray. The lower skirt is 2.0 mm deep along the rails.
    lower_w, lower_h = 65.0, H - 4.1
    face_w, face_h = 66.62, H - 2.56
    lower = pad(0, 0, 6.86, lower_w, lower_h, 2.07, 9.65) - pad(
        0, 0, 6.7, 62.94, lower_h - 2.15, 2.74, 8.63
    )
    flange = pad(0, 0, land, face_w, face_h, 2.5, 10.46)
    front = (lower + flange) ^ skin
    bore = pad(0, 0, rim_z - 0.1, lower_w + 0.50, lower_h + 0.50, 5.5, 9.90)
    mouth = pad(0, 0, land, face_w + 0.46, face_h + 0.46, 5.5, 10.69)
    rear -= bore.trim_by_plane((0, 0, 1), rim_z) + mouth
    # Capture the fixed board support datum; the larger radius clips the stock floor roll.
    support_floor = base.rounded_skin(
        70, 136, 11.8, BACK, FACE, 3.3
    ) - base.rounded_skin(66.5, 132.5, 10.05, BACK + 1.65, FACE - 1.65, 2.1)
    for i, (bx, by) in enumerate(((2.0443, 52.6034), (29.7557, -52.9844)), 1):
        st = (support_floor + equipment[f"Board support {i}"][0]) ^ cyl(
            bx, by, BACK + 1.57, 3.22, 13.2
        )
        rear += st.translate((-SHIFT, 0, 0))
        for label in ("Board screw ", "Board nut "):
            reuse(label + str(i), -SHIFT)
    for fx, fy, fw, fh in [
        (-26.22, 0, 1.1, 19),
        (14.55, 0, 1.1, 14),
        (-12, -31.85, 16, 1.05),
        (-12, 33.05, 16, 1.05),
    ]:
        rear += pad(fx + 0.40, fy, BACK + 1.25, fw, fh, 2.2, 0.46)
    reuse("LP803860 battery gauge", 0.40)
    reuse("LILYGO H707", -SHIFT)
    reuse("MAX98357A", 0.50, 0)
    for name in (
        "Panel glass",
        "E-paper active",
        "Display flex envelope",
        "DESPI-C02 PCB",
        "DESPI low profile parts",
        "DESPI ZIF envelope",
    ):
        reuse(name, dy=PANEL_Y)
    glass_y = 3.525 + PANEL_Y
    front -= pad(0, glass_y, 6.0, 62.97, 105.93, 3.61, 0.35)
    front -= pad(0, 57.85 + PANEL_Y, 6.0, 33.2, 6.35, 3.45, 1.1)
    aperture = pad(0, PANEL_Y, 8.35, 56.35, 93.5, 3.6, 0.56)
    front -= aperture + M.batch_hull(
        [
            pad(0, PANEL_Y, 9.90, 56.35, 93.5, 0.02, 0.56),
            pad(0, PANEL_Y, FACE + 0.05, 57.58, 94.73, 0.02, 1.17),
        ]
    )
    add("Display carrier", new_carrier(), "#8e9d99")
    # Move the microphone away from the heel wall and lower it beneath the inactive glass margin.
    reuse("Adafruit 3421 mic", dy=3.65, dz=-0.63)
    # Rear-mounted mic keeps the heel free of wires when the display folds open.
    for x in (-5.85, 5.85):
        rear += M.batch_hull(
            [
                pad(x, -62.15, 1.3, 3.8, 1.9, 4.6, 0.66),
                pad(x, -58.72, 5.30, 3.8, 2.1, 0.60, 0.66),
            ]
        )
    mic_y = -58.622 + 3.65
    front += cyl(0, mic_y, 8.20, 2.55, 1.12)
    front -= cyl(0, mic_y, 8.0, 0.77, 3.4)
    rail = pad(-28.45, 2.1, -4.13, 5.75, 67.1, 1.52, 1.38)
    cap_slots = []
    for name, y, length in KEYS:
        rear -= xr(-37, -31.45, y, 2.4, length + 0.58, 5.83, 2.42).translate(
            (SHIFT, 0, 0)
        )
        rear -= xr(-33.20, -31.4, y, 2.4, length + 2.35, 7.18, 3.0).translate(
            (SHIFT, 0, 0)
        )
        cradle = switch_mount(y, length)
        rail += cradle.trim_by_plane((0, 0, 1), -4.13)
        rear += M.batch_hull(
            [
                pad(-29.65, y, BACK + 1.15, 7.3, 11.8, 0.22, 1.3),
                pad(-29.45, y, -4.43, 6.6, 8.7, 0.22, 1.05),
            ]
        )
        cap = base.rounded_key(y, length).translate((SHIFT, 0, 0))
        if name != "Talk":
            cap += mark(y, name)
        cap_slots.append(
            cap.project()
            .offset(0.13, circular_segments=24)
            .extrude(24)
            .translate((0, 0, -12))
        )
        add(
            name + " key",
            cap,
            "#e68d51"
            if name == "Talk"
            else ("#d4b481" if name == "Select" else "#94adad"),
        )
        add(name + " switch", base.place_switch(y).translate((SHIFT, 0, 0)), "#5f6361")
    # A single removable cassette carries every switch seat and cap stop.
    # Pins locate it on broad feet. The inset face captures both upper pads.
    for y in (-30.0, 35.0):
        bottom = pad(-29.5, y, -4.13, 6.52, 3.8, 1.60, 0.90)
        tower = pad(-31.84, y, 5.2, 1.34, 3.5, 1.43, 0.57)
        rail += M.batch_hull([bottom, tower]) - join(cap_slots).translate((0.57, 0, 0))
        rear += M.batch_hull(
            [
                pad(-30.0, y, BACK + 1.4, 6.5, 5.1, 0.3, 1.0),
                pad(-29.52, y, -4.45, 6.5, 4.0, 0.32, 0.88),
            ]
        )
        rear += cyl(-28.60, y, -4.40, 1.15, 2.95)
        rail -= cyl(-28.60, y, -4.40, 1.40, 3.55)
    rail = rail.trim_by_plane((1, 0, 0), -32.51) - join(cap_slots)
    add("Switch rail", rail, "#b3c5bf")
    for name in ("Speaker cup", "Speaker rim foam", "Same Sky speaker"):
        reuse(name, SHIFT)
    # The lower-left vent and USB connector are registered to their component datums.
    sy, sz = -43.0, -1.85
    for dy in (-4.2, 0, 4.2):
        rear -= xr(-36 + SHIFT, -32.35 + SHIFT, sy + dy, sz, 1.74, 6.16, 0.85)
    seat = xr(-33.52, -32.60, sy, sz, 17.4, 13.4, 1.1) - xr(
        -34, -32, sy, sz, 13.1, 9.1, 0.8
    )
    rear += seat.translate((SHIFT, 0, 0))
    uy, uz, nose = 2.13, 3.28, 33.29 - SHIFT
    plug = xr(nose - 0.10, 36, uy, uz, 13, 6.7, 2.4)
    rear -= xr(32.5 - SHIFT, 36, uy, uz, 13, 6.7, 2.4)
    rear += xr(nose - 0.63, 34.55 - SHIFT, uy, uz, 16, 8.9, 2.5) - xr(
        nose - 0.72, 35, uy, uz, 9.22, 3.96, 0.28
    )
    rear -= plug
    front -= plug
    reuse("Taoglas FXP40 antenna", dy=4.55)
    points = np.array(
        [
            [14.43 - SHIFT, -53.82, 3.85],
            [10, -52.0, 4.7],
            [4, -48, 5.1],
            [-6, -42, 4.8],
            [-13, -45, 2],
            [-18, -50, -1.0],
            [-15.3, -53.5, -4.6],
            [-7, -54.4, -5.7],
            [3, -54.7, -6.8],
            [12.2, -52.7, -8.4],
            [15.5, -54.0, -9.0],
            [11, -55.45, -9.35],
        ]
    )

    def curve(scale):
        c = points.copy()
        c[2:5, 1] += scale * np.array([0.50, 1, 0.50])
        chord = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
        return CubicSpline(chord, c)(np.linspace(0, chord[-1], 120))

    path = curve(
        brentq(
            lambda a: np.linalg.norm(np.diff(curve(a), axis=0), axis=1).sum() - 85,
            -6,
            18,
        )
    )
    add("LTE lead route", base.cable(path, 0.565), "#575449")
    for x, label in zip(FAST_X, ("L", "R")):
        lug, nut, keeper = nut_joint(x)
        front -= box(x, -61.05, 7.0, 8.05, 4.85, 3.85)
        front += lug
        rear += fixture(x)
        rear -= entry(x) + axial(x, BEARING - 0.05, AXIS, 1.17, 3.0)
        add("M2 nut " + label, nut, "#9b9686")
        add("M2 screw " + label, mm2_screw(x), "#929a9c")
        add("Nut keeper " + label, keeper, "#b79465")
    # Break the skirt only across the two heel bearing pads and the USB collar.
    front -= box(33.1, uy, 7.20, 2.7, 16.9, 1.46)

    front -= box(0, 61.05, 7.68, 36.64, 3.2, 2.45)
    for x in TAB_X:
        # The shoe is rigid; its undercut holds the face when the heel is screwed shut.
        tab = crown_tab(x).translate((0, 0, -1.78))
        tab += pad(x, 57.62, 7.34, 7.70, 1.68, 2.08, 0.62)
        # Clear the rear bridge under the upper flange, retaining the visible bezel.
        front -= box(x, 60.05, 7.24, 11.38, 6.40, 3.36)
        front += tab
        block = pad(x, 60.15, 3.05, 10.65, 5.20, 5.74, 1.04)
        # Local swept cut for the sliding and rotating shoe, with controlled clearance.
        cutter = tab.minkowski_sum(M.sphere(0.26, 16))
        poses = [pose(cutter, a) for a in range(0, 17, 2)]
        poses.extend(pose(cutter, 16, d) for d in (1, 2, 3, 4, 5.2))
        swept = join([M.batch_hull([a, b]) for a, b in itertools.pairwise(poses)])
        rear += block ^ skin
        rear -= swept
        # Square off the thin entry feather left by the swept shoe. The roof
        # starts behind this plane with a finite, printable leading thickness.
        rear -= box(x, 58.5, 8.48, 8.62, 4.0, 2.52)
    # A shallow lead-in frees the face flange where it rotates across the crown seat.
    top_relief = section_x(
        [(59.3, 8.92), (63.7, 8.20), (63.7, 10.5), (59.3, 10.5)], -35, 70
    )
    rear -= top_relief ^ pad(0, 0, 7.9, face_w + 0.46, face_h + 0.46, 3.0, 10.69)
    # Round both edges of the exposed rear rim. Clipping the tall rim at the
    # shell roll alone would leave a knife edge where the two curves meet.
    rim_levels = [
        (8.98, 0.332),
        (9.03, 0.37),
        (9.09, 0.41),
        (9.15, 0.465),
        (9.20, 0.54),
        (9.23, 0.62),
        (9.24, 0.67),
    ]
    rings = [pad(0, 0, z, W - 2 * d, H - 2 * d, 0.001, 11.8 - d) for z, d in rim_levels]
    cap_envelope = box(0, 0, -30.0, 80.0, 145.0, 77.963)
    cap_envelope += join([M.batch_hull([a, b]) for a, b in itertools.pairwise(rings)])
    rear = rear ^ cap_envelope
    inner_rings = []
    for a in np.linspace(0, np.pi / 2, 11):
        grow = 0.16 * (1 - math.cos(a))
        inner_rings.append(
            pad(
                0,
                0,
                9.08 + 0.16 * math.sin(a),
                face_w + 0.46 + 2 * grow,
                face_h + 0.46 + 2 * grow,
                0.01,
                10.69 + grow,
            )
        )
    rear -= join([M.batch_hull([a, b]) for a, b in itertools.pairwise(inner_rings)])
    # Swept undercuts can leave isolated sub-nozzle specks at Boolean tangencies.
    bodies = sorted(rear.decompose(), key=lambda s: s.volume(), reverse=True)
    assert all(abs(s.volume()) < 0.0001 for s in bodies[1:])
    rear = bodies[0]
    add("Front shell", front, "#8eb6bf")
    add("Rear shell", rear, "#2c5964")
    return p, skin, aperture
