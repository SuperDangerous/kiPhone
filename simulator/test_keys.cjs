// Drive the four B31 switches through real keyboard events.
async function step(page, key) {
  await page.keyboard.press(key);
  await page.evaluate(() => navQueue);
}
async function openMenu(page) {
  await step(page, "ArrowDown");
}
async function highlight(page, label) {
  const visited = [];
  for (let i = 0; i < 7; i++) {
    const selection = await page.locator("#spokenScreen").textContent();
    visited.push(selection);
    if (selection === label || selection.endsWith(". " + label)) return;
    await step(page, "ArrowDown");
  }
  throw new Error("Could not find " + label + " while browsing " + visited.join(" → "));
}
async function choose(page, label) {
  await openMenu(page);
  await highlight(page, label);
  await step(page, "Enter");
  await page.waitForFunction(() => document.body.dataset.menu === "closed");
}
async function record(page, ms = 500) {
  await page.keyboard.down("t");
  await page.waitForFunction(() =>
    document.querySelector("#spokenScreen").textContent.startsWith("Recording"),
  );
  await page.waitForTimeout(ms);
  await page.keyboard.up("t");
}
module.exports = { step, openMenu, highlight, choose, record };
