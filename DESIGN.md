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

### The dot grid

Everything on the panel is made of **dots**: squares of 3 × 3 panel pixels, a 160 × 266 dot screen. Pictures, glyphs, type, bars and discs all land on this grid, at a whole number of dots per art pixel. Nothing is anti-aliased, thresholded from a curve or scaled by a fraction, so nothing aliases or skews.

- **Margin:** 10 dots on every side.
- **Spacing scale:** 2, 4, 6, 10 and 16 dots. Every gap is one of these.
- **Strokes:** pictures use 3-pixel strokes at 3 dots per pixel; glyphs use 2-pixel strokes; status marks and small type use 2-dot stems.

| Zone | Dots | Holds |
| --- | --- | --- |
| Status bar | rows 10 to 19 | Time, then envelope, GPS, signal, battery |
| Picture | rows 36 to 132 | Ask, Mom, Dad, Messages or Tools: 32 × 32 pixel art at 3 dots per pixel |
| Name | baseline 166 | The card's name, in L |
| Slot | centred on row 206 | One state glyph, the count line, a fault, or nothing |
| Dot row | rows 246 to 254 | Where you are, or how far along |

### Pictures and glyphs

- The pictures are pixel art in [firmware/art/pictures.txt](firmware/art/pictures.txt), one character per dot. `python3 firmware/art/generate.py` bakes them into `firmware/include/b31_art.h`. Mom has a bob and a bun; Dad has glasses; Ask is a speech bubble. Messages is two envelopes; Tools is a spanner on the diagonal, open jaw at the top and ring at the bottom, symmetric about its own axis. The sleep screen's moon is a crescent, symmetric about its diagonal.
- Lists show the same 32 × 32 drawings at one dot per pixel, so a face means the same thing everywhere.
- **State glyphs**, 16 × 16 at 3 dots per pixel: microphone (talking), speaker (playing), hourglass (waiting), check (delivered), letter (arriving). They are mirror-symmetric where the object is, with straight or 45-degree edges. One at a time, in the slot.
- The letter in the slot and the envelope in the status bar are the same drawing.

### Type

One typeface, DejaVu Sans Bold, rendered by FreeType's own one-bit hinting at dot size and drawn 3 × 3, in three sizes. `python3 firmware/fonts/generate.py --b31` bakes them.

| Size | Dots | Used for |
| --- | --- | --- |
| L | 24 px em, 18-dot capitals | Card names and list titles |
| M | 17 px em, 13-dot capitals | List rows and the count line |
| S | 12 px em, 9-dot capitals | Status bar, readings and faults for grown-ups |

Every letter is followed by the same gap of empty dots (1 in S, 2 in M and L), so spacing stays even at small sizes. A title is always at least as large as the rows under it.

### The dot row

One indicator for everything that has a position: a row of 8-dot pixel discs, 14 dots apart, on the bottom row of every screen. **Filled means here or done; hollow means not here or not yet.**

- On a card: five dots, one per card in the ring of Ask, Mom, Dad, Messages and Tools. The current card's dot is filled. Up and Down step around the ring, one card per press.
- While talking, playing, sending or receiving: four dots fill one at a time. Every change is a slow refresh, so progress moves in four coarse steps, never a smooth bar, spinner or animation.
- On a list longer than one page: one dot per page.

### Count line

A card with something unheard says so in the slot: the number in a filled disc, then "message", "messages" or, on Ask, "answer", in M. The disc is the M capital height plus 8 dots, with the same odd or even width as the digits, so the digits' own ink sits exactly in the middle. The status bar's envelope says that something waits somewhere.

### Lists

Messages and Tools open as lists: the title in L at the left margin, then rows 40 dots tall, four to a page. Each row has a 32-dot picture with 4 dots of space around it, then the name in M, centred on the row.

- The chosen row is one dark bar with pixel-rounded corners, and everything on it is drawn in paper: the name, the envelope and the picture, 4 dots in from the bar's left, top and bottom edges.
- A face on the bar is not simply inverted, which would give it dark skin and white hair. It is drawn for the dark: skin and the inside of the bubble in paper, the drawing's own lines in ink, and a 1-dot paper outline around the whole figure. `firmware/art/generate.py` makes these from the ordinary pictures (`AskOnInk`, `MomOnInk`, `DadOnInk`).
- A row nobody has heard carries the status bar's envelope at its right end.
- Readings answer the row above them and sit directly under it in S, 6 dots below the bar: on Tools, what Where am I? found, once it has been asked. They cannot be chosen.
- Something unrelated to the rows sits apart at the foot of the page, under a 1-dot rule, its baseline on the dot row's bottom edge: on Tools, the memory card ("Memory card 2.0 GB" or "No memory card").
- There is no Back row: Talk always goes home.

