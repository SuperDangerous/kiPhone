# B31 bill of materials

Everything you need to build one kiPhone. Most bought parts are shown as real photos. Their sources and licences are in [CREDITS.md](../site/assets/parts/CREDITS.md). Printed parts, and the few bought parts we have no photo of yet, are rendered from the [CAD assembly](../site/assets/handset.glb). Pictures are not to scale. Rebuild the renders with `npm run parts` in [tools/viewer](../tools/viewer/). It leaves the photos alone.

> [!TIP]
> Not ready to buy? Print the [full mock-up plate](../site/downloads/b31-kit.3mf) first. It includes a printed stand-in for every electronic part, so you and your kids can put a handset together and hold it before anything is ordered.

For a hand-fit prototype, one spool of PLA supplies the whole [editable plate](../site/downloads/b31-kit.3mf). To try the joint and key feel, add the four real switches and the two pairs of closure fasteners from the table. The other components can remain printed gauges during that trial.

## Purchased components

| | Qty | Part | Procurement and fit |
|---|---:|---|---|
| <img src="../site/assets/parts/main-board.webp" width="120" alt=""> | 1 | LILYGO T-SIM7670G-S3, H707 V1.1 | ESP32-S3 cellular main board. The CAD requires a holder-free underside and includes the stock-height solar socket. Match the physical population and USB-C position. [Board documentation](https://wiki.lilygo.cc/products/t-sim-series/t-sim7670g-s3/) |
| <img src="../site/assets/parts/display.webp" width="120" alt=""> | 1 | Good Display GDEY0426T82 | SSD1677 black/white SPI e-paper. Glass 105.33 × 62.37 × 0.926 mm, active area 92.80 × 55.68 mm. Mount in portrait, 480 × 800 pixels. One integral 24 mm FPC with 24 contacts on 0.5 mm pitch. [Panel drawing, p. 5](https://v4.cecdn.yun300.cn/100001_1909185148/GDEY0426T82.pdf#page=5) |
| <img src="../site/assets/parts/adapter.webp" width="120" alt=""> | 1 | Good Display DESPI-C02 | 3.3 V, 24-pin, 0.5 mm pitch adapter, 41 × 22 mm. Use low-profile soldered leads. Check the delivered ZIF, component height, FPC pinout and RESE setting. [Adapter](https://www.good-display.com/product/516.html) |
| <img src="../site/assets/parts/battery.webp" width="120" alt=""> | 1 | Adafruit 2011, protected LP803860 | Factory-terminated single-cell LiPo, nominal 3.7 V, 2000 mAh. Measure actual thickness, protection board and lead exit before fitting. [Pack](https://www.adafruit.com/product/2011) |
| <img src="../site/assets/parts/lte-antenna.webp" width="120" alt=""> | 1 | Taoglas FXP40.07.0085A | Adhesive flexible cellular antenna, approximately 43 × 12 mm, 85 mm coax and MHF I plug. Fits across the inside back near the heel. Check regional bands and the board connector. [Antenna](https://www.taoglas.com/product/fxp40-2g3g-flexible-antenna-2/) |
| <img src="../site/assets/parts/gps-antenna.webp" width="120" alt=""> | 1 | Siretta Echo 27 V2, ECHO27/0.1M/IPEX/S/S/15 | Active GPS L1 patch for the dedicated H707 GPS socket. 15 × 15 × 7.45 mm, 100 mm coax, IPEX first-generation plug. Bonds to the integral rear crown land. [Manufacturer](https://www.siretta.com/products/antennas/echo-27/) · [Farnell 2948820](https://de.farnell.com/siretta/echo27-0-1m-ipex-s-s-15/patch-antenna-1-57542ghz-27dbi/dp/2948820) |
| <img src="../site/assets/parts/vibration-motor.webp" width="120" alt=""> | 1 | Adafruit 1201 vibrating disc | Ø10 × 2.7 mm brushed eccentric motor. Use its adhesive backing or equivalent 0.20 mm film. Red to OUT1, blue to OUT2. [Motor specifications](https://www.adafruit.com/product/1201) |
| <img src="../site/assets/parts/motor-driver.webp" width="120" alt=""> | 1 | Pololu 2990 DRV8838 | 10.16 × 12.70 mm carrier. Solder leads directly and use the headerless mounting seat. [Driver and labeled pinout](https://www.pololu.com/product/2990) |
| <img src="../site/assets/parts/resistor.webp" width="120" alt=""> | 1 | 4.7 kΩ resistor, 0805, e.g. Yageo RC0805FR-074K7L | Holds the driver logic rail low at reset. Solder between the VCC and GND lands. |
| <img src="../site/assets/parts/microphone.webp" width="120" alt=""> | 1 | Adafruit 3421 SPH0645LM4H | I²S microphone breakout. Mount its acoustic port against the front seal. [Microphone](https://www.adafruit.com/product/3421) |
| <img src="../site/assets/parts/amplifier.webp" width="120" alt=""> | 1 | Adafruit 3006 MAX98357A | I²S output amplifier. Omit optional headers and terminal block. [Amplifier](https://www.adafruit.com/product/3006) |
| <img src="../site/assets/parts/speaker.webp" width="120" alt=""> | 1 | Same Sky CMS-15118D-L100 | 15 × 11 × 3 mm wired speaker, 8 Ω, 0.7 W rated. Limit amplifier output to the chosen speaker and qualify listening level. [Drawing](https://www.sameskydevices.com/product/resource/cms-15118d-l100.pdf) |
| <img src="../site/assets/parts/switch.webp" width="120" alt=""> | 4 | Omron B3F-1000 | 6 × 6 mm through-hole switches for Talk, Up, Select and Down. Each switch supplies its own return spring. [Switch family and drawing](https://components.omron.com/us-en/products/switches/B3F) |
| <img src="../site/assets/parts/shell-fasteners.webp" width="120" alt=""> | 2 each | Accu SSCF-M2-6-A2 and PTS A56202 | M2 × 6 socket-head screws and DIN 562 M2 square thin nuts. Supplier limits 3.70–4.00 mm across flats and 0.80–1.20 mm thick. Recessed in the heel, driven with a 1.5 mm hex key. [Screw](https://www.accu.co.uk/metric-cap-head-screws/3792-SSCF-M2-6-A2) · [Nut dimensions](https://www.pts-uk.com/products/nuts/square-nuts/metric-a2/a56202) · [Prototype quantities](https://www.normreich.de/1x-Vierkantmutter-M2-DIN-562-niedrige-Form-A2) |
| <img src="../site/assets/parts/board-screw.webp" width="120" alt=""> | 3 | Minischrauben tpph-vs-1,66-20 | 1.6 × 6 mm Phillips pan-head screws for thermoplastics. Head up to Ø2.8 × 0.85 mm. Drive into the printed pilots at both crown holes and the USB-side heel. Use the specified plastic-thread profile. [Part dimensions and 20-pack](https://minischrauben.com/schrauben-fuer-kunststoffe-mit-linsenkopf-1-6-x-6-mm-ve-20-stueck-tpph-vs-1-66-20) |
| <img src="../site/assets/parts/resistor.webp" width="120" alt=""> | 5 | Yageo MFR-12 axial, 1% | 10 kΩ × 2, 39 kΩ × 1, 20 kΩ × 1, 4.99 kΩ × 1. Sleeve each body and its bare leads. [MFR family dimensions](https://yageogroup.com/content/Resource%20Library/Datasheet/YAGEO-MFR_DATASHEET.pdf) |
|  | 1 set | Leads, foam and mounting supplies | Keyed mating battery harness, fine insulated leads, double-sided closed-cell foam for the speaker rim and mic seal, insulating adhesive film, compliant display pads and removable tape. A small dot of PLA-compatible low-temperature hot melt is an option for the amplifier ear. A provisioned compatible SIM is needed for cellular tests. |

## Printed inventory

| | Count on full plate | Pieces |
|---|---:|---|
| <img src="../site/assets/parts/front-shell.webp" width="120" alt=""> <img src="../site/assets/parts/rear-shell.webp" width="120" alt=""> | 2 | Front and rear shells |
| <img src="../site/assets/parts/keys.webp" width="120" alt=""> <img src="../site/assets/parts/display-carrier.webp" width="120" alt=""> | 5 | Four keys and display carrier |
| | 10 | H707 board, battery, mic, amp, speaker, glass, adapter, GPS patch, coin motor and motor driver gauges |
| | 4 | Rigid switch blanks |
| | 1 | One-layer adhesive-antenna outline |

**22 pieces on one plate.** The [enclosure-only plate](../site/downloads/b31-enclosure.3mf) contains the seven printed parts for a working handset. The remaining fifteen are fit gauges. The speaker bonds directly to the grille on a ledge molded into the rear. One foam ring and the three main-board screws eliminate the separate chamber gasket and three PCB nuts used in the previous revision. The display carrier lifts out for access to the ribbon connector. The two shells incorporate the switch seats, switch hold-downs, captive-nut stops, GPS mount and vibration motor seat.

The [STL archive](../site/downloads/b31-parts.zip) contains the seven working parts, ten component gauges and two alternate grip-trial shells. The four rigid switch blanks and antenna pattern are on the full plate. The [small fit-test plate](../site/downloads/b31-fit-test.3mf) contains two shell sections, a Down key and a speaker gauge. Use steel fasteners for both plates.
