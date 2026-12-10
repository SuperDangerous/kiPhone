// The SSD1677 drives the previous and next bitmaps together. These optical
// phases approximate the pigment response. Durations come from GxEPD2_426_GDEQ0426T82.
function createPaperPanel(canvas) {
  const glass = canvas.getContext("2d");
  const motion = matchMedia("(prefers-reduced-motion: reduce)");
  const paper = [241, 239, 228],
    pigment = [24, 35, 31];
  const light = `rgb(${paper})`,
    dark = `rgb(${pigment})`;
  const tint = (density) =>
    paper.map((value, i) => Math.round(value + density * (pigment[i] - value)));
  // Entries are pigment density for white→white, white→black, black→white,
  // black→black. Only the two changing pairs move during a partial refresh.
  const partial = [
    [65, [0, 0.25, 0.76, 1]],
    [207, [0, 0.78, 0.3, 1]],
    [374, [0, 0.97, 0.09, 1]],
  ];
  const full = [
    [79, [0.87, 0.87, 0.12, 0.12]], // Inverse of the previous image
    [498, [0.17, 0.17, 0.08, 0.08]],
    [858, [0.02, 0.02, 0.05, 0.05]], // Wash out the old image
    [1182, [0, 0.55, 0.03, 0.58]],
    [1485, [0, 0.94, 0.01, 0.94]],
  ];
  glass.fillStyle = light;
  glass.fillRect(0, 0, canvas.width, canvas.height);
  const blank = glass.getImageData(0, 0, canvas.width, canvas.height);
  let settled = blank;
  const phaseImage = glass.createImageData(canvas.width, canvas.height);
  let active = null,
    pending = null,
    timer,
    writes = 0,
    dirty = 0,
    pendingBusy = false,
    awake = true,
    coldStart = false;
  canvas.dataset.refresh = "idle";

  function same(a, b) {
    // All submitted images use the same opaque two-colour palette.
    for (let i = 0; i < a.data.length; i += 4)
      if (a.data[i] !== b.data[i]) return false;
    return true;
  }
  function paintPhase(levels, target) {
    const colours = levels.map(tint);
    for (let i = 0; i < phaseImage.data.length; i += 4) {
      const oldBlack = settled.data[i] === pigment[0];
      const newBlack = target.data[i] === pigment[0];
      const colour = colours[Number(oldBlack) * 2 + Number(newBlack)];
      phaseImage.data[i] = colour[0];
      phaseImage.data[i + 1] = colour[1];
      phaseImage.data[i + 2] = colour[2];
      phaseImage.data[i + 3] = 255;
    }
    glass.putImageData(phaseImage, 0, 0);
  }
  function finish() {
    clearTimeout(timer);
    settled = active;
    glass.putImageData(settled, 0, 0);
    active = null;
    canvas.dataset.refresh = "idle";
    const next = pending, nextBusy = pendingBusy;
    pending = null;
    if (next) submit(next, nextBusy);
  }
  function drive(target, clean, done) {
    canvas.dataset.refresh = clean ? "full" : "partial";
    const phases = clean ? full : partial;
    const duration = clean ? 1600 : 600;
    const start = performance.now();
    let phase = -1;
    function advance() {
      const elapsed = performance.now() - start;
      if (elapsed >= duration) return done();
      let latest = phase;
      while (latest + 1 < phases.length && elapsed >= phases[latest + 1][0])
        latest++;
      if (latest !== phase) paintPhase(phases[latest][1], target);
      phase = latest;
      const due = phases[phase + 1]?.[0] ?? duration;
      timer = setTimeout(advance, Math.ceil(due - elapsed));
    }
    advance();
  }
  function submit(image, busy = false) {
    if (!awake) return;
    if (active) {
      // The firmware overwrites a single pending frame while BUSY is high.
      pending = same(image, active) ? null : image;
      pendingBusy = busy;
      return;
    }
    if (writes && same(settled, image)) return;
    active = image;
    // A full clean every sixth write, as on the handset, but never in the
    // middle of talking, sending or playing: it waits for a calm frame.
    const clean = !writes || (!busy && dirty >= 6);
    writes++;
    dirty = clean ? 0 : dirty + 1;
    const erase = coldStart;
    coldStart = false;
    if (motion.matches) return finish();
    if (erase) {
      // After ep.init(initial=true), the driver's first RAM write calls
      // clearScreen(white), then ep.display(false) writes the first image.
      drive(blank, true, () => {
        settled = blank;
        glass.putImageData(blank, 0, 0);
        drive(image, true, finish);
      });
    } else drive(image, clean, finish);
  }
  motion.addEventListener("change", () => {
    if (motion.matches && active) finish();
  });
  return {
    submit,
    dark,
    light,
    power(on, retained) {
      if (on === awake) return;
      awake = on;
      coldStart = on;
      if (!on) {
        clearTimeout(timer);
        active = pending = null;
        if (!writes && retained) settled = retained;
        glass.putImageData(settled, 0, 0);
        canvas.dataset.refresh = "idle";
      }
      writes = 0; // The next power-up starts with a cleaning cycle.
    },
  };
}

