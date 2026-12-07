# kiPhone

An open-source, four-button voice messenger with a 4.26-inch e-paper display, cellular modem and 3D-printable enclosure. Its picture menu keeps family messages and spoken questions in separate conversations. The complete B31 fit kit lets you try the hardware with printed electronics gauges before buying the components.

[Explore the handset](https://superdangerous.net/projects/kiphone/) · [Build guide and BOM](https://superdangerous.net/projects/kiphone/build.html) · [Try the simulator](https://superdangerous.net/projects/kiphone/simulator/)

![B31 handset with four tactile side keys and a parent portrait on the screen](site/assets/handset.webp)

## Start here

| To… | Start with |
| --- | --- |
| Build the complete handset | [Seven-part H2D enclosure plate](site/downloads/b31-enclosure.3mf), [bill of materials](hardware/BOM.md) and [assembly instructions](hardware/ASSEMBLY.md) |
| Print a full-scale mock-up | [Complete plate with fifteen electronics gauges](site/downloads/b31-kit.3mf) or [individual STLs](site/downloads/b31-parts.zip) |
| Inspect or modify the enclosure | [Parametric CAD and hardware notes](hardware/) and the [64-body assembly](site/assets/handset.glb) |
| Try the radio on a phone or laptop | [Self-contained browser demo](site/simulator/) |
| Run a local voice relay with real audio | [Simulator and relay](simulator/README.md) |
| Build for an ESP32-S3 board | [B31 USB and LTE firmware](firmware/README.md) and [switch calibration](firmware/switch-test/README.md) |

[Download the B31.1 firmware and print files](https://github.com/SuperDangerous/kiPhone/releases/tag/b31.1).

## Serve the website

From a checkout, run:

```sh
python3 -m http.server 8000 --bind 127.0.0.1 --directory site
```

Open [localhost:8000](http://127.0.0.1:8000/). The website, orbitable model, display assets, print downloads and demonstration run from the files in `site/`. Copy that directory to any static host, including one that serves a subdirectory. Node is only needed when changing the bundled 3D viewer.

## Project status

| B31 reference | Value |
| --- | --- |
| Shell / maximum width over keys | 69 × 127 × 22.7 mm / 70.31 mm |
| E-paper | Good Display GDEY0426T82, 480 × 800 in portrait |
| Board | LILYGO T-SIM7670G-S3 H707 V1.1 |
| Controls | Talk, Up, Select and Down on four Omron B3F-1000 switches |
| Printable fit kit | 22 objects on one H2D plate, 3 h 20 min and 81.6 g PLA in the reference slice |
| Closure | Two upper tabs, locating lip, two bottom M2 × 6 screws with drop-in DIN 562 square nuts |

The rear shell locates the Siretta Echo 27 GPS patch in the crown and a 10 mm notification motor beside the battery. The [two-piece GPS retrofit](site/downloads/b31-gps.3mf) is for earlier rear shells with a bare crown.

CAD checks cover 2,016 part pairs and 273 sampled opening poses. Firmware builds and local voice flows have software tests. Real panel orientation, measured switch voltages under LTE load, battery fit, acoustics and end-to-end carrier delivery need a populated prototype. A live messaging provider needs explicit provisioning.

## Contributing and licences

Use the [contribution guide](CONTRIBUTING.md) to reproduce a change. Original software and general documentation are available under [MIT](LICENSE). The original mechanical designs, manufacturing instructions and their exports are available under [CERN-OHL-P-2.0](licenses/CERN-OHL-P-2.0.txt). See [third-party notices and scope](NOTICE.md) for fonts, datasets, the PCB reference, the viewer and firmware dependencies.
