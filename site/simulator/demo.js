/* A tab-local transport for the public handset. The screen renderer is shared
   with the native relay; the voices and delivery times here are examples. */
const statusLine = document.getElementById("caption");
const question = document.getElementById("question");
const micOption = document.getElementById("microphone");
const frames = new Map();
const questions = {
  sky: ["Why is the sky blue?", "Air scatters blue sunlight across the sky."],
  moon: ["Why does the Moon shine?", "The Moon reflects light from the Sun."],
  echo: ["What makes an echo?", "Sound can bounce off a wall and travel back to you."]
};
const family = {
  Mom: ["I’m at the park.", "Have fun! I’ll see you at home."],
  Dad: ["I’m on my way home.", "Thanks for letting me know!"]
};
let state = null;
const upload = null, uploading = false; // The public demo keeps messages in this tab.
let activity = null, capture = null, playback = null, transfer = null;
let sequence = 0;
const held = new Set();
const tell = message => { statusLine.textContent = message; };
const handsetActivity = () => activity;
window.focusPaper = () => {};
const wait = ms => new Promise(resolve => setTimeout(resolve, ms));
function redraw() {
  updateInboxHaptics(state, state.mode === "Ready" && !capture && !playback && !held.has("talk"));
  const who = state.replyTo || state.target;
  const unread = state.notes.filter(n => n.dir === "in" && !n.heard);
  // The card says in words how many wait from this person: one, or more than one.
  const waiting = unread.filter(n => n.who === who).length;
  const variant = state.replyTo ? "reply" : waiting > 1 ? "unheard-2" : waiting ? "unheard" : unread.length ? "envelope" : "home";
  state.paper = frames.get(who.toLowerCase() + "-" + variant);
  radio3d.screen();
}
async function loadFrame(tag) {
  const image = new Image();
  image.src = "frames/" + tag + ".png";
  await image.decode();
  const scratch = document.createElement("canvas");
  scratch.width = image.naturalWidth;
  scratch.height = image.naturalHeight;
  const ctx = scratch.getContext("2d");
  ctx.drawImage(image, 0, 0);
  const rgba = ctx.getImageData(0, 0, scratch.width, scratch.height).data;
  const arr = new Uint8Array(rgba.length / 32);
  for (let i = 0; i < rgba.length / 4; i++) {
    if (rgba[i * 4] < 128) arr[i >> 3] |= 128 >> (i % 8);
  }
  let raw = "";
  for (let p = 0; p < arr.length; p += 8192) raw += String.fromCharCode(...arr.subarray(p,p+8192));
  frames.set(tag, btoa(raw));
}
async function api(action, data = {}) {
  if (action === "back-home") state.replyTo = "";
  if (action === "target") {
    state.replyTo = "";
    state.target = data.who;
    tell(state.target === "Ask" ? "Hold Talk and ask your question." : "Hold Talk to send a voice note.");
  }
  if (action === "listen") play(state.notes.find(n => n.id === data.id));
  redraw();
}
function stopPlayback(finished = false) {
  const op = playback;
  if (!op) return;
  playback = null;
  clearTimeout(op.timer);
  op.audio?.pause();
  window.speechSynthesis?.cancel();
  if (finished && op.note.dir === "in") {
    op.note.heard = true;
    if (op.note.who !== "Ask") state.replyTo = op.note.who;
  }
  state.mode = "Ready";
  activity = null;
  redraw();
}
function play(note) {
  if (!note) { tell(state.target === "Ask" ? "Nothing to play yet. Hold Talk to ask a question." : "Nothing to play yet. Hold Talk to send a note first."); return; }
  stopPlayback();
  const op = {note}; playback = op;
  if (note.dir === "in") note.heard = true; // "New message" goes as soon as it plays.
  const done = () => { if (op === playback) stopPlayback(true); };
  state.mode = "Playing";
  const length = note.audioURL ? 0 : Math.max(2200, note.body.length * 52);
  activity = {title:"Playing", caption:(note.dir === "in" ? "from " : "to ") + note.who, portrait:note.who, picture:"Speaker", since:performance.now(), length:length || 10000};
  tell(note.body);
  redraw();
  if (note.audioURL) {
    op.audio = new Audio(note.audioURL);
    op.audio.onloadedmetadata = () => { if (op === playback && isFinite(op.audio.duration)) { activity.length = op.audio.duration * 1000; activity.since = performance.now() - op.audio.currentTime * 1000; redraw(); } };
    op.audio.onended = done;
    op.audio.onerror = () => { tell("That message would not play."); stopPlayback(); };
    op.audio.play().catch(() => { if (op === playback) { stopPlayback(); tell("Press Select to try again."); } });
    return;
  }
  // Request only a voice installed on this device. Captions work without speech.
  const voice = window.speechSynthesis?.getVoices().find(v => v.localService && v.lang.startsWith("en"));
  if (voice) {
    const line = new SpeechSynthesisUtterance(note.body);
    line.voice = voice; line.lang = voice.lang;
    line.onend = done; line.onerror = done;
    window.speechSynthesis.speak(line);
  }
  op.timer = setTimeout(done, voice ? 10000 : Math.max(2200, note.body.length * 52));
}
function note(dir, who, body, audioURL) {
  const item = {id:String(++sequence), dir, who, body, audioURL, state:"delivered", heard:false, localPlayback:dir === "out"};
  state.notes.unshift(item);
  if (state.notes.length > 64) {
    const oldest = state.notes.pop();
    if (oldest.audioURL) URL.revokeObjectURL(oldest.audioURL);
  }
  return item;
}
async function deliver(op, audio) {
  const who = op.who;
  const body = audio ? "My voice note" : op.question || family[who][0];
  const bytes = Math.max(1000, audio?.size || Math.round(op.duration * 2));
  const txn = {bytes, done:0}; transfer = txn;
  const start = performance.now();
  state.mode = "Ready"; state.replyTo = "";
  // Straight from talking to sending: no home frame in between costs a refresh.
  activity = {title:"Sending", caption:"to " + who, portrait:who, transfer:true, done:0, total:bytes};
  redraw();
  do {
    await wait(100);
    if (transfer !== txn) return;
    txn.done = Math.min(bytes, Math.round((performance.now()-start) * bytes / Math.max(2400, bytes / 8)));
    activity = {title:"Sending", caption:"to " + who, portrait:who, transfer:true, done:txn.done, total:bytes};
    tell("Sending to " + who + "…");
    redraw();
  } while (txn.done < bytes);
  await wait(650); // Let the last ring land before the tick.
  if (transfer !== txn) return;
  note("out", who, body, audio ? URL.createObjectURL(audio) : null);
  activity = {title:who === "Ask" ? "Thinking" : "Delivered", caption:who === "Ask" ? "about your question" : "to " + who, portrait:who, picture:who === "Ask" ? "Wait" : "Check"};
  tell(who === "Ask" ? body : "Sent! A reply is on its way.");
  redraw();
  // Hold the tick (or Ask's hourglass) long enough to see on paper.
  await wait(2500);
  if (transfer !== txn) return;
  transfer = null; activity = null;
  // Ask's answer follows the hourglass directly; family go home and wait.
  if (who !== "Ask" || state.target !== "Ask" || radio3d.menu()) redraw();
  // Family take a moment to answer. Ask is still thinking, so it answers sooner.
  if (who !== "Ask") await wait(5000 + Math.random() * 3000);
  if (!state) return;
  const incoming = note("in", who, who === "Ask" ? op.answer : family[who][1]);
  if (who === "Ask" && state.target === "Ask" && !radio3d.menu()) play(incoming);
  else { tell(who + " replied. " + (state.target === who && !radio3d.away() && !radio3d.menu() ? "Press Select to listen." : "Find " + who + ", then press Select.")); redraw(); }
}
async function startCapture() {
  if (capture || transfer) return;
  stopPlayback();
  const who = state.replyTo || state.target;
  const pair = questions[question.value];
  const op = {who, duration:0, question: who === "Ask" ? pair[0] : null, answer:pair[1]};
  capture = op;
  if (micOption.checked && who !== "Ask") {
    tell("Allow the microphone, then keep holding Talk.");
    try {
      if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) throw Error();
      const stream = await navigator.mediaDevices.getUserMedia({audio:true});
      if (op !== capture) { stream.getTracks().forEach(t => t.stop()); return; }
      op.stream = stream;
      op.recorder = new MediaRecorder(stream);
      const chunks = [];
      op.audio = new Promise(resolve => {
        op.recorder.ondataavailable = e => { if (e.data.size) chunks.push(e.data); };
        op.recorder.onstop = () => resolve(new Blob(chunks, {type:op.recorder.mimeType}));
      });
      op.recorder.start();
    } catch {
      op.stream?.getTracks().forEach(t => t.stop());
      if (op === capture) { capture = null; micOption.checked = false; tell("No microphone found. Hold Talk again to send a sample note."); }
      return;
    }
  }
  if (op !== capture) return;
  op.start = performance.now();
  op.timer = setTimeout(() => releaseCapture(false), 30000);
  state.mode = "Recording";
  activity = {title:"Talking", caption:"to " + who, portrait:who, picture:"Mic", since:performance.now(), length:30000};
  tell(op.recorder ? "Listening… Let go of Talk to send." : "Pretend you said: “" + (op.question || family[who][0]) + "”");
  redraw();
}
async function releaseCapture(cancel = false) {
  const op = capture;
  if (!op) return;
  capture = null; clearTimeout(op.timer);
  op.duration = op.start ? performance.now()-op.start : 0;
  if (op.recorder?.state === "recording") op.recorder.stop();
  op.stream?.getTracks().forEach(t => t.stop());
  state.mode = "Ready"; activity = null;
  if (cancel || op.duration < 280) {
    tell(cancel ? "Cancelled. Nothing was sent." : "Keep holding Talk while you speak, then let go."); redraw(); return;
  }
  const audio = op.audio ? await op.audio : null;
  if (audio && !audio.size) { tell("That one was silent. Hold Talk to try again."); redraw(); return; }
  await deliver(op, audio);
}
function press(key) {
  if (!state || held.has(key) || held.size) return;
  held.add(key); radio3d.motion(key,true);
  if (key === "talk") {
    if (radio3d.menu()) radio3d.open();
    else if (radio3d.away()) tell("Talk works on a face. Press Up or Down to find Mom, Dad or Ask.");
    else startCapture();
    return;
  }
  if (capture || transfer) return;
  if (key === "select") {
    if (radio3d.menu() || radio3d.away()) radio3d.select();
    else if (playback) stopPlayback();
    else {
      const incoming = state.notes.filter(n => n.dir === "in" && n.who === (state.replyTo || state.target));
      play(incoming.filter(n => !n.heard).at(-1) || incoming[0]);
    }
    return;
  }
  stopPlayback();
  const dir = key === "up" ? -1 : 1;
  if (radio3d.menu()) radio3d.next(dir);
  else radio3d.step(dir);
}
function release(key, cancel = false) {
  if (!held.delete(key)) return;
  radio3d.motion(key,false);
  if (key === "talk") releaseCapture(cancel);
}
const mapping = {KeyT:"talk", ArrowUp:"up", Enter:"select", ArrowDown:"down"};
for (const el of document.querySelectorAll(".rail button, .pad button")) {
  const key = el.dataset.key;
  el.addEventListener("pointerdown", e => {
    if (!e.isPrimary || e.button !== 0) return;
    e.preventDefault();
    document.querySelector(".workbench").focus({preventScroll:true});
    el.setPointerCapture(e.pointerId); press(key);
  });
  el.addEventListener("pointerup", () => release(key));
  el.addEventListener("pointercancel", () => release(key,true));
  el.addEventListener("lostpointercapture", () => release(key,true));
  // Keyboard activation of an individually focused control.
  el.addEventListener("keydown", e => {
    if (!["Enter"," "].includes(e.key)) return;
    e.preventDefault(); e.stopPropagation(); if (!e.repeat) press(key);
  });
  el.addEventListener("keyup", e => {
    if (!["Enter"," "].includes(e.key)) return;
    e.preventDefault(); e.stopPropagation(); release(key);
  });
  el.addEventListener("click", e => {
    if (e.detail === 0 && !held.has(key)) {
      if (key === "talk") { press(key); setTimeout(() => release(key),500); }
      else { press(key); release(key); }
    }
  });
}
document.addEventListener("keydown", e => {
  const key = mapping[e.code];
  if (!key || e.ctrlKey || e.metaKey || e.altKey || e.shiftKey || e.isComposing ||
      e.target.closest("a, summary, select, input, textarea, [contenteditable=true]")) return;
  e.preventDefault(); if (!e.repeat) press(key);
});
document.addEventListener("keyup", e => { const key=mapping[e.code]; if (key && held.has(key)) { e.preventDefault(); release(key); } });
function suspend() { for (const key of [...held]) release(key,true); stopPlayback(); }
window.addEventListener("blur",suspend);
document.addEventListener("visibilitychange",() => { if (document.hidden) suspend(); });
window.addEventListener("pagehide",() => { suspend(); transfer=null; });
question.onchange = () => tell("Sample · “" + questions[question.value][0] + "”");
(async () => {
  const tags = ["ask", "mom", "dad"].flatMap(who =>
    (who === "ask" ? ["home","unheard","unheard-2","envelope"] : ["home","unheard","unheard-2","envelope","reply"]).map(v => who + "-" + v));
  try {
    await Promise.all(tags.map(loadFrame));
    state = {target:"Ask", replyTo:"", mode:"Ready", notes:[]};
    tell("Hold Talk to try “Why is the sky blue?”");
    redraw();
  } catch {
    tell("The screen could not load. Try reloading the page.");
  }
})();
