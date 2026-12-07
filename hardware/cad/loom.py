"""B31 soldered loom. Coordinates in the closed handset frame, in millimetres."""

import json
from collections import defaultdict
from pathlib import Path

import numpy as np
from geometry import M, cable, join

ROUTES = Path(__file__).with_name("loom-routes.json")
# Top view with USB-C to the right; row zero is nearest the crown.
HEADERS = {
    "3V3": (0.25, 0),
    "GND": (0.25, 1),
    "GPIO6": (0.25, 5),
    "GPIO7": (0.25, 6),
    "GPIO15": (0.25, 7),
    "GPIO16": (0.25, 8),
    "GPIO8": (0.25, 9),
    "GPIO44": (30.73, 1),  # RX silkscreen, header underside in the motor loom.
    "KEY_3V3": (30.73, 2),
    "KEY_GND": (30.73, 3),
    "GPIO1": (30.73, 4),
    "GPIO2": (30.73, 5),
}
MIC_PADS = dict(
    zip(
        ("VDD", "GND", "BCLK", "DATA", "WS", "SEL"),
        [(-6.35 + i * 2.54, -49.69) for i in range(6)],
    )
)
AMP_PADS = dict(
    zip(
        ("VIN", "GND", "SD", "GAIN", "DIN", "BCLK", "WS"),
        [(-18.557, -49.42 + i * 2.54) for i in range(7)],
    )
)
AMP_PADS.update({"OUT-": (-5.603, -40.0), "OUT+": (-5.603, -43.50)})
# Position the bare resistors along +X, separated from the battery by insulation.
# Each value has its own pair of terminals in the netlist below.
RESISTORS = {
    "Up 20k": -0.75,
    "Select 10k": -13.25,
    "Down 4k99": -25.75,
    "Pullup 10k": 10.2,
    "Pulldown 39k": 6.2,
}
COLORS = {
    "Talk": "#d7714c",
    "Nav": "#dcad43",
    "Keys ground": "#615d58",
    "Keys 3V3": "#cb5852",
    "Up": "#72a895",
    "Select": "#a78dba",
    "Down": "#77a4bb",
    "Audio 3V3": "#c55050",
    "Audio ground": "#54555d",
    "BCLK": "#699ec0",
    "WS": "#a184b1",
    "Mic data": "#72a58b",
    "Amp DIN": "#c89b5d",
    "Amp SD": "#959bbd",
    "Speaker +": "#dc8469",
    "Speaker -": "#687780",
}
SIGNAL_RADIUS = 0.34  # 0.68 mm finished OD, measure the chosen thin-wall wire
POWER_RADIUS = 0.42
LADDER_Z = 2.15


def pin_locations():
    pts = {"H707 " + n: (x, 47.978 - i * 2.54, 1.22) for n, (x, i) in HEADERS.items()}
    pts.update({"Mic " + n: (x, y, 6.43) for n, (x, y) in MIC_PADS.items()})
    pts.update({"Amp " + n: (x, y, -7.2) for n, (x, y) in AMP_PADS.items()})
    for key, y in [("Talk", 22.5), ("Up", 2.5), ("Select", -10.0), ("Down", -22.5)]:
        # Diagonally opposite tags are different contacts, irrespective of how
        # the symmetrical switch is inserted. Meet the end face of each tag.
        pts[key + " signal"] = (-23.865 + SIGNAL_RADIUS, y - 3.25, 0.15)
        pts[key + " common"] = (-23.865 + SIGNAL_RADIUS, y + 3.25, 4.65)
    for name, y in RESISTORS.items():
        pts[name + " A"] = (-21.05 - SIGNAL_RADIUS, y, LADDER_Z)
        pts[name + " B"] = (-17.35 + SIGNAL_RADIUS, y, LADDER_Z)
    pts.update(
        {
            "Speaker positive": (-31.55, -35.50 + POWER_RADIUS, 0.55),
            "Speaker negative": (-31.55, -35.50 + POWER_RADIUS, -4.25),
        }
    )
    return pts


def connections():
    wires = []

    def add(net, a, b, radius=SIGNAL_RADIUS):
        wires.append((net, a, b, radius))

    add("Talk", "Talk signal", "H707 GPIO1")
    for key, r in [("Up", "Up 20k"), ("Select", "Select 10k"), ("Down", "Down 4k99")]:
        add(key, key + " signal", r + " A")
    for a, b in zip(
        ("Down 4k99", "Select 10k", "Up 20k", "Pulldown 39k"),
        ("Select 10k", "Up 20k", "Pulldown 39k", "Pullup 10k"),
    ):
        add("Nav", a + " B", b + " B")
    add("Nav", "Pullup 10k B", "H707 GPIO2")
    add("Keys 3V3", "Pullup 10k A", "H707 KEY_3V3")
    add("Keys ground", "Pulldown 39k A", "Up common")
    for a, b in [("Down", "Select"), ("Select", "Up"), ("Up", "Talk")]:
        add("Keys ground", a + " common", b + " common")
    add("Keys ground", "Talk common", "H707 KEY_GND")
    for net, pin, mic, amp in [
        ("Audio 3V3", "3V3", "VDD", "VIN"),
        ("Audio ground", "GND", "GND", "GND"),
        ("BCLK", "GPIO6", "BCLK", "BCLK"),
        ("WS", "GPIO7", "WS", "WS"),
    ]:
        add(net, "H707 " + pin, "Mic " + mic)
        add(net, "Mic " + mic, "Amp " + amp)
    # R2 on the SPH0645 PCB straps SELECT to GND through 10 kΩ.
    add("Mic data", "Mic DATA", "H707 GPIO8")
    add("Amp DIN", "Amp DIN", "H707 GPIO15")
    add("Amp SD", "Amp SD", "H707 GPIO16")
    add("Speaker +", "Speaker positive", "Amp OUT+", POWER_RADIUS)
    add("Speaker -", "Speaker negative", "Amp OUT-", POWER_RADIUS)
    return wires


def fitted_path(points):
    """Round changes of direction without moving either solder endpoint."""
    out = [points[0]]
    for a, b, c in zip(points, points[1:], points[2:]):
        a, b, c = np.array(a), np.array(b), np.array(c)
        u, v = a - b, c - b
        amt = min(0.44 * np.linalg.norm(u), 0.44 * np.linalg.norm(v), 1.8)
        l = b + u * amt / np.linalg.norm(u)
        r = b + v * amt / np.linalg.norm(v)
        for t in (0.0, 0.25, 0.5, 0.75, 1.0):
            out.append((1 - t) ** 2 * l + 2 * (1 - t) * t * b + t**2 * r)
    out.append(points[-1])
    return out


def resistors():
    return {
        f"Ladder {name}": (
            M.cylinder(3.7, 1.25, 1.25, 36)
            .rotate((0, 90, 0))
            .translate((-21.05, y, LADDER_Z)),
            "#ae8963",
        )
        for name, y in RESISTORS.items()
    }


def models():
    paths = json.loads(ROUTES.read_text())
    pts = pin_locations()
    groups = defaultdict(list)
    assert set(paths) == {a + " to " + b for _, a, b, _ in connections()}
    for net, a, b, r in connections():
        path = [pts[a], *paths[a + " to " + b], pts[b]]
        groups[net].append(cable(fitted_path(path), r))
    return resistors() | {
        "Loom " + net: (join(wires), COLORS[net]) for net, wires in groups.items()
    }
