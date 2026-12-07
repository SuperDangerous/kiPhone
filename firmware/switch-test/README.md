# Four-button bench test

This USB serial program runs on the H707 and exercises the four B31 tactile switches. Family messaging, audio capture and the display remain in the handset application. The bench program reports actions and analog readings and can run from a bench USB supply.

## Wiring

Keep Talk between GPIO1 and ground with the internal pull-up. GPIO2 is ADC1_CH1 on the ESP32-S3. Connect a 10 kΩ resistor from 3.3 V to GPIO2 and a 39 kΩ resistor from GPIO2 to ground. From GPIO2, add three branches to ground, each through its switch and its own resistor. Use 20 kΩ for Up, 10 kΩ for Select and 4.99 kΩ for Down. Use 1% resistors and opposite contacts on each Omron. GPIO2 stays in analog mode with its internal pull-up disabled. [Espressif pin mapping](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/peripherals/gpio.html)

| Stable input | Nominal at 3.3 V | Accepted bench band |
|---|---:|---:|
| Released | 2.627 V | 2.460–2.800 V |
| Up | 1.879 V | 1.770–1.990 V |
| Select | 1.462 V | 1.360–1.560 V |
| Down | 1.012 V | 0.944–1.085 V |

The analysis sweeps all eight key combinations, ±1% resistors and ±3% supply, with a provisional ±15 mV allowance for conversion error. The sketch debounces a state for 30 ms, emits one event per release and ignores a stable multi-key chord. Check the actual converter, harness and supply while the modem transmits to qualify the thresholds shared with the B31 handset firmware. The closest multi-key band ends at 0.932 V. Send `?` over serial while holding each combination to read its voltage.

## Try the interaction

Run `pio run` from this folder to build. The target uses the same ESP32-S3 board profile as the project firmware. To use it on a spare bench board, load the bench build through PlatformIO and open a 115200 baud monitor. Loading it replaces the application on that board.

At startup the destination is Ask. Press Down to highlight Mom, then Select to choose her. Press and hold Talk to see the destination for that press. From home, Select reports playback. Press Up or Down to reopen the chooser. Select the Back entry to return to the previous destination. Talk while choosing also cancels and requires a fresh press before a talk event. Each release is required before the next menu step.

The source was compiled for ESP32-S3 with PlatformIO. A native test checks the modeled voltage bands, bounce, time-counter rollover, held keys, ambiguous chords, choice, playback and Back. To repeat it, run `c++ -std=c++14 test/navigation.cpp -o /tmp/b31-nav-test && /tmp/b31-nav-test`. Physical switch feel and measured ADC values still need the assembled handset.
