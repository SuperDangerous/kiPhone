"""Worst-case component corners for the optional GPIO2 three-key resistor ladder."""

import json
from itertools import combinations, product
from pathlib import Path


def voltage(vdd, pullup, pulldown, keys):
    return vdd / (1 + pullup * (1 / pulldown + sum(1 / r for r in keys)))


def study():
    names = {"Up": 20.0, "Select": 10.0, "Down": 4.99}
    rows = {}
    for count in range(4):
        for keys in combinations(names, count):
            label = "+".join(keys) or "Released"
            resistors = [10.0, 39.0, *(names[k] for k in keys)]
            samples = []
            for supply in (0.97, 1.03):
                for shifts in product((0.99, 1.01), repeat=len(resistors)):
                    up, down, *pressed = [r * d for r, d in zip(resistors, shifts)]
                    samples.append(voltage(3.3 * supply, up, down, pressed))
            value = voltage(3.3, *resistors[:2], resistors[2:])
            rows[label] = {
                "nominal_V": round(value, 3),
                "range_V": [
                    round(min(samples) - 0.015, 3),
                    round(max(samples) + 0.015, 3),
                ],
            }
    valid = {"Released", "Up", "Select", "Down"}
    for a, b in combinations(rows, 2):
        if a not in valid and b not in valid:
            continue
        lo, hi = sorted([rows[a]["range_V"], rows[b]["range_V"]])
        assert lo[1] < hi[0], (a, b, lo, hi)
    return rows


if __name__ == "__main__":
    out = Path(__file__).resolve().parents[1] / "build"
    out.mkdir(parents=True, exist_ok=True)
    (out / "navigation-volts.json").write_text(json.dumps(study(), indent=2) + "\n")
