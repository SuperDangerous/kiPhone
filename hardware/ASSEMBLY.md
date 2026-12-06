# Print and assemble the handset

**Start with a dry fit.** The plate supplies a plastic substitute for each major component. Use the gauges for the first closure and grip check. A complete electrically populated B31 still needs physical qualification.

## 1. Prepare the plate

1. Open the [editable kit](../site/downloads/b31-kit.3mf) as a **project** in Bambu Studio. Confirm one plate with 31 independently selectable objects. Use millimetres and 100% scale.
2. Select **Bambu Lab H2D, standard 0.4 mm nozzle, Generic PLA and textured PEI**. Slice at 0.20 mm, three walls, 16% sparse infill, Arachne walls and a 3 mm outer brim. The single-colour proof used the right nozzle. Select the corresponding loaded PLA on your printer.
3. Leave the front display-face down and the broad outside back on the plate. Both shells have supports disabled. The fitting and electronic-gauge objects use normal automatic supports with a 0.28 mm top gap. The body of the PCB gauge stands on its long edge. Preview the socket roofs, nut pockets and small key openings before sending. The reference B31 slice estimated about 3 h 18 min and 80 g. Machine profile, support settings and filament change this estimate.
4. Cool the plate before removal. Flex the plate to lift the thin antenna gauge, trim the brims and clear only the slicer's support material from the fittings and gauges. The crown shoes, socket roofs, nut lugs and locating pins are permanent features. Test each key separately and clear local stringing before inserting its switch.

**Smaller grip trial.** From the [STL pack](../site/downloads/b31-parts.zip), print `rail-front`, `rail-rear`, `switch-rail`, all four keys and `keeper-left`. Put the front on its face and rear on its back. Orient each key and left keeper with a +90° rotation about Y from its STL frame, then drop each to the bed. The sample reproduces the handset thickness, control spacing, one crown shoe and one heel screw joint. It accepts four real switches, one M2 × 6 screw and one M2 nut. The full-width palm pad occupies the USB area on this sample.

## 2. Prepare the front

- Lay the display face down on a soft, clean surface. Slide each M2 nut into a heel lug **from the centre of the handset**. Insert its printed dovetail keeper from the interior face. The closed rear captures the keepers. If a keeper slips out while the shell is open, a tiny dab of plastic-compatible gel adhesive at its flange holds it for servicing. Keep the nut free to align with the screw.
- With printed components, seat the glass gauge with its ribbon end toward the crown. Fit the adapter gauge into the display carrier and trial the entire display stack together. The 62.37 mm glass width fixes the bezel width.
- For real glass, support the inactive border with thin compliant pads, approximately 0.15 mm compressed as a starting point. Use removable tape bridges across inactive margins. Support the connector body while closing the ZIF, leave the stiffened tail flat and route the flex in a broad bend around the crown. Confirm the supplied panel and adapter match the modeled bend and component heights.
- Tape the carrier to its crown land. Allow roughly 20 mm of loose lead between adapter and main board for opening. Check harness movement through the full opening motion.

## 3. Populate the rear

1. **Keys.** Insert Talk, Up, dotted Select and Down from the inside in that order from crown to heel. Seat the four switch blanks in the rail, or fit the real B3F-1000 switches. Solder the switch leads on the bench, then secure the stationary switch bodies with removable adhesive. Drop the rail over its two locating pins, preserving both solder lanes. The closed front lip retains the rail. Test each key for a clean return.
2. **Audio.** Secure the mic on the two rear shelves with thin tape, nominally 0.20 mm compressed. Its acoustic port seals to the front through about 0.30 mm of compliant material. Place the speaker diaphragm toward the side slots, seat its rim on the 0.30 mm seal, fit the cup, route its leads through the notch and seal the wire exit. Insulate and mount the low-profile amplifier.
3. **Antenna.** Lay the printed antenna pattern across the inside heel to plan the position. For the real antenna, adhere it flat there and route its 85 mm coax to the main cellular antenna socket with slack. Check the lead beside the right nut keeper.
4. **Battery and board.** Establish the battery position using the inert gauge and thin compliant pad. Insert the two M1.6 nuts into their PCB mount pockets. Lower the board about 1.6 mm left of the installed position, then slide its USB-C receptacle into the collar. Fit the two M1.6 × 6 screws by hand. Check an actual USB plug through the opening. The USB fit has no ingress rating.
5. Check every wire and contact location with the back open. The assembled CAD has only 0.53 mm between nominal battery and PCB, 0.65 mm between glass and board, and 0.28 mm between the modeled display flex and carrier. Those values leave little allowance for cell tolerance, swelling, solder joints, pads or harnesses. Select any real pouch and mount only after checking its full supplier limits and the actual stack. The housing must close without applying force to the glass or pouch.

