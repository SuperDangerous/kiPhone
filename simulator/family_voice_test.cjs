// Exercise the child's B31 keys and the parent-side player on a fresh local relay.
const assert = require("node:assert/strict");
const {chromium} = require("playwright");
const {choose,record,openMenu,highlight,step} = require("./test_keys.cjs");
const env = require("./env.cjs");
const url=env("TEST_URL"), fixture=env("TEST_WAV");
if (!url || !fixture) throw Error("Set the isolated relay URL and microphone fixture.");
(async()=>{
 const browser=await chromium.launch({executablePath:env("CHROMIUM"),args:["--use-fake-device-for-media-stream","--use-fake-ui-for-media-stream","--use-file-for-fake-audio-capture="+fixture]});
 try {
  const page=await browser.newPage({permissions:["microphone"],reducedMotion:"reduce"});
  const state=async()=>(await page.request.get(url+"/api/state")).json();
  assert.equal((await state()).transport,"local");assert.equal((await state()).notes.length,0);
  await page.goto(url);
  await page.waitForFunction(()=>state?.link==="LTE connected");
  await choose(page,"Mom"); await record(page,1400);
  await page.locator(".grownups summary").click(); await page.selectOption("#parentWho","Mom");
  const player=page.locator("#parentAudio");await player.waitFor();
  assert.equal(await player.evaluate(el=>el.controls),true);
  let note=(await state()).notes.find(n=>n.who==="Mom"&&n.dir==="out");
  assert.equal(note.state,"delivered");assert.ok(note.audio);
  assert.ok((await (await page.request.get(url+await player.getAttribute("src"))).body()).length>16000);
  await player.evaluate(async el=>{await el.play();el.pause()});
  await page.locator("#parentWho").blur();await choose(page,"Dad");
  const reply=async()=>{
   await page.click("#parentMic");await page.waitForFunction(()=>document.querySelector("#parentMic").textContent==="Finish voice reply");
   await page.waitForTimeout(1300);await page.click("#parentMic");await page.waitForFunction(()=>state.unread>0);
   await step(page,"Enter");
   assert.equal((await state()).unread,1,"Dad home leaves Mom's reply unheard");
   await openMenu(page);await highlight(page,"Messages");await step(page,"Enter");
   await page.waitForFunction(()=>document.querySelector("#spokenScreen").textContent.startsWith("Messages. Mom"));
   await step(page,"Enter");await highlight(page,"Listen");await step(page,"Enter");
   await page.waitForFunction(()=>state.replyTo==="Mom"&&state.mode==="Ready");
  };
  await reply();assert.equal((await state()).target,"Dad");
  await openMenu(page);await highlight(page,"Back");await step(page,"Enter");
  await page.waitForFunction(()=>!state.replyTo);
  assert.equal((await state()).target,"Dad");
  await reply();await page.keyboard.down("t");
  await page.waitForFunction(()=>document.querySelector("#spokenScreen").textContent.startsWith("Talking to Mom"));
  await page.waitForTimeout(500);await page.keyboard.up("t");
  await page.waitForFunction(()=>state.notes.filter(n=>n.who==="Mom"&&n.dir==="out"&&n.state==="delivered").length===2);
  const final=await state();
  assert.equal(final.replyTo,"");assert.equal(final.target,"Dad");
  assert.equal(final.notes.filter(n=>n.who==="Dad"&&n.dir==="out").length,0);
  console.log("Family voice, parent playback, addressed reply, Back and return to Dad passed.");
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
