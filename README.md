<p align="center"><img src="site/assets/handset.webp" width="520" alt="The kiPhone handset: a blue phone with an e-paper screen showing Mom's picture and “1 new message”, and four keys on its side"></p>

<h1 align="center"><img src="site/assets/brand/logo.svg" height="56" alt="kiPhone"></h1>

<p align="center"><strong>Your kid’s first phone that you build together.</strong><br>Four keys and no apps. Kids talk to the people they love and ask big questions.<br>You learn how a phone really works by making one.</p>

<p align="center"><a href="https://superdangerous.net/projects/kiphone/">Website</a> · <a href="https://superdangerous.net/projects/kiphone/simulator/">Try it in your browser</a> · <a href="https://superdangerous.net/projects/kiphone/build.html">Build guide</a> · <a href="https://github.com/SuperDangerous/kiPhone/releases/tag/b31.1">Release B31.1</a></p>

---

kiPhone is two things in equal measure:

- **A useful, minimal first phone.** Voice messages with family, text replies read aloud, and a safe place to ask questions. No browser, no feed, no app store. It only reaches the people you add.
- **A project you build with your kids.** Every part has a name and a job. Solder the keys, watch a voice turn into numbers, follow a message from the antenna to the network. The shell, firmware, relay and this documentation are all open.

## How a child uses it

The handset has an e-paper screen and four keys on its side. Each person is a picture, and the home screen is a ring of five picture cards: **Ask**, **Mom**, **Dad**, **Messages** and **Tools**. Marks at the bottom of the screen show which card you are on.

| Key | On a card | In a list (Messages or Tools) |
| --- | --- | --- |
| **Up / Down** | Step to the next or previous card | Move through the list |
| **Talk** (orange) | Hold and speak to the person on screen. Let go to send. | Go back home |
| **Select** | Play or stop their newest message, or open Messages or Tools | Play the message, or use the row |

When a message arrives, the phone taps once and the person's card says "1 new message" under their picture. After listening, holding Talk answers that person.

**Ask** is a separate conversation for questions. The relay sends the spoken question to an AI with instructions to answer in one or two short sentences suitable for a young child. Those instructions live on the relay you run, so you decide what is appropriate for your child. Messages to family never go to the AI.

## Start here

| I want to… | Start with |
| --- | --- |
| Try it without building anything | [Browser simulator](site/simulator/), which runs entirely in the page |
| See what to buy | [Bill of materials](hardware/BOM.md), with a picture of every part |
| Print a practice phone first | [Full mock-up plate](site/downloads/b31-kit.3mf): the shell plus printed stand-ins for every electronic part |
| Build a working handset | [Enclosure plate](site/downloads/b31-enclosure.3mf), then the [assembly guide](hardware/ASSEMBLY.md) |
| Flash the firmware | [B31 USB and LTE firmware](firmware/README.md) and [key calibration](firmware/switch-test/README.md) |
| Run the relay with real voices | [Simulator and local relay](simulator/README.md) |
| Change the enclosure | [Parametric CAD](hardware/) and the [64-body assembly](site/assets/handset.glb) |

## What's inside

| Part | B31 reference |
| --- | --- |
| Size | 69 × 127 × 22.7 mm, 70.31 mm wide over the keys |
| Screen | Good Display GDEY0426T82, 4.26″ e-paper, 480 × 800 portrait |
| Computer and radio | LILYGO T-SIM7670G-S3 H707 V1.1: ESP32-S3, LTE modem and GPS |
| Keys | Talk, Up, Select and Down on four Omron B3F-1000 switches |
| Sound | I²S microphone, amplifier and a 15 × 11 mm speaker |
| Extras | GPS patch antenna in the crown, coin motor for the arrival tap |
| Shell | Seven parts on one plate, 1 h 46 min and 45.2 g PLA. Two tabs and two M2 screws close it. |

## Project status

| Works today | Planned |
| --- | --- |
| Voice notes to and from Mom and Dad | Friends as contacts |
| Parent text replies, read aloud on the handset | Text shown on the screen |
| Ask, with answers for a young child | Location attached to a message |
| GPS fix on demand from the Tools card | A hosted relay for families who don't run their own |

The CAD assembly passes 2,016 pairwise interference checks and 273 sampled opening poses, and the firmware and voice flows have software tests. A populated handset still needs to confirm panel orientation, switch voltages under LTE load, battery fit, acoustics and end-to-end carrier delivery. If you build one, please share what you find.

## Serve the website locally

```sh
python3 -m http.server 8000 --bind 127.0.0.1 --directory site
```

Open [localhost:8000](http://127.0.0.1:8000/). Everything in `site/` is static, so you can copy it to any host, including a subdirectory. Node is only needed to rebuild the 3D viewer or re-render the parts pictures. The visual system for the site, simulator and docs is described in [DESIGN.md](DESIGN.md).

## Contributing and licences

Read the [contribution guide](CONTRIBUTING.md) to reproduce a change. Original software and general documentation use [MIT](LICENSE). Original mechanical designs, manufacturing instructions and their exports use [CERN-OHL-P-2.0](licenses/CERN-OHL-P-2.0.txt). See [third-party notices](NOTICE.md) for fonts, datasets, the PCB reference, the viewer and firmware dependencies.
