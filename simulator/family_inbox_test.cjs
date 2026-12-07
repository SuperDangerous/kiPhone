const {chromium}=require("playwright");
const {readFileSync}=require("fs");
const assert=require("node:assert/strict");
(async()=>{
  const url=env("TEST_GATEWAY"),keyPath=env("TEST_KEYS"),wav=env("TEST_WAV");
  if(!url?.startsWith("https://localhost:")||!(keyPath && require("node:path").isAbsolute(keyPath))||!wav)throw Error("Use isolated loopback test fixtures.");
const env = require("./env.cjs");
  const keys=JSON.parse(readFileSync(keyPath));
  const browser=await chromium.launch({executablePath:env("CHROMIUM"),
    args:["--use-fake-device-for-media-stream","--use-fake-ui-for-media-stream","--use-file-for-fake-audio-capture="+wav]});
  try{
    const context=await browser.newContext({ignoreHTTPSErrors:true,permissions:["microphone"]});
    const parent=await context.newPage();
    await parent.goto(url+"/family");
    await parent.fill("#key",keys.Mom);await parent.getByText("Open inbox",{exact:true}).click();
    await parent.waitForSelector("#title:text-is('Mom’s inbox')");
    await parent.click("#record");await parent.waitForSelector("#record:text-is('Finish and send')");
    await parent.waitForTimeout(1400);await parent.click("#record");
    await parent.waitForSelector("#status:text-is('Your reply is in the handset inbox.')");
    await parent.getByText("Listen",{exact:true}).click();await parent.waitForSelector("audio");
    await parent.waitForFunction(()=>[...document.querySelectorAll("audio")].some(a=>a.currentTime>0));
    const inbox=await context.request.get(url+"/v1/inbox",{headers:{Authorization:"Bearer "+keys.handset}});
    assert.equal(inbox.headers()["x-sender"],"1");assert.equal((await inbox.body()).toString("ascii",0,4),"RIFF");
    const dad=await context.request.get(url+"/v1/family",{headers:{Authorization:"Bearer "+keys.Dad}});
    assert.deepEqual(await dad.json(),[]);
    console.log("Parent signs in, records, uploads and plays original audio. Handset receives Mom. Dad’s inbox remains private.");
  }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
