# Print and assemble the handset

<img src="../site/assets/assembly.webp" width="320" align="right" alt="The kiPhone front opening on its two crown tabs">

This guide takes you from a printed plate to a closed, working handset. Print the [seven-part enclosure plate](../site/downloads/b31-enclosure.3mf) for real electronics, or the [22-part full mock-up](../site/downloads/b31-kit.3mf) to include printed stand-ins for every component. Each layout fits one H2D plate.

- **Time:** about 2 hours of printing and an evening of assembly and wiring.
- **Tools:** fine soldering iron, flush cutters, 1.5 mm hex key, small Phillips driver, tweezers, multimeter and thin insulating tape.
- **Parts:** see the [bill of materials](BOM.md).

### Building with kids

Most of this build is safe and satisfying for children with a grown-up nearby. Kids can sort parts, assemble the full mock-up, fit the keys, seat the speaker and close the shell. They can also flash the firmware and test each key. Grown-ups should handle the soldering, the display flex, the amplifier staking and anything involving the battery.

> [!WARNING]
> Lithium pouch cells can burn if punctured, crushed or shorted. Keep the battery disconnected until section 5, check polarity before connecting it, and never force the shell closed over the pouch.

<br clear="right">

## 1. Prepare the plate

1. Open your chosen 3MF as a **project** in Bambu Studio. Confirm seven or 22 independently selectable objects on one plate. Use millimetres and 100% scale.
2. Select **Bambu Lab H2D, standard 0.4 mm nozzle, Generic PLA and textured PEI**. Slice at 0.20 mm, three walls, 16% sparse infill, Arachne walls and a 3 mm outer brim. The single-colour proof used the right nozzle. Select the corresponding loaded PLA on your printer.
3. Leave the front display-face down and the broad outside back on the plate. The four keys print on their inner shoulders. The display carrier prints broad flat face down. Both shells, the carrier, all keys and the rigid switch blanks have supports off. Keep the saved per-object settings for the other fittings and gauges. The full reference slice is 3 h 20 min and 81.6 g of PLA.
4. Let the plate cool. Remove the brims and check the slicer preview before removing material from a gauge. The short cheeks beside the key windows, the pads on the front and the ramps at the heel are permanent bearing surfaces. The switch seats and two heel nut pockets print empty. Brush off any stringing at the mouths.

**With real electronics.** The [enclosure-only plate](../site/downloads/b31-enclosure.3mf) contains the two shells, four caps and flat display carrier. The reference slice is 1 h 46 min and 45.2 g of PLA.

Use the front, rear and display carrier from this kit together so the crown shoes engage to their designed depth.

## 2. Prepare the front

