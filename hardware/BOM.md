# B31 bill of materials

For a hand-fit prototype, one spool of PLA supplies the whole [editable plate](../site/downloads/b31-kit.3mf). To try the joint and key feel, add the four real switches and the two pairs of closure fasteners from the table. The other components can remain printed gauges during that trial.

## Purchased components

| Qty | Part | Procurement and fit |
|---:|---|---|
| 1 | LILYGO T-SIM7670G-S3, H707 V1.1 | ESP32-S3 cellular main board. The CAD requires a holder-free underside and includes the stock-height solar socket. Match the physical population and USB-C position. [Board documentation](https://wiki.lilygo.cc/products/t-sim-series/t-sim7670g-s3/) |
| 1 | Good Display GDEY0426T82 | SSD1677 black/white SPI e-paper. Glass 105.33 × 62.37 × 0.926 mm, active area 92.80 × 55.68 mm. Mount in portrait, 480 × 800 pixels. [Panel](https://www.good-display.com/product/457.html) |
| 1 | Good Display DESPI-C02 | 3.3 V, 24-pin, 0.5 mm pitch adapter, 41 × 22 mm. Use low-profile soldered leads. Check the delivered ZIF, component height, FPC pinout and RESE setting. [Adapter](https://www.good-display.com/product/516.html) |
| 1 | Adafruit 2011, protected LP803860 | Factory-terminated single-cell LiPo, nominal 3.7 V, 2000 mAh. Measure actual thickness, protection board and lead exit before fitting. [Pack](https://www.adafruit.com/product/2011) |
| 1 | Taoglas FXP40.07.0085A | Adhesive flexible cellular antenna, approximately 43 × 12 mm, 85 mm coax and MHF I plug. Fits across the inside back near the heel. Check regional bands and the board connector. [Antenna](https://www.taoglas.com/product/fxp40-2g3g-flexible-antenna-2/) |
| 1 | Adafruit 3421 SPH0645LM4H | I²S microphone breakout. Mount its acoustic port against the front seal. [Microphone](https://www.adafruit.com/product/3421) |
| 1 | Adafruit 3006 MAX98357A | I²S output amplifier. Omit optional headers and terminal block. [Amplifier](https://www.adafruit.com/product/3006) |
| 1 | Same Sky CMS-15118D-L100 | 15 × 11 × 3 mm wired speaker, 8 Ω, 0.7 W rated. Limit amplifier output to the chosen speaker and qualify listening level. [Drawing](https://www.sameskydevices.com/product/resource/cms-15118d-l100.pdf) |
| 4 | Omron B3F-1000 | 6 × 6 mm through-hole switches for Talk, Up, Select and Down. Each switch supplies its own return spring. [Switch family and drawing](https://components.omron.com/us-en/products/switches/B3F) |
| 2 each | Accu SSCF-M2-6-A2 and HPN-M2-A2 | M2 × 6 socket-head screws and M2 hex nuts, 4 mm across flats. Recessed in the heel, driven with a 1.5 mm hex key. [Screw](https://www.accu.co.uk/metric-cap-head-screws/3792-SSCF-M2-6-A2) · [Nut](https://www.accu.co.uk/hexagon-nuts/7884-HPN-M2-A2) |
| 2 each | Accu SSCF-M1.6-6-A2 and HPN-M1.6-A2 | M1.6 × 6 socket-head screws and 3.2 mm across-flats nuts for the two diagonal board mounts. |
| 5 | 1% resistors | 10 kΩ × 2, 39 kΩ × 1, 20 kΩ × 1, 4.99 kΩ × 1. Three navigation switches share one analog input. |
| 1 set | Leads, seals and mounting consumables | Keyed mating battery harness, fine insulated leads, speaker and mic seals, insulating film, thin compliant pads, removable adhesive tabs. Match actual compressed dimensions during assembly. A provisioned compatible SIM is needed for cellular tests. |

## Printed inventory

| Count on full plate | Pieces |
|---:|---|
| 2 | Front and rear shells |
| 9 | Switch rail, four keys, two nut keepers, speaker cup, display carrier |
| 7 | H707 board, battery, mic, amp, speaker, glass and adapter gauges |
| 4 | Rigid switch blanks |
| 1 | One-layer adhesive-antenna outline |
| 8 | Two heel fit pins with two nut blanks and two PCB fit pins with two nut blanks |

The pins are smooth alignment gauges. Use steel fasteners for a load-bearing or working assembly. The individual STL download contains the two shells, nine fittings, seven main gauges and two alternate grip-trial shells. The 13 small blanks, pins and antenna pattern are included in the editable plate.
