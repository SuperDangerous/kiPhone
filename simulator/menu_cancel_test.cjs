// Check cancel from every kind of menu without sending, deleting, playing or rerouting a note.
const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const { openMenu, choose, highlight } = require("./test_keys.cjs");
const env = require("./env.cjs");
const url = env("TEST_URL");
if (!url) throw Error("Use an isolated relay.");
(async () => {
  const browser = await chromium.launch({
    executablePath:
      env("CHROMIUM"),
  });
  try {
    const p = await browser.newPage({ reducedMotion: "reduce" });
    const errors = [],
      actions = [];
    p.on("pageerror", (e) => errors.push(e.message));
    const snapshot = async () =>
      (await p.request.get(url + "/api/state")).json();
    assert.equal((await snapshot()).transport, "local");
    const notes = Array.from({ length: 14 }, (_, i) => ({
      id: "in-" + i,
      dir: "in",
      who: "Dad",
      state: "delivered",
      heard: 1,
      body: "Recording " + i + " " + "Words for the handset. ".repeat(12),
    }));
    notes.push({
      id: "saved",
      dir: "out",
      who: "Mom",
      state: "failed",
      body: "See you at home.",
    });
    await p.route("**/api/state", async (route) => {
      const response = await route.fetch();
      await route.fulfill({
        response,
        json: { ...(await response.json()), notes },
      });
    });
    await p.goto(url);
    await p.waitForFunction(() =>
      document.querySelector("#spokenScreen").textContent.includes("Ready"),
    );
    await choose(p, "Ask");
    await p.waitForFunction(() => state.notes.length === 15);
    p.on("request", (req) => {
      if (req.method() === "POST") actions.push(req.postDataJSON()?.action);
    });
    const label = () => p.locator("#spokenScreen").textContent();
    async function select(text) {
      await highlight(p, text);
      await p.keyboard.press("Enter");
    }
    async function cancel() {
      await highlight(p, "Back");
      // The ink at the Back position must actually depict the highlighted arrow.
      const pixels = await p.locator("#ink").evaluate((c) => {
        const data = c.getContext("2d").getImageData(39, 702, 48, 48).data;
        return Array.from({ length: 16 }, (_, y) => {
          let row = 0;
          for (let x = 0; x < 16; x++)
            row = (row << 1) | Number(data[4 * (48 * 3 * y + 3 * x)] > 128);
          return row;
        });
      });
      assert.deepEqual(
        pixels,
        [
          0, 0, 0x300, 0x700, 0xe00, 0x1c00, 0x3ffc, 0x7ffe, 0x3ffe, 0x1c06,
          0xe06, 0x706, 0x306, 6, 0, 0,
        ],
      );
      await p.keyboard.press("Enter");
      assert.equal(await label(), "Ask. Ready");
      assert.equal((await snapshot()).target, "Ask");
    }
    await p.keyboard.down("ArrowDown");
    await p.waitForFunction(() => document.querySelector("#spokenScreen").textContent === "Mom");
    await p.keyboard.down("ArrowDown"); // OS repeat while held
    await p.keyboard.up("ArrowDown");
    assert.equal(await label(), "Mom");
    await p.keyboard.press("ArrowUp");
    assert.equal(await label(), "Ask");
    await p.keyboard.press("t");
    assert.equal(await label(), "Ask. Ready");
    await p.keyboard.down("ArrowUp");
    await p.keyboard.down("ArrowDown");
    await p.keyboard.up("ArrowDown");
    await p.keyboard.up("ArrowUp");
    assert.equal(await label(), "Ask. Ready");
    await openMenu(p);
    await highlight(p, "Dad");
    await cancel();
    await openMenu(p);
    await select("Messages");
    await select("More");
    assert.match(await label(), /Recording 4/);
    await cancel();
    await openMenu(p);
    await select("Messages");
    await p.keyboard.press("Enter");
    await select("More text");
    await cancel();
    await openMenu(p);
    await select("Sent");
    await p.keyboard.press("Enter");
    await highlight(p, "Retry");
    await cancel();
    notes.splice(0, notes.length);
    await p.waitForFunction(() => state.notes.length === 0);
    await openMenu(p);
    await select("Messages");
    assert.equal(await label(), "Messages. Back");
    notes.unshift({
      id: "new",
      dir: "in",
      who: "Mom",
      heard: 1,
      state: "delivered",
      body: "New arrival",
    });
    await p.waitForFunction(() => state.notes.length === 1);
    assert.equal(await label(), "Messages. Back");
    await cancel();
    await p.evaluate(() =>
      sessionStorage.setItem(
        "pocket-upload",
        JSON.stringify({ token: "fixture", who: "Mom", text: "Keep my draft" }),
      ),
    );
    await p.reload();
    await p.waitForFunction(() =>
      document
        .querySelector("#spokenScreen")
        .textContent.startsWith("Not sent yet"),
    );
    await openMenu(p);
    await highlight(p, "Delete recording");
    await highlight(p, "Back");
    await p.keyboard.press("Enter");
    assert.equal(await p.locator("body").getAttribute("data-menu"), "closed");
    assert.equal((await snapshot()).target, "Ask");
    assert.equal(
      await p.evaluate(
        () => JSON.parse(sessionStorage.getItem("pocket-upload")).text,
      ),
      "Keep my draft",
    );
    assert.deepEqual(actions, []);
    assert.deepEqual(errors, []);
    console.log(
      "Back arrow pixels, Ask cancellation, both mailboxes, pagination, arriving mail and draft retention passed.",
    );
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
