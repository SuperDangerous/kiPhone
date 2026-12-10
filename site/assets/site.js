// Small progressive enhancements: header rule on scroll, reveal-on-scroll, active contents link.
(() => {
  const here = document.currentScript ? document.currentScript.src : location.href;
  // Cookie-free, aggregate page counts with Plausible, only on the published site.
  // Local copies, previews and tests make no third-party request.
  if (location.hostname === "superdangerous.net") {
    const s = document.createElement("script");
    s.defer = true;
    s.dataset.domain = "superdangerous.net";
    s.src = "https://plausible.io/js/plausible.js";
    document.head.append(s);
  }

  const head = document.querySelector(".site-head");
  // Mobile menu: a full-screen sheet under the header. Escape, a link or the button closes it.
  const btn = document.querySelector(".menu-btn");
  const menu = document.getElementById("site-menu");
  if (btn && menu) {
    const label = btn.querySelector(".menu-label");
    const set = open => {
      btn.setAttribute("aria-expanded", String(open));
      btn.setAttribute("aria-label", open ? "Close menu" : "Open menu");
      if (label) label.textContent = open ? "Close" : "Menu";
      menu.classList.toggle("open", open);
      document.documentElement.classList.toggle("menu-open", open);
    };
    set(false);
    btn.addEventListener("click", () => {
      const open = btn.getAttribute("aria-expanded") !== "true";
      set(open);
      if (open) menu.querySelector("a")?.focus({ preventScroll: true });
    });
    menu.addEventListener("click", e => { if (e.target.closest("a")) set(false); });
    addEventListener("keydown", e => { if (e.key === "Escape" && menu.classList.contains("open")) { set(false); btn.focus(); } });
    matchMedia("(min-width: 901px)").addEventListener("change", e => { if (e.matches) set(false); });
  }
  const measure = () => head && document.documentElement.style.setProperty("--head-h", head.offsetHeight + "px");
  measure();
  addEventListener("resize", measure, { passive: true });
  const onScroll = () => head && head.classList.toggle("scrolled", scrollY > 8);
  addEventListener("scroll", onScroll, { passive: true });
  onScroll();

  const reveal = document.querySelectorAll("[data-reveal]");
  if ("IntersectionObserver" in window) {
    const io = new IntersectionObserver(entries => {
      for (const e of entries) if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); }
    }, { rootMargin: "0px 0px -8% 0px" });
    reveal.forEach(el => io.observe(el));
  } else reveal.forEach(el => el.classList.add("in"));

  // Load the 3D viewer (three.js and a 3.6 MB model) only as the reader approaches it.
  const viewport = document.getElementById("viewport");
  if (viewport) {
    const load = () => import(new URL("viewer.js", here).href);
    if ("IntersectionObserver" in window) {
      const near = new IntersectionObserver(entries => {
        if (entries.some(e => e.isIntersecting)) { near.disconnect(); load(); }
      }, { rootMargin: "600px 0px" });
      near.observe(viewport);
    } else load();
  }

  // How it works: scroll drives the handset. Each beat lists firmware frames; the
  // reader's position inside a beat picks one, and the screen repaints like e-paper.
  const story = document.querySelector("[data-story]");
  if (story) {
    const beats = [...story.querySelectorAll(".beat")];
    const base = new URL(".", story.querySelector(".ink-new").src);
    const plan = beats.map(b => ({
      frames: b.dataset.frames.split(" ").map(f => new URL(f + ".png", base).href),
      keys: b.dataset.keys.split(" "),
    }));
    // Load every frame up front: they are tiny two-colour PNGs.
    for (const step of plan) for (const src of step.frames) { const i = new Image(); i.src = src; }
    const oldInk = story.querySelector(".ink-old"), newInk = story.querySelector(".ink-new");
    const sideKeys = [...story.querySelectorAll(".device-side i")];
    const labels = [...story.querySelectorAll(".key-label")];
    const count = story.querySelector(".story-count b");
    let shown = "", beatShown = -1, ticking = false, cleanAfter = 0;
    const paint = (src, full) => {
      if (src === shown) return;
      oldInk.src = shown || src;
      shown = src;
      newInk.classList.remove("partial", "full");
      newInk.src = src;
      void newInk.offsetWidth; // Restart the refresh animation.
      newInk.classList.add(full ? "full" : "partial");
    };
    const update = () => {
      ticking = false;
      const mobile = matchMedia("(max-width:860px)").matches;
      const focus = innerHeight * (mobile ? 0.78 : 0.5);
      let at = 0, progress = 0;
      beats.forEach((b, i) => {
        const r = b.getBoundingClientRect();
        if (r.top <= focus) { at = i; progress = Math.min(0.999, Math.max(0, (focus - r.top) / r.height)); }
      });
      const step = plan[at];
      const frame = Math.min(step.frames.length - 1, Math.floor(progress * step.frames.length));
      const changedBeat = at !== beatShown;
      // The panel cleans with a full refresh every sixth change, and on each new beat.
      paint(step.frames[frame], changedBeat || ++cleanAfter % 6 === 0);
      if (changedBeat) {
        beatShown = at;
        beats.forEach((b, i) => b.classList.toggle("on", i === at));
        if (count) count.textContent = String(at + 1).padStart(2, "0");
      }
      const key = step.keys[frame];
      sideKeys.forEach(k => {
        const on = k.dataset.key === key;
        k.classList.toggle("on", on);
        k.classList.toggle("pressed", on && (key === "talk" || frame !== shownFrame));
      });
      labels.forEach(l => l.classList.toggle("on", l.dataset.for === key));
      shownFrame = frame;
    };
    let shownFrame = -1;
    story.classList.add("live");
    addEventListener("scroll", () => { if (!ticking) { ticking = true; requestAnimationFrame(update); } }, { passive: true });
    addEventListener("resize", update, { passive: true });
    update();
  }

  // Every part is a lesson: on wide, tall screens the cards travel sideways while
  // the section stays pinned, so the reader scrolls through them like a shelf.
  const shelf = document.querySelector("[data-shelf]");
  if (shelf) {
    const track = shelf.querySelector(".lessons");
    const count = shelf.querySelector(".shelf-count b");
    const bar = shelf.querySelector(".shelf-bar i");
    const cards = [...track.children];
    const wide = matchMedia("(min-width:1025px) and (min-height:820px) and (prefers-reduced-motion:no-preference)");
    let distance = 0, raf = false;
    const layout = () => {
      shelf.classList.toggle("pinned", wide.matches);
      track.style.transform = "";
      if (!wide.matches) { shelf.style.height = ""; return; }
      distance = Math.max(0, track.scrollWidth - track.parentElement.clientWidth);
      shelf.style.height = innerHeight + distance + "px";
      move();
    };
    const move = () => {
      raf = false;
      if (!wide.matches) return;
      const top = shelf.getBoundingClientRect().top;
      const p = Math.min(1, Math.max(0, -top / Math.max(1, distance)));
      track.style.transform = `translate3d(${-p * distance}px,0,0)`;
      if (bar) bar.style.transform = `scaleX(${0.12 + 0.88 * p})`;
      if (count) count.textContent = String(Math.min(cards.length, 1 + Math.floor(p * cards.length * 0.999))).padStart(2, "0");
    };
    addEventListener("scroll", () => { if (!raf) { raf = true; requestAnimationFrame(move); } }, { passive: true });
    addEventListener("resize", layout, { passive: true });
    wide.addEventListener("change", layout);
    if (document.readyState === "complete") layout(); else addEventListener("load", layout);
    layout();
  }

  const links = [...document.querySelectorAll(".contents a[href^='#']")];
  if (!links.length || !("IntersectionObserver" in window)) return;
  const byId = new Map(links.map(a => [a.hash.slice(1), a]));
  let first = true;
  const spy = new IntersectionObserver(entries => {
    if (first) { first = false; if (scrollY < 200) return; }
    for (const e of entries) if (e.isIntersecting) {
      links.forEach(a => a.removeAttribute("aria-current"));
      const link = byId.get(e.target.id);
      if (!link) continue;
      link.setAttribute("aria-current", "true");
      // Keep the active chip in view when the contents scroll sideways on small screens.
      const bar = link.parentElement;
      if (bar.scrollWidth > bar.clientWidth) bar.scrollTo({ left: link.offsetLeft - bar.clientWidth / 2 + link.offsetWidth / 2, behavior: "smooth" });
    }
  }, { rootMargin: "-30% 0px -60% 0px" });
  byId.forEach((_, id) => { const s = document.getElementById(id); if (s) spy.observe(s); });
})();

