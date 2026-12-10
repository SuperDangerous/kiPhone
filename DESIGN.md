# Design system

kiPhone should feel like one calm, carefully made object: the handset, the website, the simulator, the test bench and these docs. This page is the reference for anyone changing how any of them look or read.

## Principles

1. **Calm like e-paper.** Warm paper ground, deep ink and generous space. Only product imagery carries depth. Avoid gradients, glows and decorative shadows elsewhere.
2. **One warm key.** Signal orange is the Talk key. Use it for the single most important action on a screen, for active states and for the Talk key itself, and nowhere else.
3. **Speak like an instrument.** Measurements, revisions, pins and labels use the monospace voice at a small size. Prose stays in the sans and reads like a person talking.
4. **The object is the hero.** Product images sit on soft, tinted plates with one corner radius. Show the real e-paper screens rather than describing them.
5. **Four-key rhythm.** Four-column grids and four-step stories echo the four keys.

## Logo

<img src="site/assets/brand/logo.svg" height="44" alt="kiPhone logo">

The mark is the handset itself: a forest body, a paper screen with a friendly face and the orange Talk key on its side. The wordmark is Instrument Sans at weight 640 and 90% width, with the dot of the i in Talk-key orange. Together they say what kiPhone is: a real phone, made friendly, with one key that matters.

- Files live in [site/assets/brand](site/assets/brand/): `logo.svg` (on paper), `logo-reverse.svg` (on forest), `mark.svg`, `wordmark.svg` and `icon.svg`, the app icon used for favicons. `logo-inline.html` is the same lockup using `currentColor`, for pages that inline it.
- Regenerate them with `python3 tools/brand/make-logo.py` (needs `fonttools` and `brotli`). The PNG favicons and the social card come from `node tools/brand/render-og.cjs` and a Playwright screenshot of `icon.svg`.
- Keep clear space of at least the height of the screen around the lockup. Use the mark alone only at 32 px and below, or as an app icon.
- Don't recolour the Talk key or the tittle, stretch the mark or set "kiPhone" in another typeface. In running text, write kiPhone with a lowercase k.
- The homepage title repeats the orange tittle in live text: the wordmark is a dotless ı with an orange dot drawn by CSS, and screen readers get "kiPhone".

## Navigation

The header holds the logo, the revision, up to five links and one dark call to action ("Try it" on most pages). Below 900 px the links fold into a full-screen menu with large numbered rows, opened by a 44 px button. On the build guide, the contents become a sticky, swipeable chip bar on small screens, and the simulator adds large touch keys under the handset.

## Tokens

| Token | Value | Use |
| --- | --- | --- |
| `--paper` | `#f4f2ea` | Page background |
| `--paper-2` | `#ebe8dd` | Alternate sections, footer |
| `--card` | `#fbfaf6` | Cards, inputs |
| `--ink` | `#13211e` | Text, primary buttons |
| `--ink-2` / `--ink-3` | `#3d4c47` / `#5d6a65` | Body copy / labels |
| `--line` / `--line-2` | `#d8d3c5` / `#c4bfb0` | Rules / control borders |
| `--forest` | `#12302b` | Dark sections |
| `--signal` | `#ff8f4a` | Talk key, main action. Text on it is `#24140a`. |
| `--signal-ink` | `#a8410f` | Orange text and focus rings on paper (AA contrast) |

Radius is 18 px for plates and large cards, 10 px for small cards and fully rounded for buttons and chips. The site tokens live at the top of [site/style.css](site/style.css). The test bench and parent inbox repeat them in [simulator/web](simulator/web/).

## Type

- **Instrument Sans** (variable, OFL) for headings and text. Headings use weight 600, a slightly condensed width (88 to 92%) and tight tracking.
- **Geist Mono** (variable, OFL) for labels, measurements, key caps and status text.

Both are self-hosted in [site/assets/fonts](site/assets/fonts/) with their licences. The site makes no third-party requests, with one exception: on the published host only, [site/assets/site.js](site/assets/site.js) loads Plausible for cookie-free, aggregate page counts. Local copies, previews and tests never load it. The relay serves the same files to the local test bench.

## Words

The person holding kiPhone is a child. The person reading the website is usually a parent. Write for both.

- Name keys exactly as printed: **Talk**, **Up**, **Select**, **Down**. Name people as the screen does: **Mom**, **Dad**, **Ask**.
- On the handset, use pictures instead of words (see E-ink screens). In help a grown-up reads to a child, use short sentences that start with a verb: "Hold to talk. Let go to send." Avoid technical words like destination, transport, payload or upload.
- On the website, lead with what kiPhone does for a family and what it teaches, then the engineering.
- Be honest about status. Mark anything that isn't built yet as planned.
- Don't use em dashes or arrow chains in prose. Use full sentences.

## E-ink screens

The child holding kiPhone may not read yet. Every screen follows one structure, and grown-ups teach the keys, so the screen carries no instructions.

| Zone | Panel pixels | Holds |
| --- | --- | --- |
| Status bar | rows 42 to 66 | Time · message envelope, GPS, signal, battery |
| Picture | rows 128 to 368 | Ask, Mom, Dad, Messages or Tools, 240 pixels square |
| Name | baseline 446 | The card's name |
| Slot | rows 520 to 632 | One state glyph, or "2 new messages" in words, or nothing |
| Bottom row | centred on 738 | Where you are (five dashes) or how far along (four rings) |

