"""B31 handset. Millimetres; +Y is the crown, +Z is the display."""

import itertools
import math
from pathlib import Path

import geometry as base
import gnss
import haptics
import loom
import manifold3d as md
import numpy as np
import speaker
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
    # Load a DIN 562 M2 square nut from the open inside face. The opposite
    # shell closes the mouth. The flared entry is up in the front print.
    cy = NUT_START + 0.60
    body = pad(x, -56.99, 2.85, 7.8, 4.12, 6.45, 0.95)
    root = pad(x, -55.65, 8.85, 9.7, 7.4, 0.75, 1.6)
    body += M.batch_hull([pad(x, -56.99, 7.40, 7.8, 4.12, 0.04, 0.95), root])
    chamber = box(x, cy, 5.37, 4.60, 1.82, 4.63)
    funnel = M.batch_hull(
        [
            box(x, cy, 2.73, 5.60, 2.65, 0.35),
            box(x, cy, 3.92, 4.60, 1.82, 0.12),
        ]
    )
    body -= chamber + funnel + axial(x, -59.6, AXIS, 1.17, 5.6)
    body -= box(x, -62.05, 5.55, 11.0, 6.0, 6.70)
    nut = box(x, cy, AXIS, 4, 1.20, 4) - axial(x, cy - 0.7, AXIS, 1.015, 1.4)
    return body, nut


def fixture(x):
    collar = box(x, -60.90, AXIS, 7.3, 3.70, 6.75)
    collar += pad(x, -60.95, BACK + 1.92, 7.3, 3.4, AXIS - BACK - 3.70, 0.84)
    collar -= entry(x) + axial(x, -61.1, AXIS, 1.17, 3.0)
    # A backed ramp closes the nut mouth. No horizontal shelf over the LTE foil.
    stop = M.batch_hull(
        [
            pad(x, -60.55, -3.50, 5.7, 2.6, 0.8, 0.7),
            pad(x, -57.48, 2.10, 5.2, 4.2, 0.60, 0.60),
        ]
    )
    stop += pad(x, NUT_START + 0.60, 2.48, 3.8, 1.40, 0.81, 0.42)
    return collar + stop


def new_carrier():
    # All glass-facing surfaces share one print datum; the open frame can
    # lie flat in XY and the board seats grow directly out of that face.
    top = 8.08

    def land(x, y, z, width, length, radius):
        return pad(x, y, z, width, length, top - z, radius)

    carrier = land(0, 53.35, 6.0, 44.4, 2.9, 1.05)
    carrier += land(0, 60.75, 6.82, 34.8, 1.46, 0.70)
    for sign in (-1, 1):
        carrier += land(sign * 21.57, 44.85, 5.28, 1.70, 18.4, 0.72)
        carrier += land(sign * 20.05, 40.5, 7.40, 4.35, 9.5, 0.7)
        elbow = land(sign * 20.55, 53.3, 6.64, 3.2, 2.6, 0.78)
        runner = land(sign * 16.51, 56.35, 6.74, 1.94, 2.0, 0.62)
        carrier += M.batch_hull([elbow, runner])
        carrier += land(sign * 16.51, 58.93, 6.74, 1.94, 4.65, 0.62)
        # Leave the DESPI footprint open for underside components and the ZIF.
        carrier += land(sign * 21.66, 31.9, 6.05, 1.88, 23.8, 0.75)
        carrier += land(sign * 19.95, 21.23, 6.24, 4.65, 1.45, 0.62)
        carrier += land(sign * 19.85, 24.25, 7.42, 4.25, 5.4, 0.7)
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


# Empty key cap is lowered through the open rear this far inboard of rest.
CAP_LOAD_X = 3.30


def switch_bank():
    # A continuous bed keys directly into the floor and sidewall. Four open
    # saddles and the comb behind them support the stationary switch bodies.
    bank = pad(-29.35, 3.1, BACK + 1.0, 8.4, 64.8, 15.9, 1.55)
    for _, y, length in KEYS:
        # Side clearance for the case and separate lanes for bent solder tags.
        bank -= box(-31.23, y, 4.9, 7.92, 6.55, 11.35)
        for side in (-1, 1):
            bank -= box(-25.65, y + side * 3.26, 4.8, 7.45, 2.25, 11.7)
        # Keep the cap-loading well open from above. Its floor sits below
        # the moving flange, and the switch seat is behind the well.
        bank -= box(-32.68, y, 5.70, 9.76, length + 2.35, 13.95)
        # A floor-backed saddle locates the stationary case on three faces.
        # Both side cheeks end before the bent terminals.
        saddle = pad(-29.02, y, -1.80, 1.95, 10.30, 2.50, 0.38)
        saddle -= box(-29.02, y, 1.40, 3.0, 6.50, 4.0)
        bank += saddle
    return bank


