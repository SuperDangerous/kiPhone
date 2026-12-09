# Handset simulator and local relay

Try kiPhone without building one. The browser demo runs anywhere with no setup. The full voice bench runs a real relay on your computer, with actual recordings, transcription, spoken answers and grown-up controls for replies, signal and battery.

The public [browser demo](../site/simulator/) runs from a static directory. It shares the 480 × 800 display renderer, native one-bit font and CAD projections with the full simulator. It has scripted answers, in-memory mailboxes and optional microphone capture. Refreshing clears the session. All demo audio stays in the tab.

## Run the full voice bench

From the repository root, run `python3 simulator/launch.py`. The launcher starts a loopback relay and opens [the local handset](http://127.0.0.1:18773/). Pass `--no-open` to skip opening the browser. To run it in the foreground use `python3 simulator/server.py --port 18773`. Python 3.10+ and a C++17 compiler are required. The server compiles the H707 screen and interaction core from [the firmware sources](../firmware/).

| Input | On a card | In a list |
|---|---|---|
| Hold T, release | Talk to the person on screen, then send | Go back home |
| ↑ / ↓ | Step around the ring: Ask, Mom, Dad, Messages, Tools | Move to the previous or next row |
| Enter | Play or stop this person's message, or open Messages or Tools | Play the message, or use the row |

On the static site, the side keys also accept taps and holds. In the full bench the camera and grown-up controls accept clicks and the four handset inputs use the keyboard. Lists have no Back row: Talk always goes home. From Ask, press ↓ once to talk to Mom. Finishing a parent's reply addresses the next recording to its sender. A hold shorter than 280 ms is discarded.

### Audio and questions

Install FFmpeg for voice encoding and decoding. Spoken answers use the system `say` program on macOS or `espeak-ng` on Linux. For transcription, install whisper.cpp's `whisper-cli` on PATH and place `ggml-base.en.bin` in `~/.cache/kiphone/models/`. Set `KIPHONE_MODELS` to use another directory. Check `/api/health` for detected adapters. [whisper.cpp model setup](https://github.com/ggml-org/whisper.cpp#quick-start)

The grown-up controls can supply a typed phrase, inject a parent reply, play delivered audio and simulate signal loss. Direct family messages bypass the question model. In the Ask channel, French municipal population questions use the bundled Insee 2023 reference table. Other questions use a signed-in Codex CLI on PATH. The relay sends the transcript and recent Ask turns to that service. Answers, clarification and explicitly addressed family messages are distinct actions. Original family audio remains playable while captioning is pending.

Private recordings, receipts and the database live in the per-user kiPhone application data directory. On macOS this is `~/Library/Application Support/kiPhone`; Linux uses `$XDG_DATA_HOME/kiphone`. Existing installations continue to use their previous data and model directories. Set `KIPHONE_DATA` to override the data location and `KIPHONE_PORT` to change the launcher's port. Local family messages stay in a private test mailbox by default. [Optional TLS family gateway and WhatsApp adapter](gateway.md)

### Network and display simulation

A newly delivered Dad or Mom note produces one short tap once the handset is quiet. Both simulators animate the handset and use browser vibration when available. Reduce Motion suppresses the visual movement.

The simulated uplink defaults to 256 kb/s or 64 kb/s in weak coverage. The selectable profiles are 64, 256 and 1,000 kb/s. The downlink is twice the effective uplink. The relay measures the actual encoded Opus or PCM payload. After the local relay receives the recording, simulated network progress begins once the first bytes move. The relay checkpoints progress and resumes after outages or restarts.

The pinned display driver specifies a 1.6 s full refresh and a 0.6 s partial update. The simulator models changed pixels, retained pixels, a six-write cleaning interval, wake-up cleaning and a single pending frame. Reduce Motion settles frames immediately. Optical performance needs confirmation on a physical panel.

## Development

From this directory:

```sh
python3 test_radio.py
python3 test_workers.py
python3 test_field.py
npm ci
npx playwright install chromium
npm test
```

The Python checks need FFmpeg, OpenSSL and a C++ compiler. The JavaScript smoke test serves a temporary local site and exercises navigation, mock replies and a simulated microphone on desktop and mobile layouts. Set `KIPHONE_CHROMIUM` to a browser executable to override Playwright's browser.

The other browser suites exercise a running, disposable relay. Set `KIPHONE_TEST_URL`, `KIPHONE_TEST_OUTPUT` and `KIPHONE_TEST_WAV` to a local test URL, output directory and synthetic microphone WAV. The spoken suite expects a recording asking “Why does the sky look blue?”, plus working transcription, Codex and speech synthesis. The recovery suite starts its own relay. Avoid running integration tests against a personal mailbox.

Run `python3 export_display.py` after changing the firmware's home screen or glyphs. It rebuilds the public demo's frame PNGs, font ROM and icon ROM using a temporary data store. The retained CAD projections correspond to the same B31 revision as the manufacturing files.
