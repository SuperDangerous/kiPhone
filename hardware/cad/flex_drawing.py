"""Draw the GDEY0426T82 flat tail at 1:1 and a section through its installed CAD."""

from pathlib import Path

from geometry import box, electronics, flex_edges

OUT = Path(__file__).resolve().parents[2] / "site/downloads/b31-ribbon.svg"


def main():
    components = electronics()
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="146mm" height="84mm" viewBox="0 0 146 84" role="img" aria-labelledby="title desc">',
        '<title id="title">GDEY0426T82 display ribbon</title><desc id="desc">Full-size developed pattern and enlarged section of the B31 display, folded tail and adapter socket. Dimensions in millimetres.</desc>',
        '<rect width="146" height="84" fill="#faf8f1"/>',
        '<g font-family="Helvetica,Arial,sans-serif" fill="#203936">',
    ]

    def label(x, y, value, size=2.6, bold=False, align="start"):
        svg.append(
            f'<text x="{x}" y="{y}" text-anchor="{align}" font-size="{size}" font-weight="{700 if bold else 400}">{value}</text>'
        )

    def line(x1, y1, x2, y2, color="#536b64", dash=False):
        pattern = ' stroke-dasharray="0.8 0.6"' if dash else ""
        svg.append(
            f'<path d="M{x1:.3f} {y1:.3f} L{x2:.3f} {y2:.3f}" fill="none" stroke="{color}" stroke-width="0.20"{pattern}/>'
        )

    label(6, 9.5, "Display ribbon", 5.4, True)
    label(140, 9, "kiPhone B31  /  GDEY0426T82", 3, align="end")
    line(6, 13, 140, 13)
    label(6, 20, "Flat pattern", 3.9, True)
    label(6, 24.5, "Contact face  ·  1:1 at 100% print scale", 2.5)
    label(84, 20, "Installed section", 3.9, True)
    label(84, 24.5, "Centre cut through glass, ribbon and socket", 2.5)
    glass_x, root_y = 40, 56.9
    svg.append(
        f'<rect x="{glass_x - 62.37 / 2}" y="{root_y}" width="62.37" height="5" fill="#dee4db"/>'
    )
    line(glass_x - 62.37 / 2, root_y, glass_x + 62.37 / 2, root_y)
    stations = [0, 13.60, 14.89, 16.43, 24.0]
    pts = [(glass_x + flex_edges(t)[0], root_y - t) for t in stations]
    pts += [(glass_x + flex_edges(t)[1], root_y - t) for t in reversed(stations)]
    svg.append(
        '<polygon points="'
        + " ".join(f"{x:.3f},{y:.3f}" for x, y in pts)
        + '" fill="#d79c5b" stroke="#62442f" stroke-width="0.18"/>'
    )
    contacts = components["FPC contacts"][0]
    for finger in contacts.decompose():
        x0, y0, _, x1, y1, _ = finger.bounding_box()
        svg.append(
            f'<rect x="{glass_x + x0:.3f}" y="{root_y - 24:.3f}" width="{x1 - x0:.3f}" height="{y1 - y0:.3f}" fill="#f3d683"/>'
        )
    label(glass_x + flex_edges(24)[1] + 1.5, root_y - 21.7, "1", 1.8, True)
    for t, width in [(0, 23.5), (24.0, 12.5)]:
        x0, x1 = (glass_x + x for x in flex_edges(t))
        y = 54.4 if t == 0 else 31.7
        line(x0, y, x1, y)
        line(x0, y - 0.65, x0, y + 0.65)
        line(x1, y - 0.65, x1, y + 0.65)
        label((x0 + x1) / 2, y - 0.8, f"{width:.2f}", 2.25, True, "middle")
    line(21, root_y, 21, root_y - 24)
    for y in (root_y, root_y - 24):
        line(20.3, y, 23, y)
    label(20.2, 46, "24.00", 2.4, True, "end")
    label(40, 60.5, "Glass edge", 2.4, align="middle")
    # 2.5x enlarged section. Clip the long panel and board at a common datum.
    scale = 2.5

    def xy(y, z):
        return 84 + (y - 38.8) * scale, 39.5 + (9.5 - z) * scale

    for name, color in [
        ("Panel glass", "#c4d2c8"),
        ("DESPI-C02 PCB", "#6b9396"),
        ("DESPI ZIF envelope", "#475753"),
        ("Display flex envelope", "#ca8642"),
        ("FPC contacts", "#deba69"),
    ]:
        solid = components[name][0] ^ box(0, 49.75, 7, 90, 21.5, 12)
        section = solid.transform([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0]]).slice(0)
        paths = []
        for loop in section.to_polygons():
            pts = [xy(y, z) for y, z in loop]
            paths.append("M" + " L".join(f"{x:.4f} {y:.4f}" for x, y in pts) + " Z")
        svg.append(
            f'<path d="{" ".join(paths)}" fill="{color}" fill-rule="evenodd" stroke="{color}" stroke-width="0.08"/>'
        )
    label(85, 37.3, "Panel glass", 2.5)
    label(136, 35.6, "Fold", 2.5, align="end")
    line(133.5, 36.4, *xy(59.3, 7.7))
    label(85, 58.4, "ZIF socket", 2.5)
    line(89, 55.8, *xy(40.9, 4.52))
    label(122.5, 58.4, "Stiffened tip", 2.5, align="middle")
    line(120, 55.8, *xy(44.6, 4.47))
    label(84, 64.5, "Installed bend radius 2.21 mm (nominal model).", 2.55)
    line(6, 68, 140, 68)
    label(6, 73, "24 contacts  ·  0.50 mm pitch  ·  0.30 mm reinforced tip", 2.8, True)
    label(
        6,
        78,
        "Offsets from the pin 1 glass edge: 17.84 mm at the root and 24.85 mm at the tip.",
        2.48,
    )
    line(127.5, 74, 137.5, 74)
    for x in (127.5, 137.5):
        line(x, 73.2, x, 74.8)
    label(132.5, 78, "10 mm", 2.5, align="middle")
    svg.append("</g></svg>")
    OUT.write_text("\n".join(svg) + "\n")


if __name__ == "__main__":
    main()