## 4. Close and reopen

Offer the front with its heel raised about 16°. Engage both crown shoes by sliding the front approximately 5 mm toward the crown. Fold the heel down so the side tongue seats in the rear lip. The nominal tongue clearance is 0.25 mm per side. The two shoes each have about 7.7 mm bearing width.

With steel hardware, insert **both M2 × 6 screws through the bottom edge**. Start the threads by hand and snug the screws alternately with a 1.5 mm hex key after the faces seat. Stop if the screws have to pull the shells together. With printed fit pins and nut blanks, use low-tack tape on the seam to hold a hand sample. For service, remove both steel screws completely, lift the heel and slide the front back to disengage the shoes before separating the harness.

## 5. Electrical bring-up

The H707 packaging assumes the 18650 holder is absent. The protected single-cell pouch needs a keyed mating harness at the existing holder-side circuit to retain the factory slide switch. On the V1.1 schematic the former P2 holder contact 2 is positive and contact 1 is cell return. The VBAT header bypasses the slide, and Solar is an input. Check P2 pad identity, harness polarity and switch continuity on the delivered, unpowered board. Keep the pouch factory leads intact. Start board tests on a current-limited bench supply and verify the charge settings against the pack datasheet before connecting it. [LILYGO V1.1 schematic](https://github.com/Xinyuan-LilyGO/LilyGo-Modem-Series/blob/fc7cd2a1759eae88c77c5a4b81e24406377e1900/schematic/esp32s3/T-SIM7670G-S3-V1.1.pdf) · [Cell specification](https://cdn-shop.adafruit.com/datasheets/LiIon2000mAh37V.pdf)

Talk connects GPIO1 to ground with the internal pull-up enabled. Use GPIO2 in analog mode for navigation. Add 10 kΩ from 3.3 V to GPIO2 and 39 kΩ from GPIO2 to ground. From GPIO2 to ground, put each navigation switch in series with its own resistor: 20 kΩ Up, 10 kΩ Select, 4.99 kΩ Down. Use opposite contacts on each switch. At 3.3 V, nominal readings are 2.627 V released, 1.879 V Up, 1.462 V Select and 1.012 V Down. Measure the readings on the populated unit while the modem transmits. The [firmware guide](../firmware/README.md) covers the display, audio and modem pin assignments.

## 6. Record the first physical tests

| Check | Evidence to collect |
|---|---|
| Fastening and service | All four caps return freely, both tabs engage, both screws start without force, the rail stays captured and the shell reopens without pulling the wiring. Inspect socket roofs and lug roots after repeated openings. |
| Component fit | Board revision, receptacle alignment with a plugged cable, actual panel/flex shape, lead exit and measured clearance above the protected pouch. |
| Display and audio | Portrait orientation, visible border, full and partial refresh, intelligible recording and playback, absence of acoustic feedback at the intended volume. |
| Power and radio | Hard-off behaviour, charge current, USB/battery transitions, LTE attach and upload with the handset held, antenna performance and measured run time. |

The CAD verification checks 37 bodies and 666 unique pairs, then samples 273 assembly-opening poses, 81 rail insertion positions and 0.48 mm of key travel. It also checks nut loading, keeper capture, board insertion and crown retention. The editable 3MF was reopened and sliced offline with Bambu Studio 02.09.01.70. All 31 objects deposited outer or inner walls within the bed area. Its command-line preview logged H2D tool-change parser warnings for T1001, T65535 and T65279. Physical print and fit remain separate checks. Reprint or adjust an individual component when its real material or delivered part falls outside those allowances.
