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

The child holding kiPhone may not read yet. Screens speak in pictures, and a grown-up teaches the keys by pointing.

- **Who.** The face (or Ask's speech bubble) and name fill the middle of the screen.
- **What is happening.** One picture under the name: an envelope badge for a new message, a sound wave while talking or playing, an hourglass while waiting to send, a check once delivered. No sentences.
- **Which key.** Glyphs on the left edge sit beside the physical keys: a microphone by Talk, ▲ and ▼ by Up and Down, ▶ or ■ by Select. A solid black tab marks the key to press now. Their rows come from the CAD, so the glyph and the key line up on the real handset.
- **Status bar.** Signal and network, the time, a GPS pin once there is a fix, a waiting-message envelope and battery. Keep everything inside the panel's 10-unit clear border.
- Faults for grown-ups ("Memory full. Ask a grown-up") stay in words.
- Firmware ([paper.h](firmware/include/paper.h)) is the source. The simulator and bench draw activity screens in [paper.js](site/simulator/paper.js) with the same grid and the same glyphs from `menu-icons.bin`.

## Imagery

- The hero handset stands directly on the paper, cut out of its studio backdrop with a soft shadow. Its screen shows the firmware's New message frame, painted on with `python3 tools/brand/paint-screen.py`. Rebuild the cut-out with `python3 tools/brand/cut-hero.py`, then the social card with `node tools/brand/render-og.cjs`.
- Other product renders and CAD views sit on `--paper-2` or a pale grey-green plate.
- The component pictures in [site/assets/parts](site/assets/parts/) are rendered from [the assembly](site/assets/handset.glb) with one camera angle and lighting. To rebuild them after a CAD change, run `npm ci` and `npm run parts` in [tools/viewer](tools/viewer/).
- E-paper frames from [site/simulator/frames](site/simulator/frames/) render with `image-rendering: pixelated` inside a thin shell-colored bezel.

## Motion

Elements fade up 18 px once as they enter the viewport. Buttons nudge their arrow on hover. Everything respects `prefers-reduced-motion`.
