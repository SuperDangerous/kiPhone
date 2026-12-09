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
    const next = pending;
    pending = null;
    if (next) submit(next);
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
  const unit = 3;
  ctx.scale(unit, unit);
  const width = ink.width / unit,
    height = Math.floor(ink.height / unit),
    inset = 10,
    contentWidth = width - 2 * inset;
  let fonts,
    page = "",
    index = 0,
    detail,
    entries = [],
    signature = "",
    lastFrame = "";
  let listPage = 0;
  let symbols;
  const iconNames = [
    "Dad",
    "Mom",
    "Ask",
    "Back",
    "Inbox",
    "Outbox",
    "Listen",
    "More",
    "Retry",
    "Discard",
    "Device",
    "Mail",
    "Mic",
    "Speaker",
    "Wait",
    "Check",
    "Moon",
  ];
  fetch("menu-icons.bin")
    .then(async (response) => {
      if (!response.ok) return;
      const data = await response.arrayBuffer();
      if (data.byteLength === iconNames.length * 32) {
        symbols = new DataView(data);
        draw();
      }
    })
    .catch(() => {});
  let faces;
  fetch("family-faces.bin")
    .then(async (response) => {
      if (!response.ok) return;
      const data = await response.arrayBuffer();
      if (data.byteLength === 5 * 32 * 4) {
        faces = new DataView(data);
        lastFrame = "";
        draw();
      }
    })
    .catch(() => {});
  // The home screen's large pictures: Dad and Mom from the firmware's 32x32
  // faces at three dots per pixel, Ask from its icon at six.
  // The B31 grid from paper.h: subject rows 54-150, name at 160, and one
  // 16 x 12 state glyph at three dots in rows 200-236.
  const faceTop = 54, nameY = 160, slotY = 200, stepsY = 248;
  let stepTimer;
  function drawPortrait(name) {
    const face = ["Dad", "Mom", "Ask"].indexOf(name);
    ctx.fillStyle = dark;
    if (face < 0 || !faces) return false;
    for (let y = 0; y < 32; y++) {
      const bits = faces.getUint32((face * 32 + y) * 4, true);
      for (let x = 0; x < 32; x++)
        if (bits & (0x80000000 >>> x)) ctx.fillRect((width - 96) / 2 + 3 * x, faceTop + 3 * y, 3, 3);
    }
    return true;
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
  function measure(value, style) {
    const text = printable(value);
    return fonts
      ? [...text].reduce((n, c) => n + glyph(c, style).width, 0) / unit
      : text.length * 6;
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
  function write(value, x, y, style = 0, inverse = false, rowHeight = 0) {
    x = Math.round(x * unit);
    y = Math.round(y * unit);
    const scale = fonts ? 1 : unit;
    if (rowHeight) {
      let top = Infinity,
        bottom = -1;
      paintGlyphs(value, style, (_, dy) => {
        top = Math.min(top, dy);
        bottom = Math.max(bottom, dy);
      });
      if (bottom >= top)
        y += Math.floor((rowHeight * unit - (bottom - top + 1) * scale) / 2) - top * scale;
    }
    ctx.fillStyle = inverse ? light : dark;
    ctx.save();
    ctx.resetTransform();
    paintGlyphs(value, style, (dx, dy) => ctx.fillRect(x + dx * scale, y + dy * scale, scale, scale));
    ctx.restore();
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
  // Thin dashes, the current card a longer, heavier bar (paper.h marks()).
  const marksY = 251, markW = 8, markLong = 20, markGap = 5;
  function marks(at) {
    ctx.fillStyle = dark;
    let x = (width - (markLong + (ring.length - 1) * (markW + markGap))) / 2;
    for (let i = 0; i < ring.length; i++) {
      if (i === at) ctx.fillRect(x, marksY - 1, markLong, 4);
      else ctx.fillRect(x, marksY, markW, 2);
      x += (i === at ? markLong : markW) + markGap;
    }
  }
  function drawPicture(name, x, y, scale, ink = true) {
    const picture = ["Dad", "Mom", "Ask", "Messages", "Tools"].indexOf(name);
    if (picture < 0 || !faces) return false;
    ctx.fillStyle = ink ? dark : light;
    for (let r = 0; r < 32; r++) {
      const bits = faces.getUint32((picture * 32 + r) * 4, true);
      for (let c = 0; c < 32; c++)
        if (bits & (0x80000000 >>> c)) ctx.fillRect(x + scale * c, y + scale * r, scale, scale);
    }
    return true;
  }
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
      // The face says who; a small envelope marks what nobody has heard yet.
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
        Boolean(symbols),
        Boolean(faces),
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
        drawPortrait(op.portrait);
        const style = measure(op.portrait, 2) <= contentWidth ? 2 : 1;
        write(op.portrait, (width - measure(op.portrait, style)) / 2, nameY, style);
      }
      ctx.fillStyle = dark;
      const picture = op.transfer ? (op.title === "Arriving" ? "Mail" : "Wait") : op.picture;
      if (picture) drawIcon(picture, (width - 48) / 2, slotY, false, 3);
      if (steps !== null) {
        // Four 8 x 8 discs under the glyph; unfilled ones keep a 2-unit wall.
        for (let i = 0; i < 4; i++) {
          const x = (width - 50) / 2 + 14 * i;
          ctx.fillStyle = dark;
          ctx.fillRect(x + 2, stepsY, 4, 8);
          ctx.fillRect(x, stepsY + 2, 8, 4);
          ctx.fillRect(x + 1, stepsY + 1, 6, 6);
          if (i >= steps) {
            ctx.fillStyle = light;
            ctx.fillRect(x + 2, stepsY + 2, 4, 4);
          }
        }
      } else if (people.includes(op.portrait)) marks(ring.indexOf(op.portrait));
      spoken.textContent = [op.title, op.caption, steps === null ? "" : "· step " + Math.max(steps, 1) + " of 4"]
        .filter(Boolean)
        .join(" ");
      panel.submit(frame(), true);
      return;
    }
    if (!page && away && on) {
      const unread = state.notes.some((n) => n.dir === "in" && n.state === "delivered" && !n.heard);
      const key = JSON.stringify(["card", away, unread, Boolean(faces), Boolean(symbols), state.paper.slice(0, 7200)]);
      if (key === lastFrame) return;
      lastFrame = key;
      background();
      drawPicture(away, (width - 96) / 2, faceTop, 3);
      write(away, (width - measure(away, 2)) / 2, nameY, 2);
      if (away === "Messages" && unread) drawIcon("Mail", (width - 48) / 2, slotY, false, 3);
      marks(ring.indexOf(away));
      spoken.textContent = away + (away === "Messages" && unread ? " · new message" : "");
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
      Boolean(symbols),
      Boolean(faces),
      entries.map((e) => [e[0], e[4]]),
      Boolean(fonts),
      state.paper.slice(0, 7200), // First 90 native pixel rows contain the status strip.
    ]);
    if (signature === sig) return;
    signature = sig;
    background();
    write(fit(pageTitle(page), contentWidth, 0), inset, 42, 0);
    const listTop = 66, listStep = 37, rowH = 32;
    const rows = entries.map((e) => [e[0], e[2] ?? e[0], e[4]]).concat(readings.map((r) => [r, "None", false, true]));
    rows.forEach(([label, symbol, fresh, reading], i) => {
      const y = listTop + listStep * i;
      const chosen = !reading && i === index;
      if (chosen) {
        ctx.fillStyle = dark;
        ctx.fillRect(inset, y, contentWidth, rowH);
        ctx.fillStyle = light;
        for (const [cx, cy] of [[inset, y], [inset + contentWidth - 1, y], [inset, y + rowH - 1], [inset + contentWidth - 1, y + rowH - 1]])
          ctx.fillRect(cx, cy, 1, 1);
      }
      let text = inset + 6;
      if (people.includes(symbol)) {
        if (chosen) {
          ctx.fillStyle = light;
          ctx.fillRect(inset + 3, y + 2, 34, 28);
          ctx.fillRect(inset + 4, y + 1, 32, 30);
        }
        drawPicture(symbol, inset + 4, y, 1);
        text = inset + 44;
      } else if (symbol !== "None" && drawIcon(symbol, inset + 12, y + 8, chosen)) text = inset + 44;
      const room = width - inset - text - (fresh ? 28 : 3);
      const style = measure(label, 1) <= room ? 1 : 0;
      write(fit(label, room, style), text, y, style, chosen, rowH);
      if (fresh) drawIcon("Mail", width - inset - 22, y + 10, chosen);
    });
    const chosenRow = entries[index];
    spoken.textContent = [pageTitle(page), (chosenRow?.[0] || "") + (chosenRow?.[4] ? ", new" : ""), ...readings]
      .filter(Boolean).join(" · ");
    panel.submit(frame());
  }
  function drawIcon(name, x, y, inverse = false, scale = 1) {
    const mark = iconNames.indexOf(name);
    ctx.fillStyle = inverse ? light : dark;
    if (mark < 0 || !symbols) return false;
    for (let dy = 0; dy < 16; dy++) {
      const bits = symbols.getUint16(mark * 32 + dy * 2, true);
      for (let dx = 0; dx < 16; dx++)
        if (bits & (0x8000 >>> dx)) ctx.fillRect(x + dx * scale, y + dy * scale, scale, scale);
    }
    return true;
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
    ctx.fillRect(0, 0, width, height + 1);
    ctx.putImageData(boardFrame(), 0, 0, 0, 0, ink.width, 30 * unit);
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
