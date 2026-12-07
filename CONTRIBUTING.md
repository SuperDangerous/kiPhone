# Contributing

Describe what changes for the child holding the handset. For geometry changes, include the enclosure revision, affected part, assembly clearance, print orientation and a CAD section or photograph. For an interaction change, describe the starting destination, physical key sequence and expected final screen.

## Run the checks

From the repository root:

```sh
python3 tools/check_release.py
c++ -std=c++14 firmware/switch-test/test/navigation.cpp -o /tmp/radio-navigation && /tmp/radio-navigation
c++ -std=c++14 firmware/test/gps.cpp -o /tmp/radio-gps && /tmp/radio-gps
python3 -m unittest discover -s simulator -p "test_*.py"
```

The embedded build instructions are in [firmware](firmware/README.md). The [hardware guide](hardware/README.md) describes the parametric rebuild and fit checks. Use disposable runtime data and synthetic family messages in tests. Report the panel, board revision, switches, printer settings and material for physical results.

Edit the pages and CSS under `site/` directly and follow [DESIGN.md](DESIGN.md) for colour, type and wording. After a CAD change, run `npm run parts` in `tools/viewer/` to re-render the component pictures. To change the 3D viewer, edit `tools/viewer/viewer.js`, then run `npm ci` and `npm run build` inside `tools/viewer/`. Commit the regenerated static bundle with its source. Verify keyboard rotation, zoom, touch interaction, the exterior and transparent layers, the model download, and the static simulator on a narrow screen.

Submit a focused pull request with the checks you ran and any physical checks outstanding. Contributions use the licence of the files they modify. Include upstream provenance for imported assets.