// Home pixels come directly from the board's C++ renderer. Menu pages use the
// same one-bit font ROM and draw into the same physical panel resolution.
// A page load establishes the current inbox. Later family arrivals give the
// same short tap as the handset after transfer and while audio is quiet.
function createInboxHaptics() {
  let previous, pending = new Set(), animation, vibratingUntil = 0;
  return (snapshot, quiet) => {
    const unread = new Set(snapshot.notes.filter(n => n.dir === "in" &&
      (n.who === "Mom" || n.who === "Dad") && n.state === "delivered" && !n.heard
    ).map(n => n.id));
    if (previous && snapshot.mode !== "Off")
      for (const id of unread) if (!previous.has(id)) pending.add(id);
    previous = unread;
    for (const id of pending) if (!unread.has(id)) pending.delete(id);
    if (snapshot.mode === "Off") pending.clear();
    if (!quiet) {
      if (performance.now() < vibratingUntil) {
        animation?.cancel();
        navigator.vibrate?.(0);
        vibratingUntil = 0;
      }
    } else if (pending.size) {
      pending.clear();
      vibratingUntil = performance.now() + 150;
      navigator.vibrate?.(150);
      if (!matchMedia("(prefers-reduced-motion: reduce)").matches) {
        const handset = document.querySelector(".views, .workbench");
        animation = handset?.animate([
          {translate: "0"}, {translate: "-2px"}, {translate: "2px"}, {translate: "0"}
        ], {duration: 50, iterations: 3});
      }
    }
  };
}
const updateInboxHaptics = createInboxHaptics();

