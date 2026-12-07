# B31 handset hardware

<img src="../site/assets/parts/rear-shell.webp" width="220" align="right" alt="The B31 rear shell">

The 4.26-inch e-paper handset measures **69 × 127 × 22.7 mm**, or 70.31 mm across the tallest key. Four switches drop into four saddles printed directly into the left wall and floor. Two crown tabs and two screws through the bottom hold the enclosure together. One foam ring bonds the speaker to the grille. An open ledge locates its frame. The rear shell includes the GPS shield land, a low position mark for the adhesive-backed motor and an adhesive seat for its driver. Three 1.6 × 6 mm thermoplastic screws secure the main board at both crown corners and the USB-side heel corner. Its broad flat back goes on the print bed.

- [Complete enclosure for real electronics, seven pieces on one H2D plate](../site/downloads/b31-enclosure.3mf)
- [Full mock-up including electronics gauges, 22 pieces on one H2D plate](../site/downloads/b31-kit.3mf)
- [GPS retrofit plate for earlier rear shells](../site/downloads/b31-gps.3mf)
- [Individual STLs, including two grip-trial shells](../site/downloads/b31-parts.zip)
- [Mechanical audit](MECHANICAL-AUDIT.md) · [Speaker rim gasket pattern](../site/downloads/b31-speaker-gaskets.svg)
- [Bill of materials](BOM.md) · [Print and assembly instructions](ASSEMBLY.md)
- [Display ribbon flat pattern and installed section](../site/downloads/b31-ribbon.svg)
- [Parametric CAD](cad/handset.py) · [Reference-model attribution](reference/README.md)

## Change the design

Use Python 3.12 or later and the pinned dependencies. The release was exercised with Python 3.14. Run these commands from the repository root.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r hardware/requirements.txt
python hardware/cad/build.py
python hardware/cad/verify.py
python hardware/cad/flex_drawing.py
python hardware/cad/speaker_patterns.py
python hardware/cad/navigation.py
```

`hardware/build/parts/` contains 19 watertight STLs in millimetres, in their assembly coordinates. The GLBs use metres. `hardware/build/handset.glb` is the closed assembly, `open.glb` shows the crown joint and `grip-trial.glb` shows the abbreviated grip. The default artwork shows Ask. The published `site/assets/handset.glb` shows a new message from Mom, `site/simulator/frames/mom-unheard.png`, like the homepage photo, so the website, simulator and model match. To render a firmware screen, run the build with `--screen path/to/frame.png` using a 480 × 800 portrait PNG. Copy the closed model to `site/assets/handset.glb` to update the viewer, then run `npm run parts` in `tools/viewer/` to re-render the component pictures. `fit-check.json` records mating clearances, control travel, closure interference, ribbon dimensions, board bearings and seated wire lengths.

`cad/handset.py` defines the enclosure, integral switch seats, heel joints and final component positions. `cad/geometry.py` contains the reference components and solid-building functions. The CAD origin is at the centre of the plan outline. Positive Y points toward the crown, positive Z toward the display. Changes to purchased-part envelopes belong in `reference/` with their provenance. The source models use triangle-based solid booleans. The installed model uses fastener envelopes and a formed amplifier stake. The STLs and H2D plates use blank screw pilots and a straight amplifier pin ready for adhesive retention or heat staking.

## Rebuild the manufacturing downloads

Run `python hardware/cad/package.py` after building the meshes. It writes the complete plate, seven-piece enclosure, four-piece fit test, two-piece GPS retrofit plate and STL archive to `hardware/build/downloads/`. The plate build requires Bambu Studio and its installed BBL H2D presets. Pass `--studio /path/to/BambuStudio --profiles /path/to/profiles/BBL` if they are installed outside the standard macOS location. The project embeds the geometry, orientation, plate and object-specific settings. Open it in Studio, choose the specified presets and slice for the actual printer and material.

The original hardware design uses CERN-OHL-P-2.0. The H707 reference includes MIT-licensed LILYGO geometry. Both notices travel with the downloadable models. The editable 3MF also includes the open-source H2D profile data and its AGPL-3.0 notice. [Bambu Studio source and notice](reference/STUDIO-NOTICE.txt). [Hardware licence](../licenses/CERN-OHL-P-2.0.txt) · [LILYGO notice](reference/LICENSE-LILYGO.txt)
