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

| Zone | Rows (layout units) | Holds |
| --- | --- | --- |
| Status bar | 11 to 23 | Time · message envelope, GPS, signal, battery |
| Picture | 54 to 150 | Ask, Mom, Dad, Messages or Tools as a 32 × 32 picture at three dots per pixel |
| Name | 160 | The card's name |
| State slot | 200 to 236 | One 16 × 12 glyph at three dots per pixel, or nothing |
| Bottom row | 248 to 256 | Where you are (five marks) or how far along (four rings) |

The home screen is a **ring of five cards**: Ask, Mom, Dad, Messages and Tools. Up and Down step around it, one card per press, so there is no menu to open and no list a child has to read. Five 6-unit marks on the bottom row show the position; the current card's mark is three times as long. While talking, playing or sending, four rings take their place, so the bottom row always answers one question: where am I, or how long is left.

- Ask, Messages and Tools share the face pictures' grid and a three-pixel stroke. Messages is a stack of envelopes; Tools is three sliders, because it is for grown-ups.
- Select plays a person's newest message, or opens Messages or Tools. Talk talks on a person's card, does nothing on Messages or Tools, and always goes home from a list.
- Lists keep a small title for grown-ups, then rows 32 units tall that reuse the card pictures at one dot per pixel, so a face means the same thing everywhere. The chosen row is a solid bar with one-unit rounded corners; a face on it sits on its own paper tile, never in negative. A small envelope at the end of a row marks a message nobody has heard. There is no Back row.
- Each card and row speaks its name as you land on it (the cues in `firmware/data/cues`), for children who can't read yet.

- Every status mark is exactly 12 units tall on the same baseline and drawn with 2-unit strokes. The time and the word GPS use the status bar's own 7 × 12 type with the same stroke, so letters and icons match. Marks sit 6 units apart.
- State glyphs are drawn with 2-pixel strokes on a 16 × 12 grid and share one drawing between both sizes, so the line weight is always a sixth of the height: the envelope in the status bar is the envelope in the state slot.
- Progress suits e-ink: every change is a slow refresh, so progress moves in four coarse steps (rings that fill), each a partial refresh, never a smooth bar, spinner or animation. Recording counts its 30 seconds; playback and sending count their bytes.
- State glyphs: envelope (new message), microphone (talking), speaker (playing), hourglass (waiting), check (delivered). One at a time.
- No arrows, key hints, counts or sentences. Faults meant for grown-ups ("Memory full. Ask a grown-up") are the only words, set in the state slot.
- Keep everything inside the panel's 10-unit clear border.
- Firmware ([paper.h](firmware/include/paper.h)) is the source. The simulator and bench draw activity screens in [paper.js](site/simulator/paper.js) on the same grid with the same glyphs (`menu-icons.bin`, `family-faces.bin`).

## Imagery

- The hero handset stands directly on the paper, cut out of its studio backdrop with a soft shadow. Its screen shows the firmware's New message frame, painted on with `python3 tools/brand/paint-screen.py`. Rebuild the cut-out with `python3 tools/brand/cut-hero.py`, then the social card with `node tools/brand/render-og.cjs`.
- Other product renders and CAD views sit on `--paper-2` or a pale grey-green plate.
- The component pictures in [site/assets/parts](site/assets/parts/) are rendered from [the assembly](site/assets/handset.glb) with one camera angle and lighting. To rebuild them after a CAD change, run `npm ci` and `npm run parts` in [tools/viewer](tools/viewer/).
- E-paper frames from [site/simulator/frames](site/simulator/frames/) render with `image-rendering: pixelated` inside a thin shell-colored bezel.

## Motion

Motion on the site follows the panel: discrete, calm and tied to what the reader does.

- **The story.** "How it works" pins a front view of the handset beside its side keys. Each beat lists firmware frames from `site/simulator/frames`, and the reader's scroll position inside a beat picks the frame, so scrolling drives the handset. A new frame arrives in three hard steps like the panel's partial refresh, and a new beat cleans with one dark flash like a full refresh. A ring marks the key being pressed, and four rings count the beats, the same mark the handset uses for progress.
- **The shelf.** On wide, tall screens "Every part is a lesson" stays pinned while its cards slide sideways, with a mono counter and a thin ink bar. Small screens keep the plain list.
- **The hero and the model.** Where scroll timelines are supported, the hero handset lifts and turns away as the page starts to move. The 3D model turns slowly on its turntable as the dark section passes, until the reader takes hold of it.
- Section titles rise out of their own baseline once; other elements fade up 18 px once. Buttons nudge their arrow on hover.
- Everything respects `prefers-reduced-motion`: frames swap without the refresh, the shelf stays a grid and nothing turns on its own.
