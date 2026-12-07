// Small progressive enhancements: header rule on scroll, reveal-on-scroll, active contents link.
(() => {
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