def switch_hold_down(y):
    # The front skirt captures the stationary case. This short gusset prints
    # from the face-down bezel and leaves the plunger and solder tags free.
    return M.batch_hull(
        [
            pad(-31.97, y, 6.85, 0.99, 4.45, 1.85, 0.39),
            pad(-30.26, y, 5.74, 2.30, 4.05, 0.36, 0.50),
        ]
    )


def key_stop(y, length):
    # A broad shoulder on the moving cap meets the metal switch case at
    # 0.52 mm. The central recess leaves the tactile plunger free to move.
    shoulder = xr(-31.60, -31.29, y, 2.4, length + 0.82, 5.76, 2.42)
    relief = box(-31.45, y, 2.4, 1.2, 4.25, 8.0)
    return shoulder - relief


AMP_STAKE = (-4.587, -35.45)
AMP_TOP = -6.95
BOARD_PILOT = 1.35
BOARD_SEAT = 0.38


def board_bore(x, y, as_printed):
    # A chamfer starts the screw. The assembled CAD uses the major-diameter
    # envelope only along the driven length. The blind pilot continues below.
    z0 = BOARD_SEAT - 6.2
    bore = cyl(x, y, z0, BOARD_PILOT / 2, 6.4)
    bore += M.cylinder(0.42, BOARD_PILOT / 2, 1.00, 72).translate(
        (x, y, BOARD_SEAT - 0.41)
    )
    if not as_printed:
        bore += cyl(x, y, -4.42, 0.801, 5.0)
    return bore


def amp_stud(as_printed):
    x, y = AMP_STAKE
    stem = cyl(x, y, -8.64, 1.075, (AMP_TOP + (1.50 if as_printed else 0)) + 8.64)
    if not as_printed:
        stem += M.cylinder(0.69, 1.80, 1.35, 72).translate((x, y, AMP_TOP))
    return stem


