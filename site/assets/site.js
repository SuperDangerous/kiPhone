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

  const links = [...document.querySelectorAll(".contents a[href^='#']")];
  if (!links.length || !("IntersectionObserver" in window)) return;
  const byId = new Map(links.map(a => [a.hash.slice(1), a]));
  let first = true;
  const spy = new IntersectionObserver(entries => {
    if (first) { first = false; if (scrollY < 200) return; }
    for (const e of entries) if (e.isIntersecting) {
      links.forEach(a => a.removeAttribute("aria-current"));
      byId.get(e.target.id)?.setAttribute("aria-current", "true");
    }
  }, { rootMargin: "-30% 0px -60% 0px" });
  byId.forEach((_, id) => { const s = document.getElementById(id); if (s) spy.observe(s); });
})();