The home screen is a **ring of five cards**: Ask, Mom, Dad, Messages and Tools. Up and Down step around it, one card per press, so there is no menu to open and no list a child has to read. Five short rounded dashes on the bottom row show the position; the current card's dash is longer and heavier. While talking, playing or sending, four rings take their place, so the bottom row always answers one question: where am I, or how long is left.

- **Drawn for the panel's own pixels.** Every picture and glyph is drawn once on a 100 × 100 design grid in [firmware/art/generate.py](firmware/art/generate.py), then rasterised at the exact size it is shown, with 8× supersampling cut to one bit. Nothing is a small bitmap scaled up, so curves stay smooth and strokes stay even (5 to 7 pixels at every size). Run `python3 firmware/art/generate.py` after changing a drawing; it writes `firmware/include/b31_art.h`.
- **One typeface.** Text uses Instrument Sans, the site's typeface, baked to one bit at four sizes by `python3 firmware/fonts/generate.py --b31`: 60 px bold for card names, 44 px for list rows and counts, 34 px for list titles and readings, 31 px for the status bar's time and GPS.
- **Margins.** A 30-pixel margin on every side. Text, pictures and marks never come closer to the edge.
- **New messages in words.** A card with something unheard says so under the name: a count in a solid disc, then "new message", "new messages" or, on Ask, "new answer". A grown-up can read it out, and the number means something even before a child reads. The status bar's envelope says that something waits somewhere.
- Ask, Messages and Tools share the faces' stroke. Mom has a bob and a bun; Dad has glasses. Messages is two envelopes; Tools is three sliders, because it is for grown-ups.
- Select plays a person's newest message, or opens Messages or Tools. Talk talks on a person's card, does nothing on Messages or Tools, and always goes home from a list.
- **Lists** keep a small title for grown-ups, then rows 92 pixels tall: a 64-pixel head drawn for that size, then the name. The chosen row is a solid bar with fully rounded ends; its face sits on a paper disc, so a face is never shown in negative. "new" at the end of a row marks a message nobody has heard. Readings on Tools sit under a thin rule and cannot be chosen. There is no Back row.
- Each card and row speaks its name as you land on it (the cues in `firmware/data/cues`), for children who can't read yet.
- **Status bar.** Every mark is 24 pixels tall, the cap height of the time, on one baseline, with 5-pixel strokes. Marks sit 18 pixels apart.
- **Progress suits e-ink.** Every change is a slow refresh, so progress moves in four coarse steps (rings that fill), each a partial refresh, never a smooth bar, spinner or animation. Recording counts its 30 seconds; playback and sending count their bytes.
- **State glyphs:** microphone (talking), speaker (playing), hourglass (waiting), check (delivered), letter (arriving). One at a time.
- No arrows or key hints. The only words are names, the new-message count and faults meant for grown-ups ("Memory full. Ask a grown-up"), set in the slot.
- Firmware ([paper.h](firmware/include/paper.h)) is the source. The simulator and bench draw activity screens in [paper.js](site/simulator/paper.js) on the same grid with the same art and type (`eink-art.bin`, `paper-font.bin`, exported by `simulator/export_display.py`).

## Imagery

- The hero handset stands directly on the paper, cut out of its studio backdrop with a soft shadow. Its screen shows the firmware's New message frame, painted on with `python3 tools/brand/paint-screen.py`. Rebuild the cut-out with `python3 tools/brand/cut-hero.py`, then the social card with `node tools/brand/render-og.cjs`. Put the same frame on the 3D model's screen with `python3 tools/brand/screen-texture.py`.
- Other product renders and CAD views sit on `--paper-2` or a pale grey-green plate.
- Bought parts in [site/assets/parts](site/assets/parts/) are real photos, cut out onto a clear background at 640 × 480 with no plate behind them. Only use a photo whose licence allows reuse, and record its source and licence in [CREDITS.md](site/assets/parts/CREDITS.md). If there is no such photo of the exact part, a photo of the same kind of part is fine, as long as CREDITS.md says so.
- Printed parts, and bought parts still waiting for a photo, are rendered from [the assembly](site/assets/handset.glb) with one camera angle and lighting. To rebuild them after a CAD change, run `npm ci` and `npm run parts` in [tools/viewer](tools/viewer/). Files listed in CREDITS.md are skipped.
- E-paper frames from [site/simulator/frames](site/simulator/frames/) are drawn at the panel's own resolution, so they scale smoothly; never set `image-rendering: pixelated` on them, which drops pixels when a frame is shown smaller.

## Motion

Motion on the site follows the panel: discrete, calm and tied to what the reader does.

- **The story.** "How it works" pins a front view of the handset beside its side keys. Each beat lists firmware frames from `site/simulator/frames`, and the reader's scroll position inside a beat picks the frame, so scrolling drives the handset. A new frame arrives in three hard steps like the panel's partial refresh, and a new beat cleans with one dark flash like a full refresh. A ring marks the key being pressed, and four rings count the beats, the same mark the handset uses for progress.
- **The shelf.** On wide, tall screens "Every part is a lesson" stays pinned while its cards slide sideways, with a mono counter and a thin ink bar. Small screens keep the plain list.
- **The hero and the model.** Where scroll timelines are supported, the hero handset lifts and turns away as the page starts to move. The 3D model turns slowly on its turntable as the dark section passes, until the reader takes hold of it.
- Section titles rise out of their own baseline once; other elements fade up 18 px once. Buttons nudge their arrow on hover.
- Everything respects `prefers-reduced-motion`: frames swap without the refresh, the shelf stays a grid and nothing turns on its own.
