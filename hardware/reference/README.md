# Reference meshes

These four compact NumPy archives contain indexed vertices (millimetres) and triangle faces. They are fixed packaging references for the editable enclosure. The non-board gauges approximate the pack and breakout envelopes. Confirm component placement, maximum heights and connector access on delivered parts.

The H707 envelope incorporates geometry from Xinyuan-LilyGO's **T-SIM7670G-V1.1.stp** under MIT. The conversion removes the stock battery holder for the proposed low-profile assembly. The component positions, transformed gauge, printable assembly and viewer retain the upstream attribution. [Upstream STEP at the reviewed revision](https://github.com/Xinyuan-LilyGO/LilyGo-Modem-Series/blob/fc7cd2a1759eae88c77c5a4b81e24406377e1900/dimensions/esp32s3/T-SIM7670G-V1.1.stp) · [MIT notice](LICENSE-LILYGO.txt)

Reviewed source STEP SHA-256: `796caae19966e55cca7a43ee7558ae2d2a5b3f6e96abe819f40aac7a87506fc4`.

## Flexible circuit and solder pads

The B31 panel is the plain Good Display GDEY0426T82. Its 2023-05-16 mechanical drawing specifies one flexible circuit with an offset neck, 24 contacts and a reinforced terminal. The CAD uses the drawing dimensions for the bound and mating widths, offsets, length, contact pitch, exposed contact size and total reinforced thickness. The jaw shape of the DESPI-C02, the free-film thickness and the installed bend radius are nominal packaging geometry. [Good Display drawing, p. 5](https://v4.cecdn.yun300.cn/100001_1909185148/GDEY0426T82.pdf#page=5)

The soldered loom uses the H707 V1.1 header labels, the original Adafruit 3421 and mono 3006 board pad layouts, and the speaker manufacturer's wired-end drawing. The model omits solder fillets and uses nominal insulation diameters. [H707 pin map](https://raw.githubusercontent.com/Xinyuan-LilyGO/LilyGo-Modem-Series/main/images/product/png/H707-T-SIM7670G-ESP32S3.png) · [Adafruit 3421 PCB](https://github.com/adafruit/Adafruit-I2S-Microphone-Breakout-PCB) · [Adafruit 3006 PCB](https://github.com/adafruit/Adafruit-MAX98357-I2S-Amp-Breakout) · [Same Sky speaker drawing](https://www.sameskydevices.com/product/resource/cms-15118d-l100.pdf)

The original Adafruit 3006 board file has two Ø2.5 mm mounting holes, 12.7 mm apart. The prototype uses an adhesive tack on a supported ear or a heat-formed head at one hole. The stud and head sizes are design targets. The 1.6 × 6 mm main-board screw uses the supplier's maximum head envelope. The printed Ø1.35 mm pilot needs a trial in the chosen filament. [Thermoplastic screw](https://minischrauben.com/schrauben-fuer-kunststoffe-mit-linsenkopf-1-6-x-6-mm-ve-20-stueck-tpph-vs-1-66-20) · [Branson heat staking design guide](https://www.branson.emerson.com/is/content/emerson/en/corporate/branson/documents/thermal-staking-design-guide-pgs.pdf)

## GPS antenna

The Siretta Echo 27 V2 envelope uses its 15 mm ceramic and PCB, 13.7 × 13.2 mm shield, 7.45 mm total stack and 100 mm cable. The H707 product image identifies the GPS port by the SIM tray. The V1.1 STEP supplies its centre and mating height. The right-angle mated plug is a clearance envelope. [Manufacturer drawing, p. 2](https://www.farnell.com/datasheets/4378271.pdf#page=2) · [H707 board guide and antenna-power control](https://github.com/Xinyuan-LilyGO/LilyGo-Modem-Series/blob/fc7cd2a1759eae88c77c5a4b81e24406377e1900/docs/en/esp32s3/sim7670g-s3/README.MD)

## Haptic parts

The 1201 disc uses Adafruit's Ø10 × 2.7 mm dimensions. The Pololu 2990 model uses the 0.4 × 0.5 inch board outline and two 0.1 inch pitch rows on 0.3 inch centres. The CAD reserves 1.6 mm for PCB stock and 2.0 mm for the populated region above it. Measure the actual board, solder and adhesive thickness before bonding. The wire routes describe the seated shape and allow trimming during assembly. [Adafruit 1201](https://www.adafruit.com/product/1201) · [Pololu carrier and connection drawing](https://www.pololu.com/product/2990)