- Lay the front face down on a clean cloth. Lower one DIN 562 M2 square nut edge-first into each flared heel pocket, with its thread pointing toward the screw hole in the bottom edge. The throat measures 4.60 × 1.82 mm for a nut up to 4.00 mm across and 1.20 mm thick. It is a slip fit. If turning the front over, bridge each opening with thin removable tape (up to 0.05 mm) to hold the loose nut during assembly. A pad on the closed rear blocks its exit.
- Fit the panel control-side edge first. Hold the opposite long edge about 7° up, slide the panel about 7 mm under the four short hold-down pads, then lower it flat. The CAD motion includes the single ribbon. Guide the real flex by hand and keep it relaxed.
- With printed components, seat the glass gauge with its ribbon end toward the crown. Fit the adapter gauge into the display carrier and trial the entire display stack together. The glass gauge is rigid. Print the [ribbon pattern](../site/downloads/b31-ribbon.svg) on paper at 100%, check the 10 mm scale, cut the amber outline and tape its wide edge to the glass gauge.
- For real glass, support the inactive border with thin compliant pads, approximately 0.15 mm compressed as a starting point. Use removable tape bridges across inactive margins. Support the connector body while closing the ZIF, leave the stiffened tail flat and route the flex in a broad bend around the crown. The GDEY0426T82 has one 24.0 mm tail, 23.50 mm wide at the glass and 12.50 mm at the terminal. With the display facing you and crown up, pin 1 is on the right. The CAD begins the bend 1.15 mm beyond the glass edge and turns the ribbon back on a 2.21 mm nominal centreline radius with the contacts facing away from the glass. Check that the supplied socket contacts face the copper, the unlocked connector accepts the tip freely, and the panel can seat without tension. The bend radius and socket engagement are packaging assumptions. [Panel drawing, page 5](https://v4.cecdn.yun300.cn/100001_1909185148/GDEY0426T82.pdf#page=5) · [Bend location guidance](https://www.good-display.com/news/80.html) · [DESPI-C02 insertion orientation, p. 7](https://v4.cecdn.yun300.cn/100001_1909185148/Evaluation%20Kit%20for%20E-Paper%20Display%20DEArduino-L%28C02%29.pdf#page=7)
- Tape the carrier to its crown land. Allow roughly 20 mm of loose lead between adapter and main board for opening. Check harness movement through the full opening motion.

## 3. Populate the rear

**Choose how to retain the amplifier first.** For the prototype, prewire the unpowered Adafruit 3006 on the bench, drop it onto its two locating posts and tack an exposed mounting ear to its plastic landing with a small dot of low-temperature, PLA-compatible hot melt. Apply it sparingly with a stick. Keep it clear of the pads and leads. Removable insulating tape can bridge the ear instead. The long pin can stay straight with either method.

For a permanent build, form the taller Ø2.15 mm pin through the amplifier's Ø2.50 mm hole. Do this on the bare rear **before fitting the cell, other electronics or keys**. Support the board on its shoulders, hold the leads aside and use a temperature-controlled rounded staking tip straight down on the 1.50 mm projecting plastic. Form a head approximately Ø3.6 × 0.69 mm, then let it cool while seated. Use adhesive for the first assembly if the heat setting for your PLA is unknown. Check the head retains the ear and the board lies flat. Leave the second pin short. A staked board requires cutting the head for replacement.

1. **Keys.** With the rear open-side up, lower each cap just inboard of its window (about 3.3 mm from its resting position). Slide it outward until its flange meets the sidewall. In order from crown to heel the keys are Talk, Up, dotted Select and Down. Prewire the real switches on the bench, sleeve the resistors, then lower each switch into the matching molded saddle with its plunger pointing toward the cap. The solder tags and leads use the open channels on either side. Route and tape slack to a stationary surface. For an unpowered mock-up, substitute the rigid blanks. When closed, four pads on the front hold the stationary switch bodies in their seats. Test the click with both shells seated. Lift the switch first when removing a cap.
2. **Mic and speaker.** Locate the microphone on its pins and retain it on thin insulating adhesive, nominally 0.20 mm compressed. Its acoustic port seals to the front through about 0.30 mm of compliant material. Fit one double-sided foam ring to the stationary speaker rim (0.30 mm compressed). Lower the speaker onto the short rear ledge with the leads pointing toward the keys. Bring the frame against the heel stop and press its fixed rim toward the three side slots. Keep adhesive off the diaphragm and solder joints. Dress the factory leads directly to the amplifier with enough slack to avoid peeling the frame. Trim only after fitting. With the case closed, play a familiar voice clip at the intended volume and listen for buzz, weak speech or pickup in a microphone recording.
3. **Cellular antenna.** Lay the printed antenna pattern across the inside heel to plan the position. For the real antenna, adhere it flat there and leave its 85 mm coax loose until the board is ready to install. Check the lead beside the right heel stop.
4. **GPS antenna.** The wide tapered rib at the Talk-side crown and the two low side guides print with the rear. Rest the lower edge of the metal shield on the short shelf. This sets the ceramic 0.40 mm above the floor. Lower the Echo 27 between the guides, ceramic toward the crown and cable toward the H707. Bond the flat metal shield to the rib with 0.20 mm insulating adhesive film. Keep the ceramic face and its solder feed clear.
5. **Haptics.** With the battery disconnected and main board out, dry-fit both gauges beside the battery. Prewire the driver and H707 on the bench. Align the motor with the low index mark and bond it directly to the floor using its own backing, leads toward the crown. Seat the driver component-side up on its raised land with 0.20 mm insulating film. Keep underside solder under 0.8 mm. Let the board leads flex during the USB seating slide. Secure slack to the stationary rear after seating the board.
6. **Battery and main board.** Establish the battery position with the inert gauge and thin compliant pad. Support the H707 directly behind its LTE socket and press the heel antenna plug straight onto it. Lower the board about 1.6 mm left of its installed position and slide its USB-C receptacle into the collar. Drive three 1.6 × 6 mm thermoplastic screws gently by hand through the two crown holes and USB-side heel hole. They form threads directly in the printed posts. Use the screws specified in the BOM for this rear. The fourth factory hole over the heel antenna stays free. With power disconnected, cycle an actual USB-C plug and check for board rocking or contact with the display or pouch.
7. With power disconnected, align the coax plug over the socket marked **GPS** alongside the SIM holder and press straight down on the plug body. Follow the open-assembly view to dress the 100 mm lead. Keep its two straight end sections, secure the free span with thin insulating tape to stationary surfaces, and keep it clear of the battery pouch and display. The outer LTE socket stays connected to the heel foil.
8. Check every wire and contact location with the back open. The assembled CAD has only 0.53 mm between nominal battery and PCB, 0.65 mm between glass and board, and 0.39 mm between the modeled display flex and carrier. Those values leave little allowance for cell tolerance, swelling, solder joints, pads or harnesses. Select any real pouch and mount only after checking its full supplier limits and the actual stack. The housing must close without applying force to the glass or pouch.

![CAD of the former chamber, open grille ledge and installed speaker.](../site/assets/speaker-mount.webp)

[Full-size speaker rim gasket pattern](../site/downloads/b31-speaker-gaskets.svg) · [Mechanical audit and physical checks](MECHANICAL-AUDIT.md)

![CAD of the amplifier stake before and after forming and a section through a main-board screw.](../site/assets/assembly-joints.webp)

## 4. Close and reopen

Offer the front with its heel raised about 16°. Engage both crown shoes by sliding the front approximately 5 mm toward the crown. Fold the heel down so the side tongue seats in the rear lip. The nominal tongue clearance is 0.25 mm per side. The two shoes each have about 7.7 mm bearing width.

With steel hardware, insert **both M2 × 6 screws through the bottom edge**. Start the threads by hand and snug the screws alternately with a 1.5 mm hex key after the faces seat. Stop if the screws have to pull the shells together. A hardware-free hand sample can be held closed with low-tack tape across the seam. For service, remove both steel screws completely, lift the heel and slide the front back to disengage the shoes before separating the harness.

## 5. Electrical bring-up

The H707 packaging assumes the 18650 holder is absent. The protected single-cell pouch needs a keyed mating harness at the existing holder-side circuit to retain the factory slide switch. On the V1.1 schematic the former P2 holder contact 2 is positive and contact 1 is cell return. The VBAT header bypasses the slide, and Solar is an input. Check P2 pad identity, harness polarity and switch continuity on the delivered, unpowered board. Keep the pouch factory leads intact. Start board tests on a current-limited bench supply and verify the charge settings against the pack datasheet before connecting it. [LILYGO V1.1 schematic](https://github.com/Xinyuan-LilyGO/LilyGo-Modem-Series/blob/fc7cd2a1759eae88c77c5a4b81e24406377e1900/schematic/esp32s3/T-SIM7670G-S3-V1.1.pdf) · [Cell specification](https://cdn-shop.adafruit.com/datasheets/LiIon2000mAh37V.pdf)

Talk connects GPIO1 to ground with the internal pull-up enabled. Use GPIO2 in analog mode for navigation. Add 10 kΩ from 3.3 V to GPIO2 and 39 kΩ from GPIO2 to ground. From GPIO2 to ground, put each navigation switch in series with its own resistor: 20 kΩ Up, 10 kΩ Select, 4.99 kΩ Down. Use opposite contacts on each switch. At 3.3 V, nominal readings are 2.627 V released, 1.879 V Up, 1.462 V Select and 1.012 V Down. Measure the readings on the populated unit while the modem transmits. The [firmware guide](../firmware/README.md) covers the display, audio and modem pin assignments.

### Solder connections in the CAD

| From | To |
|---|---|
| H707 GPIO1 and GND | Opposite Talk switch contacts |
| H707 GPIO2, 3V3 and GND | Navigation ladder described above. Keep the sleeved resistors on the rail side of the battery. |
| H707 GPIO6 and GPIO7 | Mic and amplifier BCLK and WS/LRC respectively |
| H707 GPIO8 | Mic DATA. The Adafruit 3421 has an onboard 10 kΩ pull-down on SEL for the left channel. |
| H707 GPIO15 and GPIO16 | Amplifier DIN and SD respectively. Leave GAIN open. |
| H707 3V3 and GND | Mic VDD and GND, amplifier VIN and GND |
| Amplifier OUT+ and OUT− | Speaker red and black leads respectively. Both outputs are driven. |

The transparent assembly shows the proposed seated key and audio wiring. Check the header silkscreen against the actual H707 V1.1. The route lengths in the CAD report exclude stripping, solder and service slack. Dress the wires against stationary features before closing the case. The separate display SPI service loop and battery harness require fitting on the bench.

### Wire and test vibration

Fit the Pololu 2990 without its headers. The motor takes power from the H707 regulated 3V3 pin. The right-bank RX header is ESP32-S3 GPIO44. It switches only the driver's logic supply and enable. The USB bridge uses native USB CDC and the modem has its own UART.

| From | To |
|---|---|
| H707 3V3 and GND | Driver VIN and GND |
| H707 RX (GPIO44) | Driver VCC, with a short jumper from VCC to ENABLE |
| Driver VCC to adjacent GND | 4.7 kΩ pulldown to keep the motor off during reset |
| Driver OUT1 and OUT2 | Motor red and blue, respectively |

Leave PHASE, SLEEP and VMM open. PHASE defaults low and the carrier pulls SLEEP up to its switched logic supply. Inspect the jumper and pulldown and check continuity before applying power. Follow the carrier labels and the orientation of its populated face. [Pololu wiring and low-power guidance](https://www.pololu.com/product/2990)

Start with USB power. The motor should stay quiet at boot. Deliver one new family voice note and feel for one 150 ms tap. Repeat delivery of the same ID, play the note and send an outgoing note. None should create a fresh alert. A family arrival during capture or playback waits for quiet. Test on battery during an LTE upload and with GPS enabled. Check for supply sag, resets, audio pickup, a perceptible tap with the cover closed and any change in GPS fix performance. Adafruit quotes about 60 mA at 3 V. Measure starting current and 3V3 headroom on the populated handset. [Motor specifications](https://www.adafruit.com/product/1201)

### Check GPS reception

The H707 powers its GPS socket from a switched 3.3 V rail. The Echo 27 V2 accepts 2.3–5.5 V and specifies 6.6–16 mA. On either B31 firmware build, open **Device → Find GPS** outdoors. The handset powers the active antenna and receiver, displays a 2D or 3D fix and coordinates, then switches both off. Stop GPS, Back, Talk and the two-minute timeout end the search. Coordinates stay on the handset. [H707 instructions](https://github.com/Xinyuan-LilyGO/LilyGo-Modem-Series/blob/fc7cd2a1759eae88c77c5a4b81e24406377e1900/docs/en/esp32s3/sim7670g-s3/README.MD) · [LILYGO GPS example](https://github.com/Xinyuan-LilyGO/LilyGo-Modem-Series/blob/fc7cd2a1759eae88c77c5a4b81e24406377e1900/examples/GPS_BuiltIn/GPS_BuiltIn.ino) · [Echo 27 V2](https://www.siretta.com/products/antennas/echo-27/)

Outdoors with clear sky, hold the handset upright and log time to a valid fix, satellites used, and reported signal levels if available. Repeat with the case closed, with a normal grip, and during an LTE upload. Compare under the same sky conditions. The 94 mm modeled separation is measured between the GPS patch and the LTE foil. Reception and coexistence need a populated radio.

## 6. Record the first physical tests

| Check | Evidence to collect |
|---|---|
| Fastening and service | All four caps return freely, both tabs engage, both screws start without force, the switches stay seated and the shell reopens without pulling the wiring. Inspect socket roofs and lug roots after repeated openings. |
| Component fit | Board revision, receptacle alignment with a plugged cable, actual panel/flex shape, lead exit and measured clearance above the protected pouch. |
| Display and audio | Portrait orientation, visible border, full and partial refresh, intelligible recording and playback, absence of acoustic feedback at the intended volume. |
| Power and radio | Hard-off behaviour, charge current, USB/battery transitions, LTE attach and upload with the handset held, antenna performance and measured run time. |

The CAD check covers 64 bodies, 2,016 unique pairs and 273 sampled opening poses. It checks the maximum-size speaker and local leads at 372 installation positions, each cap at 258 loading positions, each prewired switch at 81 drop-in positions, the glass and ribbon at 158 positions, and all four keys through 0.48 mm of travel. It also checks entry and anti-rotation of the heel nuts, diameters and depths of the three board pilots, access for the amplifier staking tip, crown retention and access for the heel driver. The H2D command-line preview logged parser warnings for tool commands T1001, T65535 and T65279. All objects produced wall extrusion within the printable area. The support and extrusion roles were checked in Bambu Studio 02.09.01.70 for the full kit, the enclosure and the optional fit-test plate. Check nut fit, button return and crown engagement on the assembled handset.
