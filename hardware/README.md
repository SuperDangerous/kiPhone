# B31 handset hardware

The 4.26-inch e-paper handset measures **69 × 127 × 22.7 mm**, or 70.31 mm across the tallest key. Four switches sit on a removable rail along the left edge. Two crown tabs and two screws through the bottom hold the enclosure together. The back has a broad flat surface for printing.

- [Editable H2D plate with all 31 pieces](../site/downloads/b31-kit.3mf)
- [Individual STLs, including two grip-trial shells](../site/downloads/b31-parts.zip)
- [Bill of materials](BOM.md) · [Print and assembly instructions](ASSEMBLY.md)
- [Parametric CAD](cad/handset.py) · [Reference-model attribution](reference/README.md)

## Change the design

Use Python 3.12 or later and the pinned dependencies. The release was exercised with Python 3.14. Run these commands from the repository root.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r hardware/requirements.txt
python hardware/cad/build.py
python hardware/cad/verify.py
python hardware/cad/navigation.py
```

`hardware/build/parts/` contains 20 watertight STLs in millimetres, in their assembly coordinates. The GLBs use metres. `hardware/build/handset.glb` is the closed assembly, `open.glb` shows the crown joint and `grip-trial.glb` shows the abbreviated grip. The default artwork shows Ask. To render a firmware screen, run the build with `--screen path/to/frame.png` using a 480 × 800 portrait PNG. Copy the closed model to `site/assets/handset.glb` to update the viewer. `fit-check.json` records mating clearances, control travel, closure interference and dimensions.

`cad/handset.py` defines the enclosure, key rail, joint and final component positions. `cad/geometry.py` contains the reference components and solid-building functions. The CAD origin is at the centre of the plan outline. Positive Y points toward the crown, positive Z toward the display. Changes to purchased-part envelopes belong in `reference/` with their provenance. The source models use triangle-based solid booleans. Screws have nominal shank and nut envelopes for fit checks.

## Rebuild the manufacturing downloads

Run `python hardware/cad/package.py` after building the meshes. It writes the two archives to `hardware/build/downloads/`. The plate build requires Bambu Studio and its installed BBL H2D presets. Pass `--studio /path/to/BambuStudio --profiles /path/to/profiles/BBL` if they are installed outside the standard macOS location. The project embeds the geometry, orientation, plate and object-specific settings. Open it in Studio, choose the specified presets and slice for the actual printer and material.

The original hardware design uses CERN-OHL-P-2.0. The H707 reference includes MIT-licensed LILYGO geometry. Both notices travel with the downloadable models. The editable 3MF also includes the open-source H2D profile data and its AGPL-3.0 notice. [Bambu Studio source and notice](reference/STUDIO-NOTICE.txt). [Hardware licence](../licenses/CERN-OHL-P-2.0.txt) · [LILYGO notice](reference/LICENSE-LILYGO.txt)
