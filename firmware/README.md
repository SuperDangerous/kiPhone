# Handset firmware

This application runs on the LILYGO T-SIM7670G-S3 H707 V1.1 with 16 MiB flash and 8 MiB OPI PSRAM. Use the B31 targets for the four-button enclosure and 4.26-inch monochrome display. The firmware and the [local simulator](../simulator/) share the C++ framebuffer, glyphs and handset state machine.

The [B31.1 downloads](https://github.com/SuperDangerous/kiPhone/releases/tag/b31.1) include prebuilt LTE and USB firmware for a fresh board. Each bundle contains a manifest with flash offsets. Provision the relay before using cellular messaging.

## Choose a build

| PlatformIO environment | Display | Controls | Message transport |
| --- | --- | --- | --- |
| `h707_b31` (default) | GDEY0426T82, 480 × 800 portrait | Talk, Up, Select, Down | USB-C bridge |
| `h707_b31_lte` | GDEY0426T82, 480 × 800 portrait | Talk, Up, Select, Down | SIM7670G over TLS |
| `h707_b29` / `h707_b29_lte` | GDEY0266T90, 152 × 296 | Talk and Play | USB / LTE |
| `h707` | WeAct 2.13-inch, 122 × 250 | Talk and Play | USB |

From this directory, install PlatformIO Core 6 and build:

```sh
pio run -e h707_b31
pio run -e h707_b31 -t buildfs
python3 bundle.py --environment h707_b31
```

The bundle in `dist/` contains the bootloader, partition table, OTA bootstrap, application and initial LittleFS image. Its manifest records the byte lengths, SHA-256 digests and flash offsets. The bundler extracts LittleFS to verify every distributed file. Repeat the commands with `h707_b31_lte` for cellular. PlatformIO downloads the board tools and libraries on the first build. [Dependency notices](../licenses/firmware.md)

### Install a downloaded bundle

On a fresh **H707 V1.1**, unzip the matching archive and connect the board through its native USB-C port. Using esptool 4, run the following from the extracted directory, replacing the serial port. For LTE, build the private relay filesystem as described under **Provision LTE** and substitute its path for `littlefs.bin` in the command. The generic filesystem supplies menu audio only. Writing a filesystem replaces existing notes and provisioning.

```sh
python3 -m esptool --chip esp32s3 --port /dev/cu.YOUR_BOARD write_flash 0x0 bootloader.bin 0x8000 partitions.bin 0xe000 boot_app0.bin 0x10000 firmware.bin 0x610000 littlefs.bin
```

## Wire the handset

Use 3.3 V logic and a common ground. The H707 uses GPIO10/11 for its modem UART and GPIO18/17/9 for modem power key, reset and DTR. The cellular icon is driven by the SIM-ready, network registration and packet attachment responses. The battery gauge reads the board divider on GPIO4. [LILYGO board schematic](https://github.com/Xinyuan-LilyGO/LilyGo-Modem-Series/blob/fc7cd2a1759eae88c77c5a4b81e24406377e1900/schematic/esp32s3/T-SIM7670G-S3-V1.1.pdf)

| Part | Pins and setup |
| --- | --- |
| 4.26-inch raw e-paper and DESPI-C02 adapter | CLK 40, DIN 41, CS 38, D/C 39, RESET 42, BUSY 48. Check FPC orientation and adapter selector for the delivered glass. |
| Four Omron B3F-1000 switches | Talk grounds GPIO1 with internal pull-up. Three navigation buttons share GPIO2 on a five-resistor ADC ladder. [Circuit and measured-voltage test](switch-test/README.md) |
| SPH0645 I²S microphone | BCLK 6, WS 7, data to GPIO8, SEL pulled to GND by the 3421 onboard 10 kΩ resistor, 3.3 V. |
| MAX98357A amplifier | Shared BCLK 6 and WS 7, DIN 15, shutdown 16, VIN at 3.3 V in the B31 loom. The amplifier is muted between sounds. |
| B31 vibration motor | RX header (GPIO44) drives DRV8838 VCC and ENABLE, with a 4.7 kΩ pulldown. 3V3 powers VIN. Use native USB CDC for the console. [Wiring and bench checks](../hardware/ASSEMBLY.md#wire-and-test-vibration) |
| USB bridge | Use the board's native USB-C CDC port. |
| Display stack | Rotation 1 on the SSD1677 gives 480 × 800 portrait pixels. The application and panel each allocate a 48,000-byte image in PSRAM. |

**Tools.** Use Up or Down to reach the Tools card, then Select. Talk goes back home. The H707 briefly mounts the optional microSD over its factory SPI pins (21/47/14/13) and reports the capacity of a readable card. Voice notes and settings use onboard flash. The active-low LED on GPIO12 follows recording. The battery gauge shows an unknown reading on USB power because the board disconnects its ADC divider.

Choose **Find GPS** outdoors with the Echo 27 fitted. Both builds enable the antenna bias on modem GPIO4, start the GNSS receiver and show a local 2D or 3D fix with decimal coordinates. The receiver and antenna switch off after a fix, cancellation or a two-minute acquisition timeout. LTE relay transactions queued during acquisition resume afterwards. Closing Device clears the displayed position. The browser simulator uses a fixed demonstration position. [H707 pin map and antenna bias](https://github.com/Xinyuan-LilyGO/LilyGo-Modem-Series/blob/fc7cd2a1759eae88c77c5a4b81e24406377e1900/docs/en/esp32s3/sim7670g-s3/README.MD) · [SIM767XX AT manual, CGNSSINFO](https://download.mikroe.com/documents/datasheets/SIM767xx_Series_AT_command_manual_v1.02.pdf#page=349)

The browser simulates a 1.6 s full refresh followed by five 0.6 s partial updates. Cold-start clearing, viewing orientation, contrast and partial ghosting need verification with the actual glass. [Panel](https://www.good-display.com/product/457.html) · [Pinned GxEPD2 driver](https://github.com/ZinggJM/GxEPD2/blob/1.6.5/src/gdeq/GxEPD2_426_GDEQ0426T82.h)

Both B31 transports request a 150 ms tap when a new Dad or Mom recording has been validated and committed to LittleFS. An ESP timer independent of the UI loop ends the pulse. An active recording or playback defers the alert, and pressing Talk interrupts a running pulse. A burst of arrivals during audio produces one tap when quiet. Startup inbox scans, Ask responses and outbound receipts stay silent.

## Bring up an empty board

1. Assemble the full handset using the [build guide](../hardware/ASSEMBLY.md). With USB power and the real four-key bank fitted, check Talk, Up, Select and Down individually. The optional switch-test firmware can report idle and held voltages on the same board. Repeat the voltage check during modem activity.
2. Build the desired handset target. For a fresh USB-bench board, use `pio run -e h707_b31 -t upload` followed by `pio run -e h707_b31 -t uploadfs`. The latter replaces recordings and credentials in LittleFS. Preserve the existing filesystem for application-only updates. Each OTA slot is 3 MiB and the filesystem is 9.875 MiB.
3. Start the family relay and USB bridge, or provision LTE as described below. Verify the four screen margins, Talk capture, playback, reply destination and cancellation. The simulator tests cover the protocol. Actual button voltages, powered audio levels, panel refresh and carrier delivery need a physical handset.

For USB, start the relay as described in the [simulator guide](../simulator/README.md). Install pyserial, then connect a single development handset using its native USB serial port. Run this command from the repository root:

```sh
python3 simulator/board_bridge.py --port /dev/cu.YOUR_BOARD --board handset-01
```

The bridge acknowledges a recording after the relay commits it to SQLite. Duplicate uploads reuse the board and note ID. Incoming audio is validated before it is renamed, and playback completion gets a separate receipt. Use a distinct bridge ID for each handset.

## Provision LTE

Create relay credentials and an HTTPS gateway using the [simulator](../simulator/) instructions. Give the device its handset key, the public CA certificate for that gateway, a reachable hostname, the gateway port and the carrier's APN. Keep the parent credentials and private TLS key on the server. Network time must be valid for certificate verification. The helper builds a private filesystem image outside this repository.

```sh
python3 provision.py --credentials /private/path/family-keys.json \
  --ca /private/path/ca.pem --host kiphone.example.org --port 443 \
  --apn your-carrier-apn --output /private/path/handset-filesystem.bin
```

For initial provisioning, substitute this file for `littlefs.bin` at `0x610000` in the flash manifest. Start on USB power with the antenna attached. Confirm registration and delivery to the family inbox, interrupt and resume a second upload, and verify a single receipt per recording before repeating the test on battery.

## Controls

Up and Down open the chooser and move one item. Select chooses the highlighted picture. The Back arrow or Talk cancels to the saved destination. At home, hold Talk and release to send. Recordings shorter than 280 ms are discarded. The maximum is 30 seconds. Select plays the oldest unheard reply in the visible conversation or replays its last heard reply. Press again to stop. After a parent's reply plays through, the next recording is addressed to that parent. Sending returns to the saved destination.

## What the screen says

Everything on the display is written for a young child: short, plain words that say what to do next. Grown-up diagnostics such as SIM and SD status stay inside the Tools page. Follow the wording rules in [DESIGN.md](../DESIGN.md#words) when adding text.

Every B31 screen uses one structure, so a child who can't read yet learns it by looking. The status bar sits at the top. Below it are the person (Dad, Mom or Ask) and their name. Under the name is one slot holding a single picture, or nothing. Grown-ups teach the keys, so the screen carries no instructions. Words appear only for faults meant for a grown-up.

The status bar draws every mark 12 units tall with the same 2-unit stroke, including its own little type for the time and the word GPS. The time from the mobile network is on the left; a waiting-message envelope, GPS (once there is a fix), signal and battery are on the right.

| Moment | State slot |
| --- | --- |
| Ready | Empty |
| A message arrived | Envelope (the same drawing as the status bar's, three times larger) |
| Holding Talk | Microphone, with four rings that fill each quarter of the 30-second limit |
| Playing a message | Speaker, with four rings that fill as it plays |
| Waiting to send | Hourglass |
| Sending (simulator) | Envelope, with four rings that fill as it uploads |
| Asleep | A crescent moon replaces the person; no time is shown |
| Too short a press | "Hold Talk a bit longer" |
| Storage or audio fault | "Memory full. Ask a grown-up" or "Ask a grown-up for help" |
| Home ring | Ask, Mom, Dad, **Messages** and **Tools**, one card at a time, with a row of five dots at the bottom (the current card's dot is filled). Up and Down step around the ring. |
| Messages | Every received message as a row of faces, newest first. A small envelope marks the unheard ones. Select plays it on its sender's card. |
| Tools | **Where am I?** finds a GPS fix outdoors and shows it underneath. "Try outside" if none is found. The memory card sits apart at the foot of the page: its size, or "No memory card". |

## Fonts and menu audio

The committed font ROMs are generated from DejaVu Sans Bold, kept in `fonts/DejaVuSans-Bold.ttf`. To regenerate them, install Pillow and run:

```sh
python3 fonts/generate.py
python3 fonts/generate.py --b31
```

B31 draws everything in dots of 3 x 3 pixels. Its pictures are pixel art in [art/pictures.txt](art/pictures.txt), one character per dot. After editing them, run `python3 art/generate.py` to rebuild `include/b31_art.h`, then `python3 ../simulator/export_display.py` to redraw the published frames.

Ten short English WAVs say the name of each card and list row as the reader lands on it, for children who can't read yet. They use eSpeak NG's built-in US English formant voice. The original cues were generated with eSpeak NG 1.52.0 and FFmpeg 9.0.2. The messages, sent, tools, where-am-i and stop-looking cues were generated with eSpeak NG 1.51. A handset flashed with an older filesystem stays silent on those menu items until its filesystem is rewritten. With eSpeak NG and FFmpeg on PATH, run `python3 audio/generate.py` to regenerate the mono, 16 kHz, 16-bit PCM cues. Each cue has the 44-byte WAV header expected by the board player. [Font attribution](fonts/LICENSE-DejaVu.txt)
