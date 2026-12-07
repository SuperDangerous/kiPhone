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

  // Pre-order: the section stays hidden unless the site's server says pre-orders
  // are open. Only the published host has that server; elsewhere add ?preorder
  // to the address to ask a local one. Checkout saves a card and charges nothing.
  const pre = document.getElementById("preorder");
  if (pre && (location.hostname === "superdangerous.net" || new URLSearchParams(location.search).has("preorder"))) {
    const api = "/api/kiphone/preorder";
    const $ = name => pre.querySelector(`[data-preorder="${name}"]`);
    const form = $("form"), qty = $("quantity"), submit = $("submit"), statusEl = $("status");
    let info = null;
    const say = (text, kind) => {
      statusEl.hidden = !text;
      statusEl.textContent = text || "";
      statusEl.className = "preorder-status" + (kind ? " " + kind : "");
    };
    const money = cents => new Intl.NumberFormat("en-IE", { style: "currency", currency: info.currency.toUpperCase(), minimumFractionDigits: cents % 100 ? 2 : 0 }).format(cents / 100);
    const total = () => {
      const n = Number(qty.value) || 1;
      $("today").textContent = money(0);
      $("later").textContent = money(info.amount * n);
      submit.firstChild.textContent = n === 1 ? "Pre-order a kit " : `Pre-order ${n} kits `;
    };
    fetch(api, { headers: { accept: "application/json" } })
      .then(r => (r.ok ? r.json() : null))
      .then(data => {
        if (!data || !data.enabled) return;
        info = data;
        pre.hidden = false;
        document.querySelector(".menu-preorder")?.removeAttribute("hidden");
        $("price").textContent = data.display;
        if (data.estimate) { $("when").textContent = data.estimate; $("when-row").hidden = false; }
        const most = Math.min(data.maxQuantity || 4, data.remaining ?? Infinity);
        [...qty.options].forEach(o => { o.disabled = Number(o.value) > most; });
        total();
        qty.addEventListener("change", total);
        const done = new URLSearchParams(location.search).get("preorder");
        if (data.soldOut) {
          pre.classList.add("sold-out");
          say("The first batch is full. Thank you! Check back soon for the next one.");
        } else if (done === "done") {
          say("Your kit is reserved. You have not been charged. Check your email for the details.", "done");
        } else if (done === "paid") {
          say("Payment received. Thank you! We'll email you when your kit is on the way.", "done");
        } else if (done === "cancelled") {
          say("No problem. Nothing was saved and you have not been charged.");
        } else if (data.remaining !== null && data.remaining <= 20) {
          say(`${data.remaining} ${data.remaining === 1 ? "kit is" : "kits are"} left in the first batch.`);
        }
        if (done) setTimeout(() => pre.scrollIntoView({ block: "start" }), 0);
      })
      .catch(() => {});
    form.addEventListener("submit", async e => {
      e.preventDefault();
      if (!info) return;
      submit.disabled = true;
      say("Opening secure checkout…");
      try {
        const r = await fetch(api, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ quantity: Number(qty.value) || 1 }) });
        const data = await r.json().catch(() => ({}));
        if (!r.ok || !data.url) throw new Error(data.error || "Something went wrong. Please try again.");
        if (window.plausible) window.plausible("Pre-order started", { props: { quantity: qty.value } });
        location.assign(data.url);
      } catch (err) {
        say(err.message, "error");
        submit.disabled = false;
      }
    });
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
