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
  // Everything here is drawn at panel pixels, as paper.h does on B31.
  const width = ink.width,
    height = ink.height,
    edge = 30;
  let fonts,
    page = "",
    index = 0,
    detail,
    entries = [],
    signature = "",
    lastFrame = "";
  let listPage = 0;
  // The pictures and glyphs from firmware/art/generate.py, in b31_art.h order.
  const artNames = ["Ask", "Mom", "Dad", "Messages", "Tools", "AskHead", "MomHead", "DadHead",
    "Mic", "Speaker", "Wait", "Check", "Moon", "Mail", "Letter"];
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
  // The B31 grid from paper.h, in panel pixels.
  const pictureY = 128, nameBase = 446, slotTop = 520, slotMid = 576, rowMid = 738;
  let stepTimer;
  const artWidth = (name) => art?.sprites[name]?.w || 0;
  function blit(name, x, y, inkOn = true) {
    const sprite = art?.sprites[name];
    if (!sprite) return false;
    const stride = (sprite.w + 7) >> 3;
    ctx.fillStyle = inkOn ? dark : light;
    for (let r = 0; r < sprite.h; r++) {
      let run = -1;
      for (let c = 0; c <= sprite.w; c++) {
        const on = c < sprite.w && art.data.getUint8(sprite.at + r * stride + (c >> 3)) & (128 >> (c & 7));
        if (on && run < 0) run = c;
        else if (!on && run >= 0) { ctx.fillRect(x + run, y + r, c - run, 1); run = -1; }
      }
    }
    return true;
  }
  function fill(x, y, w, h, inkOn = true) {
    ctx.fillStyle = inkOn ? dark : light;
    ctx.fillRect(x, y, w, h);
  }
  // Rounded boxes cut row by row exactly as paper.h round() does.
  function round(x, y, w, h, r, inkOn = true) {
    if (r * 2 > h) r = Math.floor(h / 2);
    ctx.fillStyle = inkOn ? dark : light;
    for (let row = 0; row < h; row++) {
      let cut = 0;
      const dy = row < r ? r - row : row >= h - r ? row - (h - r) + 1 : 0;
      if (dy) {
        const fy = dy - 0.5, span = r * r - fy * fy;
        let k = 0;
        while ((k + 1) * (k + 1) <= span) k++;
        cut = r - k;
      }
      ctx.fillRect(x + cut, y + row, w - 2 * cut, 1);
    }
  }
  const disc = (cx, cy, r, inkOn = true) => round(cx - r, cy - r, 2 * r, 2 * r, r, inkOn);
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
  function measure(value, style) {
    const text = printable(value);
    return fonts
      ? [...text].reduce((n, c) => n + glyph(c, style).width, 0)
      : text.length * 18;
  }
  function paintGlyphs(value, style, pixel) {
    let x = 0;
    for (const c of printable(value)) {
      if (!fonts) return;
      const g = glyph(c, style);
      for (let col = 0; col < g.width; col++)
        for (let row = 0; row < g.height; row++)
          if (
            fonts.getUint8(g.start + col * g.stride + (row >> 3)) &
            (1 << (row % 8))
          )
            pixel(x + col, row);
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
  const middle = (style, mid) => mid + Math.floor((caps(style).base - caps(style).top) / 2);
  // Text on a baseline, centred without x; it steps down a style, then ends in "...".
  function text(value, baseline, style, x = -1, inkOn = true, room = 0) {
    if (!fonts) return 0;
    if (!room) room = x < 0 ? width - 2 * edge : width - edge - x;
    while ((style === 2 || style === 1) && measure(value, style) > room) style = style === 2 ? 1 : 0;
    value = fit(value, room, style);
    const w = measure(value, style), left = x < 0 ? Math.floor((width - w) / 2) : x;
    const top = baseline - caps(style).base;
    ctx.fillStyle = inkOn ? dark : light;
    paintGlyphs(value, style, (dx, dy) => ctx.fillRect(left + dx, top + dy, 1, 1));
    return w;
  }
  function fit(value, max, style) {
    value = printable(value);
    if (measure(value, style) <= max) return value;
    while (value.length && measure(value + "...", style) > max)
      value = value.slice(0, -1);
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
  // Short rounded dashes, the current card a longer one (paper.h marks()).
  function marks(at) {
    const shortW = 16, longW = 44, gap = 12;
    let x = (width - (longW + (ring.length - 1) * (shortW + gap))) / 2;
    for (let i = 0; i < ring.length; i++) {
      if (i === at) round(x, rowMid - 4, longW, 8, 4);
      else round(x, rowMid - 3, shortW, 6, 3);
      x += (i === at ? longW : shortW) + gap;
    }
  }
  // Four rings that fill one at a time (paper.h steps()).
  function rings(done) {
    const d = 26, pitch = 42, x0 = (width - (3 * pitch + d)) / 2;
    for (let i = 0; i < 4; i++) {
      round(x0 + pitch * i, rowMid - d / 2, d, d, d / 2);
      if (i >= done) round(x0 + pitch * i + 5, rowMid - d / 2 + 5, d - 10, d - 10, d / 2 - 5, false);
    }
  }
  // "1 new message": the count in a solid disc, then the words (paper.h waiting()).
  function waiting(count, one, many) {
    const number = String(Math.min(count, 99)), words = count === 1 ? one : many;
    const d = 56, gap = 14, w = d + gap + measure(words, 1);
    const x = Math.floor((width - w) / 2), base = middle(1, slotMid);
    disc(x + d / 2, slotMid, d / 2);
    text(number, base, 1, x + Math.floor((d - measure(number, 1)) / 2) + 1, false);
    text(words, base, 1, x + d + gap);
  }
  const picture = (name) => blit(name, (width - artWidth(name)) / 2, pictureY);
  function go(name, focus = 0) {
    if (page === "Device") resetGps();
    page = name;
    entries = [];
    index = focus;
    listPage = 0;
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
        text(op.portrait, nameBase, 2);
      }
      const glyph = op.transfer ? (op.title === "Arriving" ? "Letter" : "Wait") : op.picture;
      if (glyph) blit(glyph, (width - artWidth(glyph)) / 2, slotTop);
      if (steps !== null) rings(steps);
      else if (people.includes(op.portrait)) marks(ring.indexOf(op.portrait));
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
      text(away, nameBase, 2);
      if (away === "Messages" && unread) waiting(unread, "new message", "new messages");
      marks(ring.indexOf(away));
      spoken.textContent = away + (away === "Messages" && unread ? " · " + unread + (unread === 1 ? " new message" : " new messages") : "");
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
    let readings = [];
    if (page === "Device") {
      readings = gpsPhase === "fixed" ? ["3D fix", "Lat 48.85837", "Lon 2.29448"] :
        [gpsPhase === "searching" ? "Finding satellites" : "GPS off"];
      readings.push("No SD card");
    }
    // Five rows fit, as in listB31; a longer list pages with More.
    const slots = 5 - Math.min(readings.length, 5 - items.length);
    if (items.length > slots) {
      const perPage = slots - 1,
        pages = Math.ceil(items.length / perPage);
      listPage %= pages;
      entries = items.slice(listPage * perPage, (listPage + 1) * perPage);
      entries.push([
        "More",
        () => {
          listPage = (listPage + 1) % pages;
          entries = [];
          index = 0;
          draw();
        },
        "More",
      ]);
    } else entries = items;
    const retained = entries.findIndex((row) => keyOf(row) === focused);
    index = retained >= 0 ? retained : Math.min(index, entries.length - 1);
    const sig = JSON.stringify([
      page,
      index,
      gpsPhase,
      listPage,
      Boolean(art),
      entries.map((e) => [e[0], e[4]]),
      Boolean(fonts),
      state.paper.slice(0, 7200), // First 90 native pixel rows contain the status strip.
    ]);
    if (signature === sig) return;
    signature = sig;
    background();
    // The list layout of paper.h listB31: rows of a face and a name, the
    // chosen one a solid rounded bar with its face on a paper disc; readings
    // sit under a rule and cannot be chosen.
    text(pageTitle(page), 136, 0, edge);
    const rowH = 92, rowPitch = 104;
    let y = 166, ruled = false;
    const rows = entries.map((e) => [e[0], e[2] ?? e[0], e[4]]);
    rows.forEach(([label, symbol, fresh], i) => {
      const chosen = i === index;
      if (chosen) round(edge - 8, y, width - 2 * edge + 16, rowH, rowH / 2);
      let x = edge + 22;
      if (people.includes(symbol)) {
        if (chosen) disc(edge + 38, y + rowH / 2, 38, false);
        const head = symbol + "Head";
        blit(head, edge + 38 - artWidth(head) / 2, y + (rowH - (art?.sprites[head]?.h || 0)) / 2);
        x = edge + 98;
      }
      let room = width - edge - 22 - x;
      if (fresh) {
        const w = measure("new", 0);
        text("new", middle(0, y + rowH / 2), 0, width - edge - 22 - w, !chosen);
        room -= w + 16;
      }
      text(label, middle(1, y + rowH / 2), 1, x, !chosen, room);
      y += rowPitch;
    });
    for (const reading of readings) {
      if (!ruled) { fill(edge, y + 4, width - 2 * edge, 3); y += 30; ruled = true; }
      text(reading, y + 34, 0, edge);
      y += 52;
    }
    const chosenRow = entries[index];
    spoken.textContent = [pageTitle(page), (chosenRow?.[0] || "") + (chosenRow?.[4] ? ", new" : ""), ...readings]
      .filter(Boolean).join(" · ");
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
