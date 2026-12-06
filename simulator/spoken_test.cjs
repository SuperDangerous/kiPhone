const { openMenu, choose, record } = require("./test_keys.cjs");
// Check the real Whisper, Codex and Mac speech path using a synthetic browser microphone.
const { chromium } = require("playwright");
const fs = require("node:fs");
const path = require("node:path");
const assert = require("node:assert/strict");
const url = process.env.POCKET_TEST_URL;
const wav = process.env.POCKET_TEST_WAV;
const output = process.env.POCKET_TEST_OUTPUT;
if (!url || !wav || !output)
  throw Error(
    "Set POCKET_TEST_URL, POCKET_TEST_WAV and POCKET_TEST_OUTPUT. The WAV must ask why the sky looks blue.",
  );
fs.mkdirSync(output, { recursive: true });
(async () => {
  const browser = await chromium.launch({
    executablePath:
      process.env.POCKET_CHROMIUM,
    args: [
      "--use-fake-device-for-media-stream",
      "--use-fake-ui-for-media-stream",
      "--use-file-for-fake-audio-capture=" + wav,
    ],
  });
  try {
    const page = await browser.newPage({
      viewport: { width: 1280, height: 820 },
      permissions: ["microphone"],
    });
    const errors = [];
    page.on("pageerror", (e) => errors.push(e.message));
    await page.goto(url);
    const health = await (await page.request.get(url + "/api/health")).json();
    assert.equal(health.transport, "local");
    assert.ok(health.ai && health.transcription && health.speech);
    const snapshot = async () =>
      (await page.request.get(url + "/api/state")).json();
    const until = async (predicate) => {
      const deadline = Date.now() + 120000;
      do {
        const state = await snapshot();
        if (predicate(state)) return state;
        const failed = state.notes.find((n) => n.state === "failed");
        if (failed) throw Error(failed.reason);
        await page.waitForTimeout(300);
      } while (Date.now() < deadline);
      throw Error("Timed out waiting for the radio");
    };
    assert.equal(
      (await snapshot()).notes.length,
      0,
      "Use an empty test appliance.",
    );
    await page.waitForFunction(() =>
      document.querySelector("#spokenScreen").textContent.includes("Ready"),
    );
    await page.locator('[data-pose="right"]').click();
    assert.ok(await page.locator('[data-view="right"]').isVisible());
    await page.locator('[data-pose="left"]').click();
    await page.keyboard.down("t");
    await until((s) => s.mode === "Recording");
    await page.evaluate(() => window.dispatchEvent(new Event("blur")));
    await page.keyboard.up("t");
    await until((s) => s.mode === "Ready");
    assert.equal((await snapshot()).notes.length, 0, "Losing focus cancels the recording");
    await choose(page, "Ask");
    await page.screenshot({ path: path.join(output, "ask_worker-home.png") });
    await record(page, 3300);
    // A question on the Ask channel receives a spoken reply.
    await until((s) =>
      s.notes.some((n) => n.dir === "in" && n.who === "Ask" && n.heard),
    );
    const notes = (await snapshot()).notes;
    const question = notes.find((n) => n.dir === "out");
    const answer = notes.find((n) => n.dir === "in");
    assert.match(question.body, /sky.*blue/i);
    assert.equal(question.who, "Ask");
    assert.match(answer.body, /light|sun|scatter/i);
    assert.equal(answer.audio, 1);
    const bytes = await (
      await page.request.get(url + "/audio/" + answer.id)
    ).body();
    assert.equal(bytes.toString("ascii", 0, 4), "RIFF");
    assert.ok(bytes.length > 32000);
    await page.keyboard.press("Enter");
    await until((s) => s.mode === "Playing");
    await page.keyboard.press("Enter");
    await until((s) => s.mode === "Ready");
    await choose(page, "Ask");
    await page.screenshot({
      path: path.join(output, "spoken-answer.png"),
      fullPage: true,
    });
    await page.setViewportSize({ width: 390, height: 844 });
    await page.screenshot({
      path: path.join(output, "phone-answer.png"),
      fullPage: true,
    });
    assert.equal(
      await page.evaluate(
        () => document.documentElement.scrollWidth > innerWidth,
      ),
      false,
    );
    assert.deepEqual(errors, []);
    console.log(
      JSON.stringify({
        transcript: question.body,
        answer: answer.body,
        heard: !!answer.heard,
        replyWavBytes: bytes.length,
        errors,
      }),
    );
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
