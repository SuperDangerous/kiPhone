/* Exercise the built static site from a project subpath with all cross-origin
   requests blocked, using pointer controls, real keyboard events and a fake mic. */
const assert = require("node:assert/strict");
const { chromium } = require("playwright");
const http = require("node:http");
const fs = require("node:fs/promises");
const path = require("node:path");
const env = require("./env.cjs");
const prefix = "/site/";
const root = path.resolve(__dirname, "../site");
const contentTypes = {".html":"text/html", ".js":"text/javascript", ".css":"text/css", ".png":"image/png", ".webp":"image/webp", ".woff2":"font/woff2"};
const server = http.createServer(async (req, res) => {
  const pathname = new URL(req.url, "http://localhost").pathname;
  const rel = pathname.slice(prefix.length);
  const file = path.resolve(root, !rel || rel.endsWith("/") ? rel + "index.html" : rel);
  if (req.method !== "GET" || !pathname.startsWith(prefix) || !file.startsWith(root + path.sep)) {
    res.writeHead(404).end(); return;
  }
  try {
    const data = await fs.readFile(file);
    res.writeHead(200, {"Content-Type":contentTypes[path.extname(file)] || "application/octet-stream"}).end(data);
  } catch { res.writeHead(404).end(); }
});
(async () => {
  let browser;
  try {
    await new Promise((resolve,reject) => {
      server.once("error",reject);
      server.listen(Number(env("TEST_PORT") || 0),"127.0.0.1",resolve);
    });
    const url = "http://127.0.0.1:" + server.address().port;
    browser=await chromium.launch({executablePath:env("CHROMIUM"),
      args:["--use-fake-device-for-media-stream","--use-fake-ui-for-media-stream"]});
    for(const viewport of [{width:1280,height:800},{width:375,height:812}]) {
      const ctx=await browser.newContext({viewport,permissions:["microphone"],reducedMotion:"reduce"});
      const p=await ctx.newPage(), requests=[], errors=[];
      p.on("pageerror",e=>errors.push(e.message));
      await p.route("**/*",route=>{
        const request=route.request(), u=new URL(request.url());
        if (u.protocol==="blob:") return route.continue();
        if (u.origin!==url || !u.pathname.startsWith("/site/") || request.method()!=="GET") {
          requests.push(request.url());return route.abort();
        }
        return route.continue();
      });
      await p.addInitScript(() => {
        window.hapticLog = [];
        Object.defineProperty(navigator, "vibrate", {value: ms => { window.hapticLog.push(ms); return true; }});
      });
      await p.goto(url+"/site/simulator/");
      const status=p.locator("#spokenScreen");
      // Phones get the big touch keys; the drawn side keys are for wider screens.
      const hit=k=>viewport.width<=860 ? p.locator(`.pad [data-key=${k}]`) : p.locator(`#${k}Hit`);
      await status.getByText("Ask. Ready",{exact:true}).waitFor();
      const clipped=await p.evaluate(()=>document.documentElement.scrollWidth>innerWidth);
      assert.equal(clipped,false);
      await p.keyboard.down("t"); await p.waitForTimeout(500);
      await status.getByText("Talking to Ask",{exact:true}).waitFor();
      await p.keyboard.up("t");
      await p.waitForFunction(()=>state.notes.some(n=>n.dir==="in"&&n.who==="Ask"));
      await p.waitForFunction(()=>state.mode==="Ready",{},{timeout:20000});
      assert.equal(await p.locator("#caption").textContent(),"Air scatters blue sunlight across the sky.");
      assert.deepEqual(await p.evaluate(() => window.hapticLog), []); // An Ask answer stays silent.
      // Activate the physical CAD keys with the pointer.
      await hit("down").click(); await status.getByText("Mom. Ready",{exact:true}).waitFor();
      await hit("select").click(); await status.getByText("Mom. Ready",{exact:true}).waitFor();
      await p.locator("summary").click();
      await p.locator("#microphone").check();
      await hit("talk").scrollIntoViewIfNeeded();
      const talk=await hit("talk").boundingBox();
      await p.mouse.move(talk.x+talk.width/2,talk.y+talk.height/2);
      await p.mouse.down(); await status.getByText("Talking to Mom",{exact:true}).waitFor();
      await p.waitForTimeout(520); await p.mouse.up();
      await p.waitForFunction(()=>state.notes.some(n=>n.dir==="in"&&n.who==="Mom"));
      assert.ok(await p.evaluate(()=>state.notes.some(n=>n.audioURL?.startsWith("blob:"))));
      await hit("select").click(); await p.waitForFunction(()=>state.replyTo==="Mom",{},{timeout:20000});
      // Stepping away and back around the ring of cards leaves the reply.
      await p.keyboard.press("ArrowUp"); await p.keyboard.press("ArrowDown");
      await p.waitForFunction(()=>!state.replyTo&&!radio3d.menu());
      assert.equal(await p.evaluate(()=>state.target),"Mom");
      assert.deepEqual(await p.evaluate(() => window.hapticLog.filter(ms => ms > 0)), [150]);
      await p.keyboard.press("ArrowUp"); // From Mom to Ask.
      await p.keyboard.press("ArrowUp"); // Around the ring to Tools.
      await status.getByText("Tools", {exact:true}).waitFor();
      await p.keyboard.press("t"); // Nobody to talk to on Tools.
      assert.equal(await p.evaluate(()=>state.mode),"Ready");
      await p.keyboard.press("Enter");
      await status.getByText(/Tools.*Where am I\?.*GPS off/).waitFor();
      await p.keyboard.press("Enter");
      await status.getByText(/Stop looking.*Finding satellites/).waitFor();
      await p.keyboard.press("Enter");
      await status.getByText(/Where am I\?.*GPS off/).waitFor();
      await p.keyboard.press("Enter");
      await status.getByText(/3D fix.*48.85837.*2.29448/).waitFor();
      await p.keyboard.press("t"); // Talk always goes home.
      await p.waitForFunction(()=>!radio3d.menu());
      await status.getByText("Tools", {exact:true}).waitFor();
      await p.keyboard.press("ArrowUp"); // Messages: every message, as faces.
      await status.getByText(/^Messages/).waitFor();
      await p.keyboard.press("Enter");
      await status.getByText(/^Messages\. Mom/).waitFor();
      await p.keyboard.press("Enter"); // Plays on Mom's card.
      await p.waitForFunction(()=>!radio3d.menu()&&state.target==="Mom");
      // Small screens get large touch keys under the handset; they drive the same handset.
      if(viewport.width<600) {
        assert.ok(await p.locator(".pad").isVisible());
        const before=await status.textContent();
        await p.locator('.pad [data-key="down"]').click();
        await p.waitForFunction(b=>document.querySelector("#spokenScreen").textContent!==b,before);
      } else assert.equal(await p.locator(".pad").isVisible(),false);
      assert.deepEqual(errors,[]); assert.deepEqual(requests,[]);
      if(env("TEST_OUTPUT")) await p.screenshot({path:path.join(env("TEST_OUTPUT"),"demo-"+viewport.width+".png"),fullPage:true});
      await ctx.close();
    }
    console.log("Passed desktop and mobile static demo, keyboard and CAD keys, microphone playback data, scripted replies, cancellation and offline request boundary.");
  } finally {
    if (browser) await browser.close();
    server.closeAllConnections();
    if (server.listening) await new Promise(resolve => server.close(resolve));
  }
})().catch(err=>{console.error(err);process.exitCode=1;});
