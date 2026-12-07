const { openMenu, choose, record } = require("./test_keys.cjs");
// Exercise the real canvas, native firmware bitmaps and browser menu renderer.
// Use the browser clock so the drive phases and one-frame mailbox are repeatable.
const assert = require("node:assert/strict");
const { chromium } = require("playwright");
const env = require("./env.cjs");
const url = env("TEST_URL");
if (!url) throw Error("Set KIPHONE_TEST_URL to an isolated relay.");

async function pixels(page) {
  const bits = await page.locator("#ink").evaluate((c) => {
    const rgba = c.getContext("2d").getImageData(0, 0, c.width, c.height).data;
    let red = "";
    for (let i = 0; i < rgba.length; i += 4)
      red += String.fromCharCode(rgba[i]);
    return btoa(red);
  });
  return Buffer.from(bits, "base64");
}
const phase = (p) => p.locator("#ink").getAttribute("data-refresh");
const click = (p, id) =>
  p.evaluate((id) => document.getElementById(id).click(), id);

(async () => {
  const browser = await chromium.launch({
    executablePath:
      env("CHROMIUM"),
  });
  try {
    const reference = await browser.newPage({ reducedMotion: "reduce" });
    const page = await browser.newPage({ reducedMotion: "no-preference" });
    await page.clock.install({ time: new Date("2025-01-01T12:00:00Z") });
    await page.clock.pauseAt(new Date("2025-01-01T12:00:10Z"));
    for (const p of [reference, page]) {
      const font = p.waitForResponse((r) =>
        r.url().endsWith("/paper-font.bin"),
      );
      await p.goto(url);
      await (await font).finished();
      await p.locator("#link").getByText("LTE connected").waitFor();
    }
    const home = await pixels(reference);
    assert.equal(await phase(reference), "idle");
    assert.equal(await phase(page), "full");
    await page.clock.runFor(200);
    const inverted = await pixels(page);
    assert.ok(inverted[0] < 100, "full refresh also drives the white margin");
    await page.clock.runFor(1399);
    assert.equal(await phase(page), "full");
    await page.clock.runFor(1);
    assert.equal(await phase(page), "idle");
    assert.deepEqual(await pixels(page), home);
    for (const p of [page, reference]) await openMenu(p);
    const menu = await pixels(reference);
    assert.equal(await phase(page), "partial");
    await page.clock.runFor(254);
    const mid = await pixels(page);
    let darkening = 0,
      clearing = 0;
    for (let i = 0; i < home.length; i++) {
      if (home[i] === menu[i])
        assert.equal(mid[i], home[i], "stationary pixel moved");
      else {
        assert.ok(
          mid[i] > 24 && mid[i] < 241,
          "changing pixel must be in transit",
        );
        if (home[i] < menu[i]) clearing++;
        else darkening++;
      }
    }
    assert.ok(clearing && darkening);
    // Three UI actions during BUSY. Only the last selection should be drawn next.
    for (let n = 0; n < 3; n++)
      for (const p of [page, reference]) await p.keyboard.press("ArrowDown");
    await page.clock.runFor(346);
    assert.deepEqual(await pixels(page), menu);
    assert.equal(await phase(page), "partial");
    await page.clock.runFor(600);
    const latest = await pixels(reference);
    assert.deepEqual(await pixels(page), latest);
    assert.equal(await phase(page), "idle");
    await page.clock.runFor(1300); // Two polls with no pixel change
    assert.equal(await phase(page), "idle");
    for (let write = 4; write <= 7; write++) {
      await page.keyboard.press("ArrowDown");
      assert.equal(await phase(page), write === 7 ? "full" : "partial");
      await page.clock.runFor(write === 7 ? 1600 : 600);
    }
    const asleep = await pixels(page);
    await click(page, "power");
    await page.locator("#link").getByText("Sleeping").waitFor();
    await page.clock.runFor(5000);
    assert.deepEqual(
      await pixels(page),
      asleep,
      "sleep changed the retained menu",
    );
    await click(page, "power");
    await page.waitForFunction(
      () => document.querySelector("#ink").dataset.refresh === "full",
    );
    await page.clock.runFor(1600);
    assert.ok(
      (await pixels(page)).every((v) => v === 241),
      "cold start clears white first",
    );
    assert.equal(
      await phase(page),
      "full",
      "first image needs its own drive cycle",
    );
    await page.clock.runFor(225);
    assert.ok((await pixels(page))[0] < 100);
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.waitForFunction(
      () => document.querySelector("#ink").dataset.refresh === "idle",
    );
    assert.ok((await pixels(page)).every((v) => v === 24 || v === 241));
    console.log(
      "Passed full and partial timing, per-pixel transitions, exact settling, latest-frame queue, cadence, sleep, wake and reduced motion.",
    );
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
