"""Export full-size gasket cutting patterns in millimetres from the B31 solids."""

from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np
from handset import assemble


def main():
    parts, _, _ = assemble()
    sheet = ET.Element(
        "svg",
        xmlns="http://www.w3.org/2000/svg",
        width="80mm",
        height="41mm",
        viewBox="0 0 80 41",
    )

    def label(x, y, value, size=2.6):
        ET.SubElement(
            sheet,
            "text",
            x=str(x),
            y=str(y),
            style=f"font: {size}px sans-serif; fill: #202a29",
        ).text = value

    label(3, 5, "B31 speaker rim gasket · print at 100%", 3.4)
    x = 20
    shape = parts["Speaker rim foam"][0].rotate((0, 90, 0))
    mid = (shape.bounding_box()[2] + shape.bounding_box()[5]) / 2
    section = shape.slice(mid)
    x0, y0, x1, y1 = section.bounds()
    paths = []
    for contour in section.to_polygons():
        pts = contour - np.array([(x0 + x1) / 2, (y0 + y1) / 2])
        paths.append(
            "M " + " L ".join(f"{x + u:.3f} {20 - v:.3f}" for u, v in pts) + " Z"
        )
    ET.SubElement(
        sheet,
        "path",
        d=" ".join(paths),
        fill="#e1e7e5",
        stroke="#283936",
        **{"fill-rule": "evenodd", "stroke-width": "0.13"},
    )
    label(x - 7, 35, "Driver rim")
    ET.SubElement(
        sheet,
        "path",
        d="M 60 22 v -2 m 0 1 h 10 m 0 1 v -2",
        fill="none",
        stroke="#283936",
        **{"stroke-width": "0.2"},
    )
    label(60, 26, "10 mm")
    label(3, 39, "Cut one foam ring. Remove the centre.", 2.25)
    output = (
        Path(__file__).resolve().parents[2] / "site/downloads/b31-speaker-gaskets.svg"
    )
    ET.indent(sheet)
    ET.ElementTree(sheet).write(output, encoding="utf-8", xml_declaration=True)


if __name__ == "__main__":
    main()
