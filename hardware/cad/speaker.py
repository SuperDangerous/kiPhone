"""A floor ledge registers the driver's bottom edge against the flat grille wall."""

from geometry import BACK, pad

WALL_X = -32.75
Y = -43.0


def rear_ledge():
    # The upper surface is 0.11 mm below the nominal frame. The heel stop
    # sets the other datum. Both grow straight out of the sidewall and floor.
    root = BACK + 1.25
    ledge = pad(-31.32, Y, root, 3.70, 17.50, -7.46 - root, 0.55)
    heel_stop = pad(-31.32, -51.36, root, 3.70, 1.05, -5.95 - root, 0.45)
    return ledge + heel_stop
