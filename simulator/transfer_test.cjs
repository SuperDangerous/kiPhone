// Exercise the simulated handset hop with real captured bytes in a fresh local relay.
const assert = require("node:assert/strict");
const { chromium } = require("playwright");
const { choose } = require("./test_keys.cjs");
const env = require("./env.cjs");
const url = env("TEST_URL"),
  fixture = env("TEST_WAV");
if (!url || !fixture)
  throw Error("Use an isolated test relay and a WAV microphone fixture.");
(async () => {
  const browser = await chromium.launch({
    executablePath:
      env("CHROMIUM"),
    args: [
      "--use-fake-device-for-media-stream",
      "--use-fake-ui-for-media-stream",
      "--use-file-for-fake-audio-capture=" + fixture,
    ],
  });
  try {
    const p = await browser.newPage({
      permissions: ["microphone"],
      reducedMotion: "reduce",
    });
    const errors = [];
    p.on("pageerror", (e) => errors.push(e.message));
    await p.goto(url);
    const snapshot = async () =>
      (await p.request.get(url + "/api/state")).json();
    assert.equal((await snapshot()).notes.length, 0);
    assert.equal((await snapshot()).transport, "local");
    await p.locator(".grownups summary").click();
    await p.selectOption("#codec", "PCM");
    await p.selectOption("#coverage", "lost");
    await p.selectOption("#bandwidth", "64");
    await p.locator("#bandwidth").blur();
    // A transfer in progress reads "Sending to Dad · step 2 of 4"; plain "Sending" comes before the first bytes move.
    const onTransfer = () =>
      p.waitForFunction(() =>
        /^Sending to \w+ · step \d of 4/.test(document.querySelector("#spokenScreen").textContent),
      );
    const onScreen = (label) =>
      p.waitForFunction(
        (label) =>
          document.querySelector("#spokenScreen").textContent.startsWith(label),
        label,
      );
    // Read the actual 1-bit segment outlines, including the 0% state.
    const hasSegments = () =>
      p.locator("#ink").evaluate((canvas) => {
        // Four centered 8 x 8 step discs on a 14-unit pitch, read through their middle row.
        const data = canvas.getContext("2d").getImageData(0, 756, 480, 1).data;
        return Array.from({ length: 4 }, (_, i) => 55 + 14 * i).every(
          (x) =>
            data[x * 12] < 128 &&
            data[(x + 7) * 12] < 128 &&
            data[(x + 8) * 12] > 128,
        );
      });
    await choose(p, "Dad");
    await p.keyboard.down("t");
    await onScreen("Talking");
    assert.equal(await hasSegments(), true); // Talking counts down in four steps too.
    assert.match(
      await p.locator("#spokenScreen").textContent(),
      /^Talking to Dad( · step \d of 4)?$/,
    );
    await p.waitForTimeout(4700);
    await p.keyboard.up("t");
    await onScreen("Waiting for signal");
    assert.equal(await hasSegments(), false);
    const initial = (await snapshot()).activity;
    assert.equal(initial.done, 0);
    const bytes = (
      await (await p.request.get(url + "/audio/" + initial.id)).body()
    ).length;
    assert.equal(initial.total, bytes);
    assert.ok(bytes > 120000);
    await p.selectOption("#coverage", "good");
    await onTransfer();
    assert.equal(await hasSegments(), true);
    assert.match(await p.locator("#spokenScreen").textContent(), /to Dad$/);
    const a = (await snapshot()).activity,
      started = performance.now();
    await p.waitForTimeout(2200);
    const b = (await snapshot()).activity;
    const rate = ((b.done - a.done) * 8) / (performance.now() - started);
    assert.ok(
      rate > 54 && rate < 75,
      "Measured " + rate + " kb/s under the 64 kb/s profile",
    );
    assert.ok(
      (await p.locator("#transferDetail").textContent()).includes(
        bytes.toLocaleString("en-US"),
      ),
    );
    const path = require("node:path");
    const dir = env("TEST_OUTPUT");
    if (dir) {
      require("node:fs").mkdirSync(dir, { recursive: true });
      await p.locator(".grownups summary").click();
      await p.evaluate(() => window.scrollTo(0, 0));
      await p.screenshot({ path: path.join(dir, "upload.png") });
      await p.locator(".grownups summary").click();
    }
    await p.selectOption("#coverage", "lost");
    await onScreen("Waiting for signal");
    const pause = (await snapshot()).activity;
    await p.waitForTimeout(1100);
    assert.equal((await snapshot()).activity.done, pause.done);
    assert.ok(pause.done > 0 && pause.done < bytes);
    await p.selectOption("#bandwidth", "1000");
    await p.selectOption("#coverage", "weak");
    await onTransfer();
    const resumed = (await snapshot()).activity;
    assert.equal(resumed.kbps, 64);
    assert.ok(resumed.done >= pause.done);
    await p.selectOption("#coverage", "good");
    await p.waitForFunction(
      async () =>
        (await (await fetch("/api/state")).json()).notes.some(
          (n) => n.state === "delivered",
        ),
      null,
      { timeout: 90000 },
    );
    assert.equal(
      (await snapshot()).notes.filter((n) => n.dir === "out").length,
      1,
    );
    // A question addressed to a parent stays with the explicitly chosen parent.
    await p.locator("#coverage").blur();
    await choose(p, "Mom");
    await p.fill("#script", "Why does the moon shine?");
    await p.locator("#script").blur();
    await p.keyboard.down("t");
    await onScreen("Talking to Mom");
    await p.waitForTimeout(450);
    await p.keyboard.up("t");
    await p.waitForFunction(async () =>
      (await (await fetch("/api/state")).json()).notes.some(
        (n) =>
          n.dir === "out" &&
          n.who === "Mom" &&
          n.body === "Why does the moon shine?" &&
          n.state === "delivered",
      ),
    );
    const notes = (await snapshot()).notes;
    assert.equal(notes.length, 2);
    assert.ok(
      notes.every((n) => n.dir === "out" && ["Mom", "Dad"].includes(n.who)),
    );
    assert.deepEqual(errors, []);
    console.log(
      JSON.stringify({
        bytes,
        measuredKbps: Math.round(rate),
        pausedAt: pause.done,
        resumedAt: resumed.done,
      }),
    );
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