def assemble(as_printed=False):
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
    for i in base.BOARD_MOUNTS:
        rear += equipment[f"Board support {i}"][0].translate((-SHIFT, 0, 0))
        hx, hy = base.BOARD_HOLES[i - 1]
        rear -= board_bore(hx + 15.90 - SHIFT, hy, as_printed)
        reuse("Board screw " + str(i), -SHIFT)
    for fx, fy, fw, fh in [
        (-26.22, 0, 1.1, 19),
        (14.55, 0, 1.1, 14),
        (-12, -31.85, 16, 1.05),
        (-12, 33.05, 16, 1.05),
    ]:
        rear += pad(fx + 0.40, fy, BACK + 1.25, fw, fh, 2.2, 0.46)
    reuse("LP803860 battery gauge", 0.40)
    reuse("LILYGO H707", -SHIFT)
    amp = equipment["MAX98357A"][0].translate((0.50, 0, 0))
    for name, (x, y) in loom.AMP_PADS.items():
        amp -= cyl(x, y, -9, 0.82 if name.startswith("OUT") else 0.52, 3)
    # Low-profile population of the original mono Adafruit 3006, headerless.
    amp += pad(-13.477, -41.8, -7.0, 3.0, 3.0, 0.90, 0.2)
    add("MAX98357A", amp, equipment["MAX98357A"][1])
    for name in (
        "Panel glass",
        "E-paper active",
        "Display flex envelope",
        "FPC contacts",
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
    mic = equipment["Adafruit 3421 mic"][0].translate((0, 3.65, -0.63))
    for x, y in loom.MIC_PADS.values():
        mic -= cyl(x, y, 5.9, 0.52, 2.4)
    add("Adafruit 3421 mic", mic, equipment["Adafruit 3421 mic"][1])
    # Rear-mounted mic keeps the heel free of wires when the display folds open.
    for x in (-5.85, 5.85):
        rear += M.batch_hull(
            [
                pad(x, -62.15, 1.3, 3.8, 1.9, 4.6, 0.66),
                pad(x, -58.72, 5.30, 3.8, 2.1, 0.60, 0.66),
            ]
        )
    # Short registration bosses in the two real microphone bores. Adhesive
    # film on the shoulders provides axial retention and leaves the port clear.
    for x in (-5.715, 5.715):
        rear += pad(x, -58.28, 5.30, 4.80, 4.45, 0.60, 1.05)
        rear += cyl(x, -57.31, 5.82, 1.02, 1.40)
    rear += M.batch_hull(
        [
            pad(-6.25, -58.72, 3.8, 3.4, 2.4, 2.10, 0.7),
            pad(-6.25, -52.7, 5.08, 3.05, 3.1, 0.82, 0.7),
        ]
    )
    # The component-free mounting ears sit on solid lands. One post forms
    # a head after loading the amplifier. The other only locates the board.
    for y in (-48.15, AMP_STAKE[1]):
        rear += M.batch_hull(
            [
                pad(-4.587, max(y, -43.85), BACK + 1.35, 4.2, 3.1, 0.6, 0.9),
                cyl(-4.587, y, -9.05, 2.1, 0.50),
            ]
        )
    rear += cyl(-4.587, -48.15, -8.64, 1.00, 1.20)
    rear += amp_stud(as_printed)
    rear += pad(-15.90, -39.8, BACK + 1.40, 3.8, 7.2, 1.95, 1.1)
    mic_y = -58.622 + 3.65
    front += cyl(0, mic_y, 8.20, 2.55, 1.12)
    front -= cyl(0, mic_y, 8.0, 0.77, 3.4)
    rear += switch_bank()
    for name, y, length in KEYS:
        rear -= xr(-37, -31.45, y, 2.4, length + 0.58, 5.83, 2.42).translate(
            (SHIFT, 0, 0)
        )
        rear -= xr(-33.20, -31.4, y, 2.4, length + 2.35, 7.18, 3.0).translate(
            (SHIFT, 0, 0)
        )
        front += switch_hold_down(y)
        cap = base.rounded_key(y, length).translate((SHIFT, 0, 0)) + key_stop(y, length)
        # Flat underside and two open reliefs on the hidden flange slide
        # horizontally over the saddle. The visible finger surface is intact.
        cap -= box(-31.70, y, -1.43, 4.05, length + 4, 2.20)
        for side in (-1, 1):
            cap -= box(-31.70, y + side * 4.24, -0.10, 4.05, 2.66, 2.30)
        if name != "Talk":
            cap += mark(y, name)
        add(
            name + " key",
            cap,
            "#e68d51"
            if name == "Talk"
            else ("#d4b481" if name == "Select" else "#94adad"),
        )
        add(name + " switch", base.place_switch(y).translate((SHIFT, 0, 0)), "#5f6361")
    for name in ("Speaker rim foam", "Same Sky speaker"):
        reuse(name, speaker.WALL_X + 32.60)
    # The lower-left vent and USB connector are registered to their component datums.
    sy, sz = -43.0, -1.85
    for dy in (-4.2, 0, 4.2):
        rear -= xr(-36 + SHIFT, -32.35 + SHIFT, sy + dy, sz, 1.74, 6.16, 0.85)
    rear += speaker.rear_ledge()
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
        lug, nut = nut_joint(x)
        front -= box(x, -61.05, 7.0, 8.05, 4.85, 3.85)
        front += lug
        rear += fixture(x)
        rear -= entry(x) + axial(x, BEARING - 0.05, AXIS, 1.17, 3.0)
        add("M2 nut " + label, nut, "#9b9686")
        add("M2 screw " + label, mm2_screw(x), "#929a9c")
    # Break the skirt only across the two heel bearing pads and the USB collar.
    front -= box(33.1, uy, 7.20, 2.7, 16.9, 1.46)

    front -= box(0, 61.05, 7.68, 36.64, 3.2, 2.45)
    for x in TAB_X:
        # The shoe is rigid; its undercut holds the face when the heel is screwed shut.
        tab = crown_tab(x).translate((0, 0, -2.68))
        tab += pad(x, 57.62, 6.44, 7.70, 1.68, 2.98, 0.62)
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
    rear += gnss.shell_mount() + haptics.shell_mount()
    # Swept undercuts can leave isolated sub-nozzle specks at Boolean tangencies.
    bodies = sorted(rear.decompose(), key=lambda s: s.volume(), reverse=True)
    assert all(abs(s.volume()) < 0.0001 for s in bodies[1:])
    rear = bodies[0]
    add("Front shell", front, "#8eb6bf")
    add("Rear shell", rear, "#2c5964")
    p.update(loom.models())
    p.update(gnss.models())
    p.update(haptics.models())
    return p, skin, aperture
