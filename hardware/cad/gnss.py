"""Siretta Echo 27 V2 crown mount, GPS socket and dressed cable in B31 coordinates."""

import numpy as np
from geometry import M, box, cable, cyl, pad, rounded_skin
from scipy.interpolate import CubicSpline

# The H707 STEP has a 2.00 mm diameter receptacle here, with its top at Z=2.98.
# The H707 V1.1 pin map identifies the receptacle beside the SIM holder as GPS.
SOCKET = (23.94, -9.96, 2.98)
PATCH_X, PATCH_Z = -21.0, -2.35
SHIELD_BACK = 47.025
CABLE_RADIUS = 1.13 / 2


def patch():
    """Vendor section, page 2. Radiating face toward the crown (+Y)."""

    def layer(width, height, start, depth, radius):
        return (
            pad(0, 0, 0, width, height, depth, radius)
            .rotate((-90, 0, 0))
            .translate((PATCH_X, SHIELD_BACK + start, PATCH_Z))
        )

    shield = layer(13.7, 13.2, 0, 2.30, 0.22)
    pcb = layer(15, 15, 2.30, 0.60, 0.16)
    ceramic = layer(15, 15, 2.90, 4.15, 0.36)
    feed = (
        cyl(0, 0, 0, 0.90, 0.4)
        .rotate((-90, 0, 0))
        .translate((PATCH_X, SHIELD_BACK + 7.05, PATCH_Z))
    )
    return shield + pcb + ceramic + feed


def legacy_cradle():
    """Separate tape-in cradle. The curved outside locates against the old rear corner."""
    bottom = -10.05  # 0.20 mm of tape to the flat rear floor.
    foot = pad(-22.0, 51.95, bottom, 22.20, 20.25, 1.75, 1.65)
    cavity = rounded_skin(65.0, 123.0, 9.80, -10.05, 8.95, 2.1)
    foot ^= cavity
    # Clear the crown tab roof above the foot for straight drop-in service.
    foot -= pad(-23.1, 62.0, bottom - 0.2, 11.75, 10.65, 2.25, 0.65)
    # Open a well all the way through the foot. The ceramic edge now sits
    # within 0.1 mm of the original rear floor. Both solder joints stay clear.
    foot -= box(PATCH_X, 50.75, -9.2, 15.6, 8.05, 4.5)
    # Broad shield contact face set back for 0.20 mm compressed insulating tape.
    return foot + shield_land(bottom)


def shield_land(bottom):
    back = SHIELD_BACK - 0.20
    return M.batch_hull(
        [
            pad(PATCH_X, back - 2.30, bottom, 13.2, 4.60, 1.3, 0.65),
            pad(PATCH_X, back - 1.05, -0.75, 12.0, 2.10, 0.85, 0.60),
        ]
    )


def shell_mount():
    # Key the shield to the crown with a broad foot at the floor. The low
    # guides leave both ceramic faces free, including the +X coax exit.
    root = -10.65
    mount = shield_land(root)
    # A shelf under the metal can sets the mounting height while leaving
    # 0.40 mm under the wider ceramic. It never loads the ceramic edge.
    mount += pad(
        PATCH_X, SHIELD_BACK + 0.35, root, 10.0, 2.8, PATCH_Z - 6.6 - root, 0.50
    )
    for sign in (-1, 1):
        x = PATCH_X + sign * 8.52
        mount += M.batch_hull(
            [
                pad(x + sign * 0.25, 50.7, root, 1.92, 4.6, 0.65, 0.65),
                pad(x, 50.7, -8.42, 1.36, 3.2, 0.28, 0.53),
            ]
        )
    return mount


def coax_path():
    # Nominal 100 mm centreline, patch shield to mated plug axis. Controls
    # describe dressing through the handset, not the antenna's factory shape.
    points = np.array(
        [
            [20.34, -9.96, 3.55],
            [10.319, -10.561, 6.786],
            [4.576, -11.104, 7.063],
            [-6.245, -2.674, 6.681],
            [-8.956, 3.92, 5.478],
            [-9.946, 16.417, 7.096],
            [-11.5, 23.502, 3.89],
            [-8.4, 30.32, 0.477],
            [-2.666, 37.059, -1.468],
            [-3.444, 44.797, -2.74],
            [-10.95, 48.87, PATCH_Z],
        ]
    )
    station = np.r_[0, np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]
    curve = CubicSpline(station, points, bc_type=((1, (-1, 0, 0)), (1, (-1, 0, 0))))
    return np.vstack(
        (
            [23.94, -9.96, 3.55],
            curve(np.linspace(0, station[-1], 230)),
            [-14.15, 48.87, PATCH_Z],
        )
    )


def models():
    antenna = patch()
    x, y, z = SOCKET
    # Seated plug envelope includes the metal skirt around the socket, cap and crimp.
    skirt = cyl(x, y, 2.18, 1.30, 0.80) - cyl(x, y, 2.17, 1.07, 0.82)
    cap = cyl(x, y, z, 1.30, 1.04)
    crimp = box(x - 1.50, y, 3.53, 2.02, 1.75, 0.96)
    lead = (cable(coax_path(), CABLE_RADIUS) + skirt + cap + crimp) - antenna
    return {
        "Siretta Echo 27 GPS patch": (antenna, "#ddbd84"),
        "GNSS coax and plug": (lead, "#80734b"),
    }
