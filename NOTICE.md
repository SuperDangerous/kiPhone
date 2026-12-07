# Licence scope and attribution

Copyright © 2026 SuperDangerous and contributors.

* Original software in `firmware/`, `simulator/`, `tools/` and the website uses the [MIT licence](LICENSE). The project-authored parts of this notice and the general documentation also use MIT.
* The original CAD, mechanical design sources, fit gauges and manufacturing instructions in `hardware/`, the corresponding drawings, assembly model, product images and print files in `site/` are covered source or exports under [CERN-OHL-P-2.0](licenses/CERN-OHL-P-2.0.txt). Keep this notice and the licence with redistributed hardware designs. The named electronics are referenced components and retain their manufacturers’ marks and rights.
* The LILYGO board geometry embedded in the assembly and gauges comes from the manufacturer’s MIT-licensed mechanical model. See the [source record](hardware/reference/README.md) and [LILYGO MIT notice](hardware/reference/LICENSE-LILYGO.txt).
* The editable 3MF includes Bambu Studio stock profiles. Its [upstream notice](hardware/reference/STUDIO-NOTICE.txt) identifies the source revision and licence.
* The deployed WebGL viewer bundles [three.js](https://github.com/mrdoob/three.js) and its GLTF loader and orbit controls under [MIT](site/assets/THREE-LICENSE.txt). The editable entry point and locked build dependencies are in [tools/viewer](tools/viewer/).
* The website, simulator and test bench use [Instrument Sans](https://github.com/Instrument/instrument-sans) and [Geist Mono](https://github.com/vercel/geist-font), self-hosted under the SIL Open Font License 1.1. Their licences are [Instrument Sans OFL](site/assets/fonts/LICENSE-InstrumentSans.txt) and [Geist Mono OFL](site/assets/fonts/LICENSE-GeistMono.txt).
* Bitmap font tables in the firmware and static simulator derive from DejaVu Sans. The [font licence](firmware/fonts/LICENSE-DejaVu.txt) applies to these tables. See the [firmware notices](licenses/firmware.md) for linked embedded libraries and audio cue provenance.
* The optional local place-name and population dataset is derived from Insee’s municipal population data under the [French Open Licence 2.0](https://www.etalab.gouv.fr/licence-ouverte-open-licence/). The [dataset metadata](simulator/data/source.json) identifies the year, population measure, scope, source URL and checksum.

The public site serves release geometry and demonstration data. Personal voice notes, contacts, provider credentials and private certification material belong in a separate runtime directory.