### Status bar

The time on the left; envelope, GPS, signal and battery on the right. Every mark is 9 dots tall, the S capital height, on one baseline, with 2-dot strokes and 4-dot gaps.

### Everything else

- Select plays a person's newest message, or opens Messages or Tools. Talk talks on a person's card, does nothing on Messages or Tools, and always goes home from a list.
- Each card and row speaks its name as you land on it (the cues in `firmware/data/cues`), for children who can't read yet.
- No arrows or key hints. The only words are names, the count and faults meant for grown-ups ("Memory full. Ask a grown-up"), set in the slot in S.
- Firmware ([paper.h](firmware/include/paper.h)) is the source. The simulator and bench draw activity screens in [paper.js](site/simulator/paper.js) on the same grid with the same art and type (`eink-art.bin`, `paper-font.bin`, exported by `simulator/export_display.py`). [tools/eink/mock.py](tools/eink/mock.py) draws every state on one sheet for design review.

## Imagery

- The hero handset stands directly on the paper, cut out of its studio backdrop with a soft shadow. Its screen shows the firmware's New message frame, painted on with `python3 tools/brand/paint-screen.py`. Rebuild the cut-out with `python3 tools/brand/cut-hero.py`, then the social card with `node tools/brand/render-og.cjs`. Put the same frame on the 3D model's screen with `python3 tools/brand/screen-texture.py`.
- Other product renders and CAD views sit on `--paper-2` or a pale grey-green plate.
- Bought parts in [site/assets/parts](site/assets/parts/) are real photos, cut out onto a clear background at 640 × 480 with no plate behind them. Only use a photo whose licence allows reuse, and record its source and licence in [CREDITS.md](site/assets/parts/CREDITS.md). If there is no such photo of the exact part, a photo of the same kind of part is fine, as long as CREDITS.md says so.
- Printed parts, and bought parts still waiting for a photo, are rendered from [the assembly](site/assets/handset.glb) with one camera angle and lighting. To rebuild them after a CAD change, run `npm ci` and `npm run parts` in [tools/viewer](tools/viewer/). Files listed in CREDITS.md are skipped.
- A live e-paper screen (the simulator, the bench and the How it works story) is shown at a whole number of device pixels per dot, so every dot is the same size. [site.js](site/assets/site.js) sizes the handset drawing from the screen: it picks the largest width of 160 × k device pixels that fits, puts the screen's corner on a device pixel and scales the 480 × 800 frame with a transform and `image-rendering: pixelated`. On a 1x display that means 160 or 320 CSS pixels. Never size a live screen in percentages: layout rounds to 1/64 px and drops a row.
- Screens baked into a photo or render (the hero, the social card, the 3D model) are scaled smoothly with the picture around them.

## Motion

Motion on the site follows the panel: discrete, calm and tied to what the reader does.

- **The story.** "How it works" pins a front view of the handset beside its side keys. Each beat lists firmware frames from `site/simulator/frames`, and the reader's scroll position inside a beat picks the frame, so scrolling drives the handset. A new frame arrives in three hard steps like the panel's partial refresh, and a new beat cleans with one dark flash like a full refresh. A ring marks the key being pressed, and four rings count the beats, the same mark the handset uses for progress.
- **The shelf.** On wide, tall screens "Every part is a lesson" stays pinned while its cards slide sideways, with a mono counter and a thin ink bar. Small screens keep the plain list.
- **The hero and the model.** Where scroll timelines are supported, the hero handset lifts and turns away as the page starts to move. The 3D model turns slowly on its turntable as the dark section passes, until the reader takes hold of it.
- Section titles rise out of their own baseline once; other elements fade up 18 px once. Buttons nudge their arrow on hover.
- Everything respects `prefers-reduced-motion`: frames swap without the refresh, the shelf stays a grid and nothing turns on its own.
