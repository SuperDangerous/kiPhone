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
  function submit(image) {
    if (!awake) return;
    if (active) {
      // The firmware overwrites a single pending frame while BUSY is high.
      pending = same(image, active) ? null : image;
      return;
    }
    if (writes && same(settled, image)) return;
    active = image;
    const clean = writes++ % 6 === 0;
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
  let textPage = 0;
  let listPage = 0, openingStep = 0;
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
      if (data.byteLength === 2 * 32 * 4) {
        faces = new DataView(data);
        lastFrame = "";
        draw();
      }
    })
    .catch(() => {});
  // The home screen's large pictures: Dad and Mom from the firmware's 32x32
  // faces at three dots per pixel, Ask from its icon at six.
  function drawPortrait(name) {
    const face = ["Dad", "Mom"].indexOf(name);
    ctx.fillStyle = dark;
    if (face >= 0 && faces) {
      for (let y = 0; y < 32; y++) {
        const bits = faces.getUint32((face * 32 + y) * 4, true);
        for (let x = 0; x < 32; x++)
          if (bits & (0x80000000 >>> x)) ctx.fillRect((width - 96) / 2 + 3 * x, 36 + 3 * y, 3, 3);
      }
      return true;
    }
    return drawIcon(name, (width - 96) / 2, 37, false, 6);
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
  function wrap(value, max = contentWidth) {
    let line = "";
    const result = [];
    for (const word of printable(value).split(/\s+/)) {
      const candidate = line ? line + " " + word : word;
      if (line && measure(candidate, 0) > max) {
        result.push(line);
        line = "";
      }
      for (const c of line ? " " + word : word) {
        if (line && measure(line + c, 0) > max) {
          result.push(line);
          line = "";
        }
        line += c;
      }
    }
    if (line) result.push(line);
    return result;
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
  function announceSelection() {
    silenceCue();
    if (!page || !window.speechSynthesis) return;
    const selected=entries[index];
    if (!selected) return;
    const text=selected[0].split(" / ")[0];
    cueTimer=setTimeout(() => {
      if (!document.hidden && page && entries[index]?.[0]===selected[0] && state.mode==="Ready") {
        const line=new SpeechSynthesisUtterance(text);
        const voice = window.speechSynthesis.getVoices().find(v => v.localService && v.lang.startsWith("en"));
        if (!voice) return;
        line.voice=voice; line.lang=voice.lang; line.rate=0.94;
        window.speechSynthesis.speak(line);
      }
    },450);
  }
  window.addEventListener("blur",silenceCue);
  document.addEventListener("keydown",silenceCue);
  function go(name, focus = 0, step = 0) {
    if (page === "Device") resetGps();
    page = name;
    entries = [];
    index = focus;
    openingStep = step;
    listPage = 0;
    textPage = 0;
    signature = lastFrame = "";
    draw();
    announceSelection();
  }
  async function back() {
    if (state.replyTo) await api("back-home");
    go("");
  }
  // Internal page keys stay stable; children see friendlier names.
  const pageTitle = (key) => ({ Inbox: "Messages", Outbox: "Sent", Device: "Tools", Message: "Message" })[key] || key;
  function options() {
    if (page === "Menu") {
      const choices = ["Ask", "Mom", "Dad"].map((who) => [
        who,
        async () => {
          await api("target", { who });
          go("");
        },
        who,
      ]);
      if (upload && !uploading)
        choices.unshift(
          [
            "Try sending again",
            async () => {
              go("");
              await sendDraft(true);
            },
            "Retry",
          ],
          [
            "Delete recording",
            () => {
              discardDraft();
              go("");
            },
            "Discard",
          ],
        );
      return choices.concat([
        ["Messages", () => go("Inbox"), "Inbox"],
        ["Sent", () => go("Outbox"), "Outbox"],
        ["Tools", () => go("Device"), "Device"],
      ]);
    }
    if (page === "Device") return [[gpsPhase === "searching" ? "Stop looking" : "Where am I?", toggleGps, "Device", "locate"]];
    if (page === "Inbox" || page === "Outbox") {
      return state.notes
        .filter((n) => n.dir === (page === "Inbox" ? "in" : "out"))
        .map((n) => [
          (n.who) +
            " / " +
            (n.body || "Voice message"),
          () => {
            detail = n;
            go("Message");
          },
          n.who,
          n.id,
        ]);
    }
    if (page === "Message") {
      const note = state.notes.find((n) => n.id === detail.id) || detail;
      const actions = [];
      if ((note.dir === "in" || note.localPlayback) && note.state === "delivered")
        actions.push([
          "Listen",
          async () => {
            await api("listen", { id: note.id });
            go("");
          },
        ]);
      if (note.state === "failed")
        actions.push([
          "Retry",
          async () => {
            await api("retry", { id: note.id });
            go(note.dir === "in" ? "Inbox" : "Outbox");
          },
        ]);
      return actions;
    }
    return [];
  }
  function infoText(count) {
    if (page === "Message") {
      const note = state.notes.find((n) => n.id === detail.id) || detail;
      const receipt =
        note.state === "failed"
          ? "Didn't send. Try again."
          : note.dir === "out"
            ? note.state === "delivered"
              ? note.providerAccepted
                ? "Sent."
                : "Delivered."
              : "Sending soon."
            : note.state === "delivered"
              ? "Received."
              : "Waiting for signal.";
      return receipt + " " + (note.body || "Voice message");
    }
    if (page === "Inbox" && count === 0) return "No messages yet";
    if (page === "Outbox" && count === 0) return "Nothing sent yet";
    return "";
  }
  function draw() {
    if (typeof state === "undefined" || !state) return;
    if (!fonts && page) return;
    const on = state.mode !== "Off";
    if (!on) { resetGps(); page = ""; }
    if (on) panel.power(true);
    document.body.dataset.menu = page ? "open" : "closed";
    document.querySelector("#hintTalk").textContent = page
      ? "Go back home."
      : "Hold to talk. Let go to send.";
    document.querySelector("#hintSelect").textContent = page
      ? "Pick the highlighted picture."
      : "Play or stop a message.";
    document.querySelector("#hintNav").textContent = page
      ? "Move up or down the list."
      : "Find Mom, Dad or Ask.";
    const op = !page && on ? handsetActivity() : null;
    if (op) {
      const segment = op.transfer
        ? Math.min(10, Math.floor((10 * op.done) / op.total))
        : null;
      const value = segment === null ? "" : segment * 10 + "%";
      const key = JSON.stringify([
        op.title,
        op.caption,
        Boolean(symbols),
        Boolean(faces),
        segment,
        state.paper.slice(0, 7200),
        Boolean(fonts),
      ]);
      if (key === lastFrame) return;
      lastFrame = key;
      background();
      // Same layout as the firmware's B31 screens: a picture, a big word for
      // what is happening, who it is with, then the keys to press.
      const center = (value, y, style) => {
        while (style > 0 && measure(value, style) > contentWidth) style--;
        const text = fit(value, contentWidth, style);
        write(text, (width - measure(text, style)) / 2, y, style);
      };
      ctx.fillStyle = dark;
      if (op.transfer) {
        const left = (width - 98) / 2;
        for (let i = 0; i < 10; i++) {
          ctx.fillStyle = dark;
          ctx.fillRect(left + i * 10, 60, 8, 24);
          if (i >= segment) {
            ctx.fillStyle = light;
            ctx.fillRect(left + i * 10 + 1, 61, 6, 22);
          }
        }
        center(value, 96, 1);
      } else if (op.wave) {
        [12, 30, 22, 56, 38, 18, 28].forEach((h, i) =>
          ctx.fillRect((width - 66) / 2 + i * 10, 83 - h / 2, 5, h));
      } else if (op.portrait) drawPortrait(op.portrait);
      center(op.title, 139, 2);
      if (op.caption) center(op.caption, 166, 1);
      ctx.fillStyle = dark;
      ctx.fillRect(inset, 189, contentWidth, 1);
      (op.keys || []).forEach(([key, action], row) => {
        const y = 200 + 28 * row;
        const x = key ? inset + keyCap(key, inset, y) + 7 : inset;
        write(fit(action, width - inset - x, 0), x, y, 0, false, 15);
      });
      spoken.textContent = [op.title, value, op.caption]
        .filter(Boolean)
        .join(" ");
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
          ". " +
          state.mode
        : "Asleep";
      if (on) panel.submit(frame());
      else panel.power(false, frame());
      return;
    }
    // Keep the highlighted action stable if a note arrives while the menu is open.
    const keyOf = (row) => row?.[3] ?? row?.[0];
    const focused = keyOf(entries[index]);
    const items = options();
    const info = infoText(items.length),
      lines = wrap(info),
      pageSize = 3;
    if (lines.length > pageSize)
      items.unshift([
        "More text",
        () => {
          textPage = (textPage + 1) % Math.ceil(lines.length / pageSize);
          draw();
        },
        "More",
      ]);
    const shownLines = lines.slice(
      textPage * pageSize,
      (textPage + 1) * pageSize,
    );
    const top = page === "Menu" ? 46 : 72;
    const firstRow = top + shownLines.length * 19 + (shownLines.length ? 4 : 0);
    const slots = Math.min(page === "Menu" ? 6 : 5, Math.floor((height - 38 - firstRow - 22) / 31) + 1);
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
      ]);
    } else entries = items;
    entries.push(["Back", back]);
    const retained = entries.findIndex((row) => keyOf(row) === focused);
    index = retained >= 0 ? retained : Math.min(index, entries.length - 1);
    if (openingStep) {
      index = (index + openingStep + entries.length) % entries.length;
      openingStep = 0;
    }
    const sig = JSON.stringify([
      page,
      index,
      info,
      textPage,
      gpsPhase,
      listPage,
      Boolean(symbols),
      entries.map((e) => e[0]),
      Boolean(fonts),
      state.paper.slice(0, 7200), // First 90 native pixel rows contain the status strip.
    ]);
    if (signature === sig) return;
    signature = sig;
    background();
    const titleStyle =
      [2, 1, 0].find((style) => measure(pageTitle(page), style) <= contentWidth) ?? 0;
    if (page !== "Menu")
      write(fit(pageTitle(page), contentWidth, titleStyle), inset, 38, titleStyle);
    let y = top;
    for (const line of shownLines) {
      write(line, inset, y);
      y += 19;
    }
    entries.forEach(([label, , symbol = label], i) => {
      const active = i === index;
      const row = symbol === "Back" ? height - 34 : firstRow + i * 31;
      if (active) {
        ctx.fillStyle = dark;
        ctx.fillRect(inset, row - 2, contentWidth, 24);
      }
      const left = inset + 3;
      if (!drawIcon(symbol, left, row + 2, active) && symbol === "Back") {
        ctx.fillRect(left + 2, row + 9, 13, 3);
        for (let d = 0; d < 6; d++) {
          ctx.fillRect(left + 2 + d, row + 9 - d, 3, 2);
          ctx.fillRect(left + 2 + d, row + 10 + d, 3, 2);
        }
      }
      const room = contentWidth - 27;
      const style = measure(label, 1) <= room ? 1 : 0;
      write(fit(label, room, style), inset + 24, row - 2, style, active, 24);
    });
    let readings = [];
    if (page === "Device") {
      readings = gpsPhase === "fixed" ? ["3D fix (demo)", "Lat 48.85837", "Lon 2.29448"] :
        [gpsPhase === "searching" ? "Finding satellites" : "GPS off"];
      readings.push("No readable SD");
      readings.forEach((value, i) => write(fit(value, contentWidth - 3, 1), inset + 3, top + (i + 1) * 31, 1));
    }
    spoken.textContent =
      (page === "Menu" ? "" : pageTitle(page) + ". ") + (entries[index]?.[0] || info) +
      (readings.length ? ". " + readings.join(". ") : "");
    panel.submit(frame());
  }
  // A key drawn like the printed key cap, so "Talk" on screen looks like Talk on the case.
  function keyCap(key, x, y) {
    const arrows = key === "^";
    const w = arrows ? 30 : Math.ceil(measure(key, 0)) + 10;
    ctx.fillStyle = dark;
    ctx.fillRect(x + 1, y, w - 2, 15);
    ctx.fillRect(x, y + 1, w, 13);
    if (arrows) {
      ctx.fillStyle = light;
      for (let i = 0; i < 5; i++) {
        ctx.fillRect(x + 8 - i, y + 4 + i, 1 + 2 * i, 1);
        ctx.fillRect(x + 22 - i, y + 10 - i, 1 + 2 * i, 1);
      }
    } else write(key, x + 5, y, 0, true, 15);
    return w;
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
    if (entries[i])
      return Promise.resolve(entries[i][1]()).catch((e) => tell(e.message));
  }
  function next(delta = 1) {
    if (!entries.length) return;
    index = (index + delta + entries.length) % entries.length;
    draw(); announceSelection();
  }
  function open(step = 0) {
    if (page) {
      return back();
    }
    if (state?.mode === "Off") return;
    window.focusPaper();
    go(
      "Menu",
      upload && !uploading
        ? 0
        : Math.max(0, ["Ask", "Mom", "Dad"].indexOf(state.target)),
      step,
    );
  }
  document.body.dataset.model = "ready";
  return {
    screen: draw,
    open,
    menu: () => Boolean(page),
    next,
    select: choose,
    motion(key, down) {
      for (const el of document.querySelectorAll(`[data-key="${key}"]`)) el.classList.toggle("down", down);
    },
  };
})();
