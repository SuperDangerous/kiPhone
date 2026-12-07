const { openMenu, choose, record } = require("./test_keys.cjs");
// Isolated kiPhone and real SQLite. Drop a send, restart the relay, and lose its acknowledgement.
const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const { spawn } = require("node:child_process");
const { once } = require("node:events");
const { mkdtempSync } = require("node:fs");
const { tmpdir } = require("node:os");
const path = require("node:path");
const { setTimeout: delay } = require("node:timers/promises");
const env = require("./env.cjs");
const port = Number(env("TEST_PORT") || 18784);
const root = mkdtempSync(path.join(tmpdir(), "pocket-recovery-"));
const url = "http://127.0.0.1:" + port;
const wav = env("TEST_WAV");
assert.ok(wav, "Set KIPHONE_TEST_WAV to a speech fixture");
let relay, browser;
async function start() {
  relay = spawn(
    "python3",
    [path.join(__dirname, "server.py"), "--port", String(port)],
    {
      env: { ...process.env, KIPHONE_DATA: root, KIPHONE_TRANSPORT: "local" },
      stdio: "ignore",
    },
  );
  for (let i = 0; i < 100; i++) {
    assert.equal(relay.exitCode, null);
    if (
      await fetch(url + "/api/health")
        .then((r) => r.ok)
        .catch(() => false)
    )
      return;
    await delay(100);
  }
  throw Error("Test relay did not start");
}
async function stop() {
  if (!relay || relay.exitCode !== null || relay.signalCode) return;
  const exited = once(relay, "exit");
  relay.kill();
  await exited;
}
(async () => {
  assert.equal(
    await fetch(url + "/api/health")
      .then(() => true)
      .catch(() => false),
    false,
    "Use a free test port",
  );
  await start();
  browser = await chromium.launch({
    executablePath:
      env("CHROMIUM"),
    args: [
      "--use-fake-device-for-media-stream",
      "--use-fake-ui-for-media-stream",
      "--use-file-for-fake-audio-capture=" + wav,
    ],
  });
  const p = await browser.newPage({ permissions: ["microphone"] });
  const errors = [];
  p.on("pageerror", (e) => errors.push(e.message));
  await p.goto(url);
  await p.locator(".grownups summary").click();
  await p.selectOption("#coverage", "sim");
  await p.locator("#coverage").blur();
  await choose(p, "Mom");
  await p.keyboard.down("t");
  await p.waitForFunction(() =>
    document.querySelector("#spokenScreen").textContent.includes("Talking"),
  );
  await delay(700);
  let failure = "before";
  await p.route("**/api/action", async (route) => {
    if (route.request().postDataJSON().action !== "talk-up")
      return route.continue();
    if (failure === "after") await route.fetch();
    return route.abort("failed");
  });
  await p.keyboard.up("t");
  await p.waitForFunction(() =>
    document.querySelector("#spokenScreen").textContent.includes("Not sent yet"),
  );
  const draft = await p.evaluate(() =>
    JSON.parse(sessionStorage.getItem("pocket-upload")),
  );
  assert.equal(draft.who, "Mom");
  assert.ok(draft.wav.length > 1000);
  await stop();
  await start();
  await p.reload();
  await p.waitForFunction(() =>
    document.querySelector("#spokenScreen").textContent.includes("Not sent yet"),
  );
  failure = "after";
  await choose(p, "Try sending again");
  await p.waitForFunction(() => !sessionStorage.getItem("pocket-upload"));
  const snapshot = await (await fetch(url + "/api/state")).json();
  assert.deepEqual(
    snapshot.notes.map((n) => [n.id, n.who, n.state, n.audio]),
    [[draft.token, "Mom", "queued", 1]],
  );
  const recovered = await (
    await fetch(url + "/audio/" + draft.token)
  ).arrayBuffer();
  assert.deepEqual(Buffer.from(recovered), Buffer.from(draft.wav, "base64"));
  const replay = await fetch(url + "/api/action", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ...draft, action: "talk-up", recovery: true }),
  });
  assert.equal((await replay.json()).notes.length, 1);
  await p.unroute("**/api/action");
  // The browser refuses permission; a child can immediately type instead.
  await p.evaluate(() => {
    navigator.mediaDevices.getUserMedia = async () => {
      throw new DOMException("Denied", "NotAllowedError");
    };
  });
  await p.keyboard.down("t");
  await p.locator(".grownups[open] #script").waitFor();
  await p.keyboard.up("t");
  assert.equal(
    await p.locator("#script").evaluate((el) => el === document.activeElement),
    true,
  );
  assert.equal((await (await fetch(url + "/api/state")).json()).mode, "Ready");
  assert.deepEqual(errors, []);
  console.log(
    "Recovered original audio and recipient once after restart and lost acknowledgement. Mic-denied typing fallback passed.",
  );
})()
  .catch((e) => {
    console.error(e);
    process.exitCode = 1;
  })
  .finally(async () => {
    await browser?.close();
    await stop();
  });