// Sharp e-paper. The panel is 160 dots across, each 3 x 3 panel pixels. A live screen is
// shown at a whole number of device pixels per dot, so every dot is the same size, and
// the handset drawing around it is sized from the screen rather than the other way round.
(() => {
  const fits = [];
  const story = document.querySelector("[data-story] .stage");
  if (story) {
    const inner = story.querySelector(".stage-inner"), count = story.querySelector(".story-count");
    fits.push({
      box: story, body: story.querySelector(".device"), glass: story.querySelector(".glass"),
      peers: [story.querySelector(".device-side"), inner],
      // As tall as the stage allows under the counter, as wide as its column allows.
      room(h) {
        const pad = parseFloat(getComputedStyle(inner).paddingLeft) || 0;
        const tall = (story.clientHeight - (count ? count.offsetHeight + 30 : 0)) / h;
        const wide = (story.clientWidth - pad) / (inner.getBoundingClientRect().width - pad);
        return Math.min(tall, wide);
      },
    });
  }
  const bench = document.querySelector(".workbench");
  if (bench && bench.querySelector(".glass")) {
    const front = bench.querySelector(".front"), rail = bench.querySelector(".rail");
    fits.push({
      box: bench, body: front, glass: bench.querySelector(".glass"), peers: [rail],
      room(h) {
        const side = rail.offsetWidth ? rail.getBoundingClientRect().width : 0;
        const margins = side ? bench.clientWidth * 0.14 : 0;
        return Math.min(bench.clientHeight * 0.99 / h,
          (bench.clientWidth - margins - 8) / (front.getBoundingClientRect().width + side));
      },
    });
  }
  if (!fits.length) return;
  const dpr = () => window.devicePixelRatio || 1;
  function size(f) {
    const { body, glass, peers } = f;
    for (const el of [body, ...peers]) el.style.height = "";
    glass.removeAttribute("style");
    glass.classList.remove("sharp");
    const h = body.getBoundingClientRect().height, gw = glass.getBoundingClientRect().width;
    if (!h || !gw) return;
    const r = dpr(), grow = Math.max(1, f.room(h));
    const k = Math.max(1, Math.floor(gw * grow * r / 160 + 1e-6)); // Device pixels per dot.
    f.width = k * 160 / r;
    const height = h * f.width / gw;
    for (const el of [body, ...peers]) el.style.height = height + "px";
    f.left = f.top = null;
    place(f);
    glass.classList.add("sharp");
  }
  // Put the screen's corner on a device pixel; percentages and centring land between them.
  function place(f) {
    if (!f.width) return;
    const r = dpr(), b = f.body.getBoundingClientRect();
    const x = b.width * 0.143077, y = b.height * 0.168571;
    const left = Math.round((b.left + x) * r) / r - b.left;
    const top = Math.round((b.top + y) * r) / r - b.top;
    if (left === f.left && top === f.top) return;
    f.left = left; f.top = top;
    Object.assign(f.glass.style, { inset: "auto", left: left + "px", top: top + "px",
      width: f.width + "px", height: f.width * 5 / 3 + "px" });
    f.glass.style.setProperty("--ink-scale", f.width / 480);
  }
  let queued = 0;
  const all = () => { queued = 0; fits.forEach(size); };
  const soon = () => { if (!queued) queued = requestAnimationFrame(all); };
  const observer = new ResizeObserver(soon);
  fits.forEach(f => observer.observe(f.box));
  window.addEventListener("resize", soon);
  window.addEventListener("scroll", () => requestAnimationFrame(() => fits.forEach(place)), { passive: true });
  all();
})();
