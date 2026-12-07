"""Headerless Pololu 2990 and Adafruit 1201. Assembly coordinates in mm."""

from geometry import box, cable, cyl, pad
from loom import fitted_path, pin_locations

MOTOR_X, MOTOR_Y = 22.4, -4.0
DRIVER_X, DRIVER_Y = 22.2, 18.0
FLOOR = -10.25
PCB_Z = -9.05
PADS = {
    name: (DRIVER_X + side * 3.81, DRIVER_Y + (2 - row) * 2.54)
    for side, labels in [
        (-1, ["GND", "VCC", "EN", "PH", "SLP"]),
        (1, ["GND2", "VIN", "OUT2", "OUT1", "VM"]),
    ]
    for row, name in enumerate(labels)
}


def shell_mount():
    # The disc's adhesive carries the load. A single heel mark locates it
    # without surrounding the motor or trapping its wires.
    root = FLOOR - 0.4
    guide = pad(MOTOR_X, MOTOR_Y - 5.85, root, 4.0, 1.0, 1.10, 0.45)
    # The driver's centre strip supports insulating film between solder rows.
    land = pad(DRIVER_X, DRIVER_Y, root, 4.3, 11.6, PCB_Z - 0.2 - root, 0.8)
    return guide + land


def models():
    disc = cyl(MOTOR_X, MOTOR_Y, FLOOR + 0.2, 5.0, 2.7, 96)
    driver = pad(DRIVER_X, DRIVER_Y, PCB_Z, 10.16, 12.70, 1.6, 0.30)
    for x, y in PADS.values():
        driver -= cyl(x, y, PCB_Z - 0.1, 0.51, 1.82)
    # Conservative populated area between the two 0.1-inch rows.
    driver += pad(DRIVER_X, DRIVER_Y, PCB_Z + 1.59, 4.8, 10.9, 2.0, 0.32)
    parts = {
        "Adafruit 1201 vibration motor": (disc, "#b8c2c1"),
        "Pololu 2990 driver": (driver, "#537c50"),
    }

    # RX and power terminate on the underside of the actual H707 header.
    # Join EN to the switched logic supply. The motor rail stays on 3V3.
    def terminal(name):
        x, y = PADS[name]
        # Dress VCC toward EN, leaving the opposite pad edge for the pulldown.
        return (x, y - 0.24 if name == "VCC" else y, PCB_Z + 1.94)

    def wire(net, points, color):
        parts["Haptic " + net] = (cable(fitted_path(points), 0.32), color)

    headers = pin_locations()
    # (net, driver pad, H707 pad, wire lane X and Z, departure offset X, colour)
    for label, pad_name, header, track, lane_z, offset, color in [
        ("logic", "VCC", "H707 GPIO44", 17.4, -6.4, -0.3, "#e29c46"),
        ("supply", "VIN", "H707 KEY_3V3", 22.8, -4.2, -1.35, "#c65f53"),
        ("ground", "GND2", "H707 KEY_GND", 29.0, -4.7, 1.7, "#555d67"),
    ]:
        x, y = PADS[pad_name]
        hx, hy, _ = headers[header]
        wire(
            label,
            [
                terminal(pad_name),
                (x, y, lane_z - 0.25),
                (x + offset, y, lane_z),
                (track, 27, lane_z),
                (track, hy - 1.8, -5.8),
                (hx, hy, -2.0),
                (hx, hy, 0.14),
            ],
            color,
        )
    x, y = PADS["VCC"]
    bridge = cable(
        fitted_path(
            [terminal("VCC"), (x, y, -6.5), (x, y - 2.54, -6.5), terminal("EN")]
        ),
        0.28,
    )
    parts["Haptic logic"] = (parts["Haptic logic"][0] + bridge, "#e29c46")
    # 0805 pulldown bridges adjacent annuli along the *outside* edge of the
    # logic row. Solder to copper at each end, leaving the VCC hole accessible.
    parts["Haptic 4k7 pulldown"] = (
        box(x - 0.63, y + 1.27, PCB_Z + 1.85, 1.25, 2.0, 0.50),
        "#9c9180",
    )
    for name, pad_name, side, lane, color in [
        ("motor red", "OUT1", -1, 28.1, "#ce6955"),
        ("motor blue", "OUT2", 1, 30.0, "#667f9c"),
    ]:
        x, y = PADS[pad_name]
        wire(
            name,
            [
                (MOTOR_X + side * 0.70, MOTOR_Y + 5.28, -8.65),
                (MOTOR_X + side * 0.70, MOTOR_Y + 7.6, -8.65),
                (lane, 8.7, -8.4),
                (lane, y, -6.7),
                terminal(pad_name),
            ],
            color,
        )
    return parts