const radio3d = (() => {
  const ink = document.querySelector("#ink");
  const panel = createPaperPanel(ink);
  const target = document.createElement("canvas");
  target.width = ink.width;
  target.height = ink.height;
  const ctx = target.getContext("2d", { willReadFrequently: true });
  const frame = () => ctx.getImageData(0, 0, target.width, target.height);
  const spoken = document.querySelector("#spokenScreen");
  const { dark, light } = panel;
  // Everything here is drawn in dots of 3 x 3 panel pixels, as paper.h does on B31.
  const width = ink.width,
    height = ink.height;
  let fonts,
    page = "",
    index = 0,
    detail,
    entries = [],
    signature = "",
    lastFrame = "";
  // The pictures and glyphs from firmware/art/generate.py, in b31_art.h order.
  const artNames = ["Ask", "Mom", "Dad", "Messages", "Tools",
    "Mic", "Speaker", "Wait", "Check", "Moon", "Mail", "Dot", "Ring",
    "AskOnInk", "MomOnInk", "DadOnInk"];
  let art;
  fetch("eink-art.bin")
    .then(async (response) => {
      if (!response.ok) return;
      const data = new DataView(await response.arrayBuffer());
      const count = data.getUint8(0), sprites = {};
      for (let i = 0; i < count && i < artNames.length; i++)
        sprites[artNames[i]] = {
          w: data.getUint16(1 + 8 * i, true),
          h: data.getUint16(3 + 8 * i, true),
          at: 1 + 8 * count + data.getUint32(5 + 8 * i, true),
        };
      art = { data, sprites };
      lastFrame = "";
      draw();
    })
    .catch(() => {});
  // The B31 dot grid from paper.h: a 160 x 266 dot screen, 10-dot margin.
  const D = 3, dotsW = width / D, margin = 10;
  const pictureTop = 36, nameBase = 166, slotMid = 206, dotRowTop = 246, dotSize = 8, dotPitch = 14;
  const S = 0, M = 1, L = 2;
  let stepTimer;
  const artW = (name) => art?.sprites[name]?.w || 0;
  const artH = (name) => art?.sprites[name]?.h || 0;
  function fill(x, y, w, h, inkOn = true) {
    ctx.fillStyle = inkOn ? dark : light;
    ctx.fillRect(x, y, w, h);
  }
  const dots = (x, y, w, h, inkOn = true) => fill(x * D, y * D, w * D, h * D, inkOn);
  // A picture at k dots per art pixel, its corner at dot (x, y) (paper.h blit()).
  function blit(name, x, y, k = 1, inkOn = true) {
    if (name === "Letter") name = "Mail";
    const sprite = art?.sprites[name];
    if (!sprite) return false;
    const stride = (sprite.w + 7) >> 3;
    for (let r = 0; r < sprite.h; r++)
      for (let c = 0; c < sprite.w; c++)
        if (art.data.getUint8(sprite.at + r * stride + (c >> 3)) & (128 >> (c & 7))) dots(x + c * k, y + r * k, k, k, inkOn);
    return true;
  }
  // A bar with pixel-rounded corners (paper.h bar()).
  function bar(x, y, w, h, steps, inkOn = true) {
    for (let r = 0; r < h; r++) {
      const k = r < steps.length ? steps[r] : h - 1 - r < steps.length ? steps[h - 1 - r] : 0;
      dots(x + k, y + r, w - 2 * k, 1, inkOn);
    }
  }
  // A pixel disc of diameter d with its box at (x, y) (paper.h disc()).
  function disc(x, y, d, inkOn = true) {
    for (let yy = 0; yy < d; yy++)
      for (let xx = 0; xx < d; xx++) {
        const dx = 2 * xx + 1 - d, dy = 2 * yy + 1 - d;
        if (dx * dx + dy * dy <= d * d + 2 * d) dots(x + xx, y + yy, 1, 1, inkOn);
      }
  }
  fetch("paper-font.bin")
    .then(async (r) => {
      if (!r.ok) throw Error("The kiPhone font is unavailable");
      const bytes = await r.arrayBuffer();
      fonts = new DataView(bytes);
      lastFrame = "";
      draw();
    })
    .catch(() => {
      /* The firmware home image also contains the native glyphs. */
    });

  function printable(value) {
    return String(value)
      .replace(/[’‘]/g, "'")
      .replace(/[“”]/g, '"')
      .replace(/[–—]/g, "-")
      .replace(/…/g, "...")
      .replace(/·/g, "/");
  }
  function glyph(char, style) {
    const code = char.charCodeAt(0);
    const i = code >= 32 && code <= 126 ? code - 32 : 31;
    const table = fonts.getUint16(style * 2, true);
    const height = fonts.getUint8(table);
    const stride = Math.ceil(height / 8);
    const offset = fonts.getUint16(table + 1 + i * 2, true);
    const end = fonts.getUint16(table + 3 + i * 2, true);
    return {
      start: table + 193 + offset,
      width: (end - offset) / stride,
      height,
      stride,
    };
  }
  // Glyphs carry their ink then a gap; a word's width leaves the last gap off.
  const gapOf = (style) => (style === S ? 1 : 2);
  function advance(value, style) {
    return fonts ? [...printable(value)].reduce((n, c) => n + glyph(c, style).width, 0) : printable(value).length * 8;
  }
  const measure = (value, style) => (value ? advance(value, style) - gapOf(style) : 0);
  function paintGlyphs(value, style, pixel) {
    let x = 0;
    for (const c of printable(value)) {
      if (!fonts) return;
      const g = glyph(c, style);
      for (let col = 0; col < g.width; col++)
        for (let row = 0; row < g.height; row++)
          if (fonts.getUint8(g.start + col * g.stride + (row >> 3)) & (1 << (row % 8))) pixel(x + col, row);
      x += g.width;
    }
  }
  // Where a style's capitals sit in its glyph box, as paper.h caps().
  const capsCache = {};
  function caps(style) {
    if (capsCache[style]) return capsCache[style];
    let top = 255, base = 0;
    paintGlyphs("H", style, (_, y) => { top = Math.min(top, y); base = Math.max(base, y + 1); });
    return (capsCache[style] = { top, base });
  }
  const capHeight = (style) => caps(style).base - caps(style).top;
  // Text on a baseline, in dots, centred without x; it steps down a size, then ends in "...".
  function text(value, baseline, style, x = -1, inkOn = true, room = 0) {
    if (!fonts) return 0;
    if (!room) room = x < 0 ? dotsW - 2 * margin : dotsW - margin - x;
    while (style > S && measure(value, style) > room) style--;
    value = fit(value, room, style);
    const w = measure(value, style), left = x < 0 ? Math.floor((dotsW - w) / 2) : x;
    const top = baseline - caps(style).base;
    paintGlyphs(value, style, (dx, dy) => dots(left + dx, top + dy, 1, 1, inkOn));
    return w;
  }
  function fit(value, max, style) {
    value = printable(value);
    if (measure(value, style) <= max) return value;
    while (value.length && advance(value + "...", style) > max) value = value.slice(0, -1);
    return value + "...";
  }
  let cueTimer, gpsTimer;
  let gpsPhase = "off";
  function resetGps() {
    clearTimeout(gpsTimer);
    gpsPhase = "off";
  }
  function toggleGps() {
    if (gpsPhase === "searching") resetGps();
    else {
      gpsPhase = "searching";
      // A fixed public landmark exercises the display without locating the browser.
      gpsTimer = setTimeout(() => { gpsPhase = "fixed"; draw(); }, 2300);
    }
    draw();
  }
  function silenceCue() {
    clearTimeout(cueTimer);
    if (window.speechSynthesis?.speaking) window.speechSynthesis.cancel();
  }
  function announceSelection(text) {
    silenceCue();
    if (!window.speechSynthesis) return;
    if (text === undefined) {
      if (!page) return;
      const selected = entries[index];
      if (!selected || selected[2] === "None") return;
      text = selected[0];
    }
    const said = text;
    cueTimer = setTimeout(() => {
      if (document.hidden || state.mode !== "Ready") return;
      const now = page ? entries[index]?.[0] : (away || state.target);
      if (now !== said) return;
      const voice = window.speechSynthesis.getVoices().find(v => v.localService && v.lang.startsWith("en"));
      if (!voice) return;
      const line = new SpeechSynthesisUtterance(said);
      line.voice = voice; line.lang = voice.lang; line.rate = 0.94;
      window.speechSynthesis.speak(line);
    }, 450);
  }
  window.addEventListener("blur",silenceCue);
  document.addEventListener("keydown",silenceCue);
  // The home screen is a ring of five cards, as in paper.h. A person's card is
  // the firmware's own frame; Messages and Tools are drawn here on the same grid.
  const ring = ["Ask", "Mom", "Dad", "Messages", "Tools"];
  const people = ["Ask", "Mom", "Dad"];
  let away = null; // "Messages" or "Tools" while one of those cards shows.
  // The dot row (paper.h dotRow()): filled where lit, hollow elsewhere. It
  // shows the place in the ring, progress and list pages alike.
  function dotRow(n, lit) {
    const x0 = Math.floor((dotsW - (n - 1) * dotPitch - dotSize) / 2);
    for (let i = 0; i < n; i++) blit(lit(i) ? "Dot" : "Ring", x0 + i * dotPitch, dotRowTop);
  }
  const place = (at, n = ring.length) => dotRow(n, (i) => i === at);
  const progress = (done) => dotRow(4, (i) => i < done);
  // "1 message": the count in a disc, centred on the digits' ink (paper.h countLine()).
  function countLine(count, one, many) {
    const number = String(Math.min(count, 99)), words = count === 1 ? one : many;
    let inkTop = 255, inkBottom = -1;
    paintGlyphs(number, M, (_, y) => { inkTop = Math.min(inkTop, y); inkBottom = Math.max(inkBottom, y); });
    const iw = measure(number, M), ih = inkBottom - inkTop + 1, cap = capHeight(M);
    let d = cap + 8;
    if ((d - iw) % 2) d++;
    const gap = 6, x = Math.floor((dotsW - (d + gap + measure(words, M))) / 2), top = slotMid - Math.floor(d / 2);
    disc(x, top, d);
    const y0 = top + Math.floor((d - ih) / 2) - inkTop, x0 = x + Math.floor((d - iw) / 2);
    paintGlyphs(number, M, (dx, dy) => dots(x0 + dx, y0 + dy, 1, 1, false));
    text(words, top + Math.floor((d - cap) / 2) + cap, M, x + d + gap);
  }
  const picture = (name) => blit(name, Math.floor((dotsW - 3 * artW(name)) / 2), pictureTop, 3);
  const slotGlyph = (name) => {
    if (name === "Letter") name = "Mail";
    blit(name, Math.floor((dotsW - 3 * artW(name)) / 2), slotMid - Math.floor((3 * artH(name)) / 2), 3);
  };
  function go(name, focus = 0) {
    if (page === "Device") resetGps();
    page = name;
    entries = [];
    index = focus;
    signature = lastFrame = "";
    draw();
    announceSelection();
    if (name === "Inbox") tell("Up and Down pick a message. Select plays it.");
    else if (name === "Device") tell("Grown-up tools. Select uses the highlighted row.");
  }
  async function back() {
    if (state.replyTo) await api("back-home");
    go("");
    tell("Back to the " + (away || state.target) + " card.");
  }
  // Up and Down step around the ring. Landing on a person also makes them the target.
  async function step(dir) {
    if (state?.mode === "Off") return;
    window.focusPaper();
    const at = ring.indexOf(away || state.target);
    const next = ring[(at + dir + ring.length) % ring.length];
    if (people.includes(next)) {
      away = null;
      await api("target", { who: next });
    } else {
      away = next;
      if (state.replyTo) await api("back-home");
      tell(next === "Messages" ? "Press Select to see every message." : "Tools are for grown-ups. Press Select to open them.");
    }
    lastFrame = "";
    draw();
    announceSelection(next);
  }
  const pageTitle = (key) => ({ Inbox: "Messages", Device: "Tools" })[key] || key;
  function options() {
    if (page === "Device") {
      const rows = [];
      const failed = state.notes.find((n) => n.dir === "out" && n.state === "failed");
      if (upload && !uploading)
        rows.push(
          ["Try sending again", async () => { go(""); await sendDraft(true); }, "Retry"],
          ["Delete recording", () => { discardDraft(); go(""); }, "Discard"],
        );
      else if (failed)
        rows.push(["Try sending again", async () => { await api("retry", { id: failed.id }); go(""); }, "Retry"]);
      rows.push([gpsPhase === "searching" ? "Stop looking" : "Where am I?", toggleGps, "None", "locate"]);
      return rows;
    }
    if (page === "Inbox") {
      const incoming = state.notes.filter((n) => n.dir === "in" && n.state === "delivered");
      if (!incoming.length) return [["No messages yet", () => {}, "None"]];
      // The face says who; "new" marks what nobody has heard yet.
      return incoming.map((n) => [
        n.who,
        async () => {
          // Switch to the sender and start playing before drawing, so the
          // screen goes straight from the list to them, with no stray card.
          away = null;
          page = ""; entries = []; signature = lastFrame = "";
          if (people.includes(n.who) && n.who !== state.target) await api("target", { who: n.who });
          await api("listen", { id: n.id });
          draw();
        },
        n.who,
        n.id,
        !n.heard,
      ]);
    }
    return [];
  }
  function hints() {
    const set = (id, text) => { document.querySelector(id).textContent = text; };
    if (page) {
      set("#hintTalk", "Go back home.");
      set("#hintNav", "Move up or down the list.");
      set("#hintSelect", page === "Inbox" ? "Play the highlighted message." : "Use the highlighted row.");
    } else if (away) {
      set("#hintTalk", "Find a face first, then talk.");
      set("#hintNav", "Step to the next picture.");
      set("#hintSelect", away === "Messages" ? "Open every message." : "Open the grown-up tools.");
    } else {
      set("#hintTalk", "Hold to talk. Let go to send.");
      set("#hintNav", "Step to the next picture.");
      set("#hintSelect", "Play or stop a message.");
    }
  }
  function draw() {
    if (typeof state === "undefined" || !state) return;
    if (!fonts && (page || away)) return;
    const on = state.mode !== "Off";
    if (!on) { resetGps(); page = ""; away = null; }
    if (on) panel.power(true);
    document.body.dataset.menu = page ? "open" : "closed";
    document.body.dataset.card = page ? pageTitle(page) : away || state.target;
    hints();
    const op = !page && on ? handsetActivity() : null;
    if (op) {
      away = null;
      const segment = op.transfer
        ? Math.min(10, Math.floor((10 * op.done) / op.total))
        : null;
      const value = segment === null ? "" : segment * 10 + "%";
      // Four coarse steps, as on the handset: from a transfer's bytes, or
      // from elapsed time when the op gives a start and a length.
      let steps = null;
      if (op.transfer) steps = Math.min(4, Math.floor((4 * op.done) / op.total) + 1);
      else if (op.since !== undefined && op.length) {
        const elapsed = performance.now() - op.since;
        steps = Math.min(4, Math.floor((4 * elapsed) / op.length) + 1);
        clearTimeout(stepTimer);
        if (steps < 4) stepTimer = setTimeout(draw, op.length / 4 - (elapsed % (op.length / 4)) + 20);
      }
      const key = JSON.stringify([
        op.title,
        op.caption,
        Boolean(art),
        segment,
        steps,
        state.paper.slice(0, 7200),
        Boolean(fonts),
      ]);
      if (key === lastFrame) return;
      lastFrame = key;
      background();
      // The same structure as every firmware screen: who, their name, and one
      // state glyph, with four steps on the bottom row. No words to read.
      if (op.portrait) {
        picture(op.portrait);
        text(op.portrait, nameBase, L);
      }
      const glyph = op.transfer ? (op.title === "Arriving" ? "Letter" : "Wait") : op.picture;
      if (glyph) slotGlyph(glyph);
      if (steps !== null) progress(steps);
      else if (people.includes(op.portrait)) place(ring.indexOf(op.portrait));
      spoken.textContent = [op.title, op.caption, steps === null ? "" : "· step " + Math.max(steps, 1) + " of 4"]
        .filter(Boolean)
        .join(" ");
      panel.submit(frame(), true);
      return;
    }
    if (!page && away && on) {
      const unread = state.notes.filter((n) => n.dir === "in" && n.state === "delivered" && !n.heard).length;
      const key = JSON.stringify(["card", away, unread, Boolean(art), Boolean(fonts), state.paper.slice(0, 7200)]);
      if (key === lastFrame) return;
      lastFrame = key;
      background();
      picture(away);
      text(away, nameBase, L);
      if (away === "Messages" && unread) countLine(unread, "message", "messages");
      place(ring.indexOf(away));
      spoken.textContent = away + (away === "Messages" && unread ? " · " + unread + (unread === 1 ? " message" : " messages") : "");
      panel.submit(frame());
      return;
    }
    if (!page) {
      const key = (on ? "on:" : "off:") + state.paper;
      if (lastFrame === key) return;
      lastFrame = key;
      ctx.putImageData(boardFrame(), 0, 0);
      spoken.textContent = on
        ? (state.replyTo ? "Reply to " + state.replyTo : state.target) +
          (state.mode === "Ready" ? "" : " · " + state.mode)
        : "Asleep";
      if (on) panel.submit(frame());
      else panel.power(false, frame());
      return;
    }
    // Keep the highlighted row stable if a note arrives while the list is open.
    const keyOf = (row) => row?.[3] ?? row?.[0];
    const focused = keyOf(entries[index]);
    const items = options();
    // Tools: what Where am I? found sits under it once asked; the memory card
    // is a thing of its own at the foot of the page.
    let readings = [], apart = [];
    if (page === "Device") {
      readings = gpsPhase === "fixed" ? ["3D fix", "Lat 48.85837", "Lon 2.29448"] :
        gpsPhase === "searching" ? ["Finding satellites"] : [];
      apart = ["No memory card"];
    }
    // Four rows to a page, as in listB31; the dot row shows the page.
    entries = items;
    const retained = entries.findIndex((row) => keyOf(row) === focused);
    index = retained >= 0 ? retained : Math.min(index, entries.length - 1);
    const sig = JSON.stringify([
      page,
      index,
      gpsPhase,
      Boolean(art),
      entries.map((e) => [e[0], e[4]]),
      Boolean(fonts),
      state.paper.slice(0, 7200), // First 90 native pixel rows contain the status strip.
    ]);
    if (signature === sig) return;
    signature = sig;
    background();
    // The list layout of paper.h listB31: the title in L, rows of a picture
    // and a name in M, four to a page. The chosen row is one dark bar with its
    // face drawn for the dark; an unheard row carries the envelope; readings
    // sit in S under the last row, and a section set apart under a 1-dot rule.
    text(pageTitle(page), 49, L, margin);
    const perPage = 4, rowH = 40, pages = Math.ceil(entries.length / perPage), shown = Math.floor(index / perPage);
    let y = 58;
    entries.forEach((e, i) => {
      if (Math.floor(i / perPage) !== shown) return;
      const [label, , symbol = label, , fresh] = e;
      const chosen = i === index;
      if (chosen) bar(margin - 2, y, dotsW - 2 * margin + 4, rowH, [3, 1, 1]);
      let x = margin + 4;
      if (people.includes(symbol)) {
        if (chosen) blit(symbol + "OnInk", margin + 2, y + 4, 1, false);
        else blit(symbol, margin + 2, y + 4);
        x = margin + 40;
      }
      let room = dotsW - margin - 4 - x;
      if (fresh) {
        blit("Mail", dotsW - margin - 4 - artW("Mail"), y + Math.floor((rowH - artH("Mail")) / 2), 1, !chosen);
        room -= artW("Mail") + 6;
      }
      text(label, y + Math.floor((rowH + capHeight(M)) / 2), M, x, !chosen, room);
      y += rowH;
    });
    y += 6;
    for (const reading of readings) {
      y += capHeight(S);
      text(reading, y, S, margin + 4);
      y += 6;
    }
    if (apart.length) {
      const cap = capHeight(S);
      let base = 246 + 8 - (apart.length - 1) * (cap + 6);
      dots(margin, base - cap - 7, dotsW - 2 * margin, 1);
      for (const line of apart) { text(line, base, S, margin + 4); base += cap + 6; }
    }
    if (pages > 1) place(shown, pages);
    const chosenRow = entries[index];
    spoken.textContent = [pageTitle(page), (chosenRow?.[0] || "") + (chosenRow?.[4] ? ", new" : ""), ...readings]
      .concat(apart).filter(Boolean).join(" · ");
    panel.submit(frame());
  }
  const nativeFrame = ctx.createImageData(ink.width, ink.height);
  let cachedBits;
  function boardFrame() {
    if (cachedBits === state.paper) return nativeFrame;
    const bits = atob(state.paper);
    const rgba = nativeFrame.data;
    let offset = 0;
    for (let i = 0; i < bits.length; i++) {
      const byte = bits.charCodeAt(i);
      for (let mask = 128; mask; mask >>= 1) {
        const black = byte & mask;
        rgba[offset++] = black ? 24 : 241;
        rgba[offset++] = black ? 35 : 239;
        rgba[offset++] = black ? 31 : 228;
        rgba[offset++] = 255;
      }
    }
    cachedBits = state.paper;
    return nativeFrame;
  }
  function background() {
    ctx.fillStyle = light;
    ctx.fillRect(0, 0, width, height);
    // The status bar is the firmware's own, from its frame.
    ctx.putImageData(boardFrame(), 0, 0, 0, 0, ink.width, 90);
  }
  function choose(i = index) {
    if (!page) {
      if (away === "Messages") {
        // Nothing to open yet: the card stays, as on the handset.
        if (!state.notes.some((n) => n.dir === "in" && n.state === "delivered")) tell("No messages yet. They show up here when someone sends one.");
        else go("Inbox");
      }
      else if (away === "Tools") go("Device");
      return Promise.resolve();
    }
    if (entries[i])
      return Promise.resolve(entries[i][1]()).catch((e) => tell(e.message));
  }
  function next(delta = 1) {
    if (!entries.length) return;
    index = (index + delta + entries.length) % entries.length;
    draw(); announceSelection();
  }
  // Talk from a list always goes home, to the card the list was opened from.
  function open() {
    if (page) return back();
  }
  document.body.dataset.model = "ready";
  return {
    screen: draw,
    open,
    step,
    menu: () => Boolean(page),
    away: () => Boolean(!page && away),
    next,
    select: choose,
    motion(key, down) {
      for (const el of document.querySelectorAll(`[data-key="${key}"]`)) el.classList.toggle("down", down);
    },
  };
})();
