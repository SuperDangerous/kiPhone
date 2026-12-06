# Handset firmware

This application runs on the LILYGO T-SIM7670G-S3 H707 V1.1 with 16 MiB flash and 8 MiB OPI PSRAM. Use the B31 targets for the four-button enclosure and 4.26-inch monochrome display. The firmware and the [local simulator](../simulator/) share the C++ framebuffer, glyphs and handset state machine.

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

## Wire the handset

Use 3.3 V logic and a common ground. The H707 uses GPIO10/11 for its modem UART and GPIO18/17/9 for modem power key, reset and DTR. The cellular icon is driven by the SIM-ready, network registration and packet attachment responses. The battery gauge reads the board divider on GPIO4. [LILYGO board schematic](https://github.com/Xinyuan-LilyGO/LilyGo-Modem-Series/blob/fc7cd2a1759eae88c77c5a4b81e24406377e1900/schematic/esp32s3/T-SIM7670G-S3-V1.1.pdf)

| Part | Pins and setup |
| --- | --- |
| 4.26-inch raw e-paper and DESPI-C02 adapter | CLK 40, DIN 41, CS 38, D/C 39, RESET 42, BUSY 48. Check FPC orientation and adapter selector for the delivered glass. |
| Four Omron B3F-1000 switches | Talk grounds GPIO1 with internal pull-up. Three navigation buttons share GPIO2 on a five-resistor ADC ladder. [Circuit and measured-voltage test](switch-test/README.md) |
| SPH0645 I²S microphone | BCLK 6, WS 7, data to GPIO8, SEL to GND, 3.3 V. |
| MAX98357A amplifier | Shared BCLK 6 and WS 7, DIN 15, shutdown 16. The amplifier is muted between sounds. |
| USB bridge | Use the board's native USB-C CDC port. |
| Display stack | Rotation 1 on the SSD1677 gives 480 × 800 portrait pixels. The application and panel each allocate a 48,000-byte image in PSRAM. |

The browser simulates a 1.6 s full refresh followed by five 0.6 s partial updates. Cold-start clearing, viewing orientation, contrast and partial ghosting need verification with the actual glass. [Panel](https://www.good-display.com/product/457.html) · [Pinned GxEPD2 driver](https://github.com/ZinggJM/GxEPD2/blob/1.6.5/src/gdeq/GxEPD2_426_GDEQ0426T82.h)

## Bring up an empty board

1. Build the switch fixture in `switch-test/`. On the bench, check the idle and held voltages, each switch individually, and two switches together. Repeat the voltage check during modem activity.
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
  --ca /private/path/ca.pem --host radio.example.org --port 443 \
  --apn your-carrier-apn --output /private/path/handset-filesystem.bin
```

For initial provisioning, substitute this file for `littlefs.bin` at `0x610000` in the flash manifest. Start on USB power with the antenna attached. Confirm registration and delivery to the family inbox, interrupt and resume a second upload, and verify a single receipt per recording before repeating the test on battery.

## Controls

Up and Down open the chooser and move one item. Select chooses the highlighted picture. The Back arrow or Talk cancels to the saved destination. At home, hold Talk and release to send. Recordings shorter than 280 ms are discarded. The maximum is 30 seconds. Select plays the oldest unheard reply in the visible conversation or replays its last heard reply. Press again to stop. After a parent's reply plays through, the next recording is addressed to that parent. Sending returns to the saved destination.

## Fonts and menu audio

The committed font ROMs are generated from DejaVu Sans Bold. To regenerate them, install Pillow, then run each command with the directory containing `DejaVuSans-Bold.ttf`:

```sh
python3 fonts/generate.py /path/to/ttf
python3 fonts/generate.py /path/to/ttf --b31
```

Seven short English WAVs provide audible menu labels. They use eSpeak NG's built-in US English formant voice. The checked-in files were generated with eSpeak NG 1.52.0 and FFmpeg 9.0.2. With eSpeak NG and FFmpeg on PATH, run `python3 audio/generate.py` to regenerate the mono, 16 kHz, 16-bit PCM cues. Each cue has the 44-byte WAV header expected by the board player. [Font attribution](fonts/LICENSE-DejaVu.txt)
