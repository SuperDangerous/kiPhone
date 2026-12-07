const { openMenu, choose, highlight } = require("./test_keys.cjs");
// Check panel pixels and navigation on desktop, Retina and a narrow screen.
const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const path = require("node:path"),
  fs = require("node:fs");
const env = require("./env.cjs");
const url = env("TEST_URL"),
  out = env("TEST_OUTPUT");
if (!url || !out) throw Error("Set KIPHONE_TEST_URL and KIPHONE_TEST_OUTPUT.");
fs.mkdirSync(out, { recursive: true });
(async () => {
  const browser = await chromium.launch({
    executablePath:
      env("CHROMIUM"),
  });
  try {
    for (const [label, w, h, dpr] of [
      ["desktop", 1280, 820, 1],
      ["retina", 1512, 880, 2],
      ["phone", 390, 844, 3],
    ]) {
      const page = await browser.newPage({
        viewport: { width: w, height: h },
        deviceScaleFactor: dpr,
      });
      const errors = [];
      page.on("pageerror", (e) => errors.push(e.message));
      await page.goto(url);
      await page.waitForFunction(
        () => document.querySelector("#link").textContent === "LTE connected",
      );
      await choose(page, "Ask");
      await page.locator("#ink").waitFor();
      await page.waitForFunction(
        () => document.querySelector("#ink").dataset.refresh === "idle",
      );
      const box = await page.locator("#ink").boundingBox();
      assert.ok(box.width > 145 && box.height <= h && box.y >= 0);
      assert.ok(Math.abs(box.width / box.height - 0.6) < 0.001);
      const snap = await page
        .locator("#ink")
        .evaluate((c) => ({ w: c.width, h: c.height, data: c.toDataURL() }));
      assert.equal(snap.w, 480);
      assert.equal(snap.h, 800);
      fs.writeFileSync(
        path.join(out, label + "-ink.png"),
        Buffer.from(snap.data.split(",")[1], "base64"),
      );
      const screenshot = await page.screenshot({
        path: path.join(out, label + "-home.png"),
        animations: "disabled",
      });
      // Compare the composited browser screenshot to the one-bit panel, including
      // every Retina subpixel. A blurred filter or a half-pixel offset fails here.
      const mismatch = await page.evaluate(
        async ({ screenshot64, original, box, dpr }) => {
          async function pixels(src, left, top, width, height) {
            const image = new Image();
            image.src = src;
            await image.decode();
            const crop = document.createElement("canvas");
            crop.width = width;
            crop.height = height;
            const ctx = crop.getContext("2d");
            ctx.drawImage(image, -left, -top);
            return ctx.getImageData(0, 0, width, height).data;
          }
          const w = 480, h = 800;
          const scale = box.width * dpr / w;
          if (Math.abs(scale - Math.round(scale)) > 0.001) return null;
          const step = Math.round(scale);
          const ink = await pixels(original, 0, 0, w, h);
          const capture = await pixels(
            "data:image/png;base64," + screenshot64,
            Math.round(box.x * dpr),
            Math.round(box.y * dpr),
            w * step,
            h * step,
          );
          for (let y = 0; y < h * step; y++) {
            for (let x = 0; x < w * step; x++) {
              const expected =
                4 * (Math.floor(y / step) * w + Math.floor(x / step));
              const actual = 4 * (y * w * step + x);
              for (let channel = 0; channel < 4; channel++) {
                if (ink[expected + channel] !== capture[actual + channel])
                  return { x, y, channel };
              }
            }
          }
          return null;
        },
        {
          screenshot64: screenshot.toString("base64"),
          original: snap.data,
          box,
          dpr,
        },
      );
      assert.deepEqual(
        mismatch,
        null,
        label + ": panel pixels changed on screen",
      );
      fs.writeFileSync(
        path.join(out, label + "-geometry.json"),
        JSON.stringify({ box, dpr }),
      );
      await page.click("#framing");
      assert.ok((await page.locator("#ink").boundingBox()).width <= box.width);
      await openMenu(page);
      assert.equal((await page.locator("#ink").boundingBox()).width, box.width);
      assert.equal(
        await page.locator("#spokenScreen").textContent(),
        "Mom",
      );
      await highlight(page, "Messages");
      await page.keyboard.press("Enter");
      assert.match(await page.locator("#spokenScreen").textContent(), /^Messages/);
      await highlight(page, "Back");
      await page.keyboard.press("Enter");
      await page.waitForFunction(() => document.body.dataset.menu === "closed");
      assert.equal(
        await page.locator("#spokenScreen").textContent(),
        "Ask. Ready",
      );
      await openMenu(page);
      await highlight(page, "Back");
      await page.waitForFunction(
        () => document.querySelector("#ink").dataset.refresh === "idle",
      );
      await page.screenshot({
        path: path.join(out, label + "-navigation.png"),
      });
      await page.keyboard.press("Enter");
      assert.equal(
        await page.locator("#spokenScreen").textContent(),
        "Ask. Ready",
      );
      await choose(page, "Dad");
      await page.click("#screenHit");
      assert.equal(
        await page.locator("body").getAttribute("data-menu"),
        "closed",
      );
      assert.ok(
        await page.evaluate(
          () => document.documentElement.scrollWidth <= innerWidth,
        ),
      );
      if (label === "desktop") {
        await page.locator(".grownups summary").click();
        await page.locator("#script").focus();
        await page.keyboard.type("Tap Ask to play");
        assert.equal(
          await page.locator("#script").inputValue(),
          "Tap Ask to play",
        );
        assert.equal(
          await page.locator("body").getAttribute("data-menu"),
          "closed",
        );
      }
      assert.deepEqual(errors, []);
      await page.close();
      console.log(label, box, dpr);
    }
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
