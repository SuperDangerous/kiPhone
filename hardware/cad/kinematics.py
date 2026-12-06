"""Common rigid-body opening path in CAD coordinates, in millimetres."""

import math

PIVOT = (0, 60.9, 10.55)
MOBILE = {
    "Front shell",
    "Panel glass",
    "E-paper active",
    "Display flex envelope",
    "Display carrier",
    "DESPI-C02 PCB",
    "DESPI ZIF envelope",
    "DESPI low profile parts",
    "M2 nut L",
    "M2 nut R",
    "Nut keeper L",
    "Nut keeper R",
}


def displacement(angle=0, slide=0, lift=0):
    theta = math.radians(angle)
    float_y = max(0.0, 8.35 * math.sin(theta) - 117 * (1 - math.cos(theta)))
    return (0.0, float_y - slide * math.cos(theta), slide * math.sin(theta) + lift)


def pose(shape, angle=0, slide=0, lift=0):
    offset = displacement(angle, slide, lift)
    return (
        shape.translate(tuple(-p for p in PIVOT))
        .rotate((-angle, 0, 0))
        .translate(tuple(a + b for a, b in zip(PIVOT, offset)))
    )
