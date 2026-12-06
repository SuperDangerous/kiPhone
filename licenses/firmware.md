# Firmware assets and dependencies

The handwritten handset and simulator core use the repository's software license. The two raster font headers in `firmware/include/` were generated from DejaVu Sans Bold. Their typeface retains the Bitstream Vera and applicable Arev notices. The complete font terms are in [LICENSE-DejaVu.txt](../firmware/fonts/LICENSE-DejaVu.txt).

The seven WAVs in `firmware/data/cues/` are synthetic spoken menu words. They are generated from the word list and voice settings in [audio/generate.py](../firmware/audio/generate.py) with the built-in US English eSpeak NG voice. The generator uses FFmpeg to resample the audio. These development tools are installed separately. [eSpeak NG](https://github.com/espeak-ng/espeak-ng) · [FFmpeg](https://ffmpeg.org/)

## ESP32 build dependencies

PlatformIO downloads the following libraries while building the handset. The repository distributes the application source. Each upstream project supplies its own copyright and license terms, including its bundled components. Building the full application links code from these projects. When distributing a compiled image, account for the licenses of everything linked, including the display driver's corresponding-source requirements.

| Dependency | Use | Upstream license |
| --- | --- | --- |
| Arduino-ESP32 | ESP32-S3 runtime, SPI, NVS, I²S and LittleFS | [LGPL-2.1-or-later and component notices](https://github.com/espressif/arduino-esp32/tree/2.0.17) |
| GxEPD2 1.6.5 | E-paper controller | [GPL-3.0](https://github.com/ZinggJM/GxEPD2/blob/1.6.5/LICENSE) |
| Adafruit GFX and BusIO | Graphics and bus abstractions | [BSD-2-Clause](https://github.com/adafruit/Adafruit-GFX-Library/blob/master/license.txt) and [MIT](https://github.com/adafruit/Adafruit_BusIO/blob/master/LICENSE) |
| TinyGSM fork | SIM7670G cellular transport | [LGPL-3.0](https://github.com/lewisxhe/TinyGSM/blob/2b683fed319b24322ea8090c94e19528de9ed8d9/LICENSE) |
| ESP_SSLClient | TLS client for the cellular transport | [MIT and embedded component notices](https://github.com/mobizt/ESP_SSLClient/tree/aa7fb646bc21d7184aff7db5fcffd721f6c757ad) |

The ESP32 platform and LTE dependency revisions are pinned in [platformio.ini](../firmware/platformio.ini). GPIO assignments and modem startup follow LILYGO's open board documentation. [H707 reference](https://github.com/Xinyuan-LilyGO/LilyGo-Modem-Series/tree/fc7cd2a1759eae88c77c5a4b81e24406377e1900)
