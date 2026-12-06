const { openMenu, choose, record } = require("./test_keys.cjs");
const { chromium } = require("playwright");
const fs = require("node:fs");
const path = require("node:path");
const fixture = process.env.POCKET_TEST_WAV,
  out = process.env.POCKET_TEST_OUTPUT;
if (!fixture || !out || !process.env.POCKET_TEST_URL)
  throw Error("Use a fresh test server, WAV fixture and output directory.");
fs.mkdirSync(out, { recursive: true });
(async () => {
  const browser = await chromium.launch({
    executablePath:
      process.env.POCKET_CHROMIUM,
    headless: true,
    args: [
      "--use-angle=swiftshader",
      "--enable-unsafe-swiftshader",
      "--autoplay-policy=no-user-gesture-required",
      "--use-fake-device-for-media-stream",
      "--use-fake-ui-for-media-stream",
      "--use-file-for-fake-audio-capture=" + fixture,
    ],
  });
  try {
    const page = await browser.newPage({
      viewport: { width: 1260, height: 805 },
      permissions: ["microphone"],
    });
    page.setDefaultTimeout(15000);
    let errors = [];
    page.on("pageerror", (e) => errors.push(e.message));
    const url = process.env.POCKET_TEST_URL;
    await page.goto(url);
    await page.waitForSelector("body[data-model=ready]");
    await page.screenshot({ path: path.join(out, "desktop.png") });
    const state = () =>
      page.evaluate(async () => await (await fetch("/api/state")).json());
    const until = async (fn, ms = 75000) => {
      let end = Date.now() + ms;
      while (Date.now() < end) {
        let s = await state();
        if (fn(s)) return s;
        await page.waitForTimeout(300);
      }
      throw Error("Timed out");
    };
    await choose(page, "Dad");
    await page.locator(".grownups summary").click();

    for (const [condition, label] of [
      ["locked", "SIM locked"],
      ["denied", "Network denied"],
      ["data", "Connecting data"],
    ]) {
      await page.selectOption("#coverage", condition);
      await until((s) => s.link === label);
    }
    await page.selectOption("#coverage", "sim");
    await until((s) => s.link === "No SIM");
    await page.fill("#script", "See you at the park.");
    await page.locator("#script").blur();
    await record(page);
    await until((s) =>
      s.notes.some(
        (n) => n.body === "See you at the park." && n.state === "queued",
      ),
    );
    await page.click("#power");
    await until((s) => s.mode === "Off");
    await page.reload();
    await until((s) => s.mode === "Off");
    await page.locator(".grownups summary").click();
    await page.click("#power");

    await page.selectOption("#coverage", "good");
    await until((s) =>
      s.notes.some(
        (n) => n.body === "See you at the park." && n.state === "delivered",
      ),
    );
    await page.locator("#coverage").blur();
    await choose(page, "Mom");
    await until((s) => s.target === "Mom");
    await record(page, 3300);
    await until((s) =>
      s.notes.some(
        (n) => n.who === "Mom" && n.audio && n.state === "delivered",
      ),
    );
    await page.selectOption("#parentWho", "Mom");
    await page.fill("#reply", "Dinner is ready.");
    await page.getByRole("button", { name: "Send reply", exact: true }).click();
    await until((s) => s.unread > 0);
    await page.keyboard.press("Enter");
    await until((s) =>
      s.notes.some((n) => n.body === "Dinner is ready." && n.heard),
    );
    await choose(page, "Ask");
    await page.fill("#script", "Why does the moon shine?");
    await page.locator("#script").blur();
    await record(page);
    // The intent worker allows 95 s before synthesis and simulated downlink.
    await until((s) =>
      s.notes.some((n) => n.dir === "in" && n.who === "Ask" && n.audio),
      150000,
    );
    await until((s) =>
      s.notes.some((n) => n.who === "Ask" && n.dir === "in" && n.heard),
    );
    await page.selectOption("#parentWho", "Dad");
    await page.click("#parentMic");
    await page.waitForFunction(
      () =>
        document.querySelector("#parentMic").textContent ===
        "Finish voice reply",
    );
    await page.waitForTimeout(3300);
    await page.click("#parentMic");
    await until((s) =>
      s.notes.some(
        (n) =>
          n.dir === "in" &&
          n.who === "Dad" &&
          n.state === "delivered" &&
          n.audio,
      ),
    );
    await page.setViewportSize({ width: 385, height: 825 });
    await page.screenshot({
      path: path.join(out, "mobile.png"),
      fullPage: true,
    });
    if (
      await page.evaluate(
        () => document.documentElement.scrollWidth > innerWidth,
      )
    )
      throw Error("Mobile overflow");
    console.log(
      "Verified full flows",
      JSON.stringify(
        (await state()).notes.map((n) => [
          n.dir,
          n.who,
          n.state,
          n.body,
          n.heard,
        ]),
      ),
      "errors",
      errors,
    );
    if (errors.length) throw Error(errors.join(";"));
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
