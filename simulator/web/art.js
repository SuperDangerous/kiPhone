// Small, deliberately pixel-drawn illustrations for the radio.
(() => {
  const land = document.querySelector("#land");
  land.width = 256;
  land.height = 216;
  const g = land.getContext("2d");
  function box(color, x, y, w, h) {
    g.fillStyle = color;
    g.fillRect(x, y, w, h);
  }
  box("#bdddd4", 0, 0, 256, 216);
  for (let y = -12; y <= 12; y++) {
    const extent = Math.floor(Math.sqrt(144 - y * y));
    box("#f5e3a8", 199 - extent, 36 + y, extent * 2 + 1, 1);
  }
  function cloud(x, y, size) {
    [
      [0, 4, 26, 2],
      [4, 2, 17, 3],
      [9, 0, 7, 3],
    ].forEach(([a, b, w, h]) =>
      box("#e8efda", x + a * size, y + b * size, w * size, h * size),
    );
  }
  cloud(24, 38, 1);
  cloud(72, 60, 1);
  cloud(168, 48, 1);
  function ridge(color, points) {
    for (let i = 1; i < points.length; i++) {
      const [x0, y0] = points[i - 1],
        [x1, y1] = points[i];
      for (let x = x0; x < x1; x++) {
        const y = Math.floor(y0 + ((y1 - y0) * (x - x0)) / (x1 - x0));
        box(color, x, y, 1, 216 - y);
      }
    }
  }
  ridge("#96bdb2", [
    [0, 125],
    [29, 106],
    [48, 112],
    [72, 91],
    [101, 115],
    [140, 104],
    [156, 109],
    [191, 82],
    [222, 102],
    [256, 90],
  ]);
  ridge("#719c90", [
    [0, 135],
    [30, 119],
    [55, 123],
    [81, 141],
    [115, 139],
    [149, 128],
    [179, 136],
    [210, 115],
    [233, 120],
    [256, 111],
  ]);
  ridge("#527e71", [
    [0, 153],
    [22, 145],
    [65, 158],
    [98, 157],
    [137, 150],
    [166, 154],
    [206, 145],
    [229, 139],
    [256, 142],
  ]);
  ridge("#3e695d", [
    [0, 168],
    [28, 166],
    [51, 162],
    [72, 167],
    [108, 174],
    [142, 169],
    [177, 171],
    [214, 164],
    [256, 159],
  ]);
  function fir(x, y, h, color) {
    for (let i = 0; i < h; i++) {
      const half =
        Math.floor((i / h) * h * 0.24) - (i === Math.ceil(h * 0.64) ? 1 : 0);
      box(color, x - half, y - h + i, 1 + 2 * half, 1);
    }
    box(color, x, y, 2, 3);
  }
  for (const [x, y, h] of [
    [5, 163, 24],
    [12, 165, 16],
    [24, 162, 11],
    [43, 164, 7],
    [209, 160, 12],
    [218, 159, 20],
    [230, 158, 28],
    [241, 157, 19],
    [253, 158, 32],
  ])
    fir(x, y, h, "#436e60");
  for (const [x, y, h] of [
    [3, 184, 29],
    [15, 182, 18],
    [23, 185, 13],
    [236, 187, 24],
    [248, 184, 36],
  ])
    fir(x, y, h, "#335b50");
  document.querySelector(".viewtabs").addEventListener("click", (e) => {
    const tab = e.target.closest("[data-pose]");
    if (!tab) return;
    for (const view of document.querySelectorAll("[data-view]"))
      view.hidden = view.dataset.view !== tab.dataset.pose;
    for (const b of document.querySelectorAll("[data-pose]"))
      b.setAttribute("aria-pressed", String(b === tab));
  });
})();

// The front aperture and key outlines are projected from the same GLB cameras.
(() => {
  const stage = document.querySelector(".views");
  const screen = document.querySelector("#screenHit");
  const framing = document.querySelector("#framing");
  const ink = document.querySelector("#ink");
  let whole = false;
  function register() {
    const dpr = window.devicePixelRatio || 1;
    const rect = stage.getBoundingClientRect();
    if (!rect.width) return;
    const [cx, cy, sw, sh] = handsetCAD.front.screen;
    const snap = n => Number.isInteger(dpr) ? Math.round(n) : Math.round(n*dpr)/dpr;
    // A whole number of physical pixels per dot (3 x 3 panel pixels), so every dot is
    // the same size. Zoomed out, the handset is sized from the screen, not the other way.
    const perDot = s => Math.max(1, Math.floor(s*3*dpr + 1e-6))/(3*dpr);
    const maxScale = Math.min((rect.height-110)/ink.height, (rect.width-36)/ink.width);
    const fw = handsetCAD.front.aspect*sw; // Screen width per unit of handset height.
    const fitted = Math.min((rect.height-90)*0.98,rect.width/handsetCAD.front.aspect);
    const unit = whole ? perDot(fitted*fw/ink.width) : perDot(maxScale);
    const height = whole ? ink.width*unit/fw : ink.height*unit/sh;
    for (const pose of stage.querySelectorAll(".pose")) {
      const view = pose.closest("figure").dataset.view;
      const model = handsetCAD[view];
      const width = height*model.aspect;
      const dx = snap(rect.x+(rect.width-width)/2)-rect.x;
      const dy = snap(rect.y+(rect.height-height)/2)-rect.y;
      Object.assign(pose.style,{width:width+"px",height:height+"px",left:dx+"px",top:dy+"px"});
      if (view === "front") {
        Object.assign(screen.style,{
          left:(snap(rect.x+dx+width*(cx-sw/2))-rect.x-dx)+"px",
          top:(snap(rect.y+dy+height*(cy-sh/2))-rect.y-dy)+"px",
          width:ink.width*unit+"px", height:ink.height*unit+"px"
        });
        const panelScale = unit;
        Object.assign(ink.style, {width:ink.width+"px", height:ink.height+"px",
          transformOrigin:"0 0", transform:"scale("+panelScale+")"});
      } else if (view === "left") {
        for (const key of ["talk","up","select","down"]) {
          const [x,y,w,h] = model[key];
          Object.assign(document.getElementById(key+"Hit").style,{left:x*100+"%",top:y*100+"%",width:w*100+"%",height:h*100+"%"});
        }
      }
    }
  }
  function setWhole(value) {
    whole = value;
    framing.setAttribute("aria-pressed", String(value));
    framing.textContent = whole ? "Zoom in on screen" : "See whole handset";
    register();
  }
  framing.onclick = () => setWhole(!whole);
  window.focusPaper = () => {
    document.querySelector("[data-pose=front]").click();
    setWhole(false);
  };
  const layout = new ResizeObserver(register);
  layout.observe(stage);
  window.addEventListener("resize", register);
  register();
})();
