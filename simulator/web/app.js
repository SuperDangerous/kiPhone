const $ = (id) => document.getElementById(id);
let state,
  contact = "Dad",
  capture = null,
  player = null,
  playingId = null,
  noticeTimer = 0,
  polling = false,
  serial = 0,
  seen = 0,
  actionCount = 0;
// Keep the active session usable when a private browser denies storage or fills its quota.
function readSession(key) {
  try {
    return sessionStorage.getItem(key);
  } catch {
    return null;
  }
}
function writeSession(key, value) {
  try {
    if (value === null) sessionStorage.removeItem(key);
    else sessionStorage.setItem(key, value);
  } catch {
    /* In-memory state still lasts until the tab reloads. */
  }
}
let submitted = readSession("pocket-submitted");
let upload = null,
  uploading = false;
try {
  const saved = JSON.parse(readSession("pocket-upload"));
  if (saved?.token && (saved.wav || saved.text)) upload = saved;
} catch {
  /* A fresh page can still send if browser storage is unavailable. */
}
function clearUpload() {
  upload = null;
  writeSession("pocket-upload", null);
}
async function sendDraft(recovery = false) {
  if (uploading || !upload) return;
  const draft = upload;
  uploading = true;
  if (state) childPanel(state);
  submitted = draft.token;
  writeSession("pocket-submitted", submitted);
  try {
    const result = await api("talk-up", { ...draft, recovery });
    if (upload === draft) clearUpload();
    if (draft.text && $("script").value.trim() === draft.text)
      $("script").value = "";
    if (!result.activity) tell(result.notice || "Message saved");
    else tell("");
  } catch {
    if (upload) tell("The handset couldn’t confirm the send.");
  } finally {
    uploading = false;
    if (state) childPanel(state);
    radio3d.screen();
  }
}
function discardDraft() {
  if (uploading) return;
  const token = upload?.token;
  clearUpload();
  forgetSubmission();
  if (token) api("cancel", { token }).catch(() => {});
  if (state) childPanel(state);
}

function tell(text) {
  $("status").textContent = text;
  clearTimeout(noticeTimer);
  noticeTimer = setTimeout(() => {
    $("status").textContent = "";
  }, 7000);
}
function stopAudio() {
  if (player) {
    player.onended = null;
    player.onerror = null;
    player.pause();
  }
  player = null;
  playingId = null;
}
async function api(action, extra = {}) {
  actionCount++;
  const n = ++serial;
  try {
    const r = await fetch("/api/action", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action, ...extra }),
      signal: AbortSignal.timeout(12000),
    });
    const v = await r.json();
    if (!r.ok) throw Error(v.error || "Radio unavailable");
    if (n >= seen) {
      seen = n;
      show(v);
    }
    return v;
  } finally {
    actionCount--;
  }
}
async function poll() {
  if (polling || actionCount) return;
  polling = true;
  const n = ++serial;
  try {
    const r = await fetch("/api/state", { signal: AbortSignal.timeout(5000) }),
      v = await r.json();
    if (!r.ok) throw Error("Unable to reach the handset");
    if (n >= seen && !actionCount) {
      seen = n;
      show(v);
    }
  } catch {
    if (n < seen) return;
    $("link").textContent = "Reconnecting…";
    document.querySelector(".connection").classList.add("offline");
  } finally {
    polling = false;
  }
}
function handsetActivity() {
  if (!state || state.mode === "Off") return null;
  const addressed = (title, direction, who) => ({
    title,
    caption: direction + " " + who,
    portrait: who,
  });
  if (uploading) return { ...addressed("Sending", "to", upload?.who || state.target), picture: "Wait" };
  if (upload) return { title: "Not sent yet", caption: "Saved on kiPhone", portrait: upload.who, picture: "Wait" };
  if (state.mode === "Recording")
    return { ...addressed("Talking", "to", state.captureWho || capture?.who || state.target), picture: "Mic",
      ...(capture?.pressedAt !== undefined ? { since: capture.pressedAt, length: 30000 } : {}) };
  if (state.playing)
    return {
      ...addressed(
        "Playing",
        "from",
        state.notes.find((n) => n.id === state.playing)?.who || "family",
      ),
      picture: "Speaker",
    };
  const a = state.activity;
  if (!a) return null;
  const who =
    a.who || state.notes.find((n) => n.id === a.id)?.who || state.target;
  if (a.stage === "Waiting for LTE")
    return {
      title: "Waiting for signal",
      portrait: who,
      picture: "Wait",
      caption: a.incoming ? "A message is coming" : "Sends with signal",
    };
  const arriving = a.incoming;
  if (
    ["Uploading", "Receiving"].includes(a.stage) &&
    a.done > 0 &&
    a.total > 0
  ) {
    return {
      ...addressed(arriving ? "Arriving" : "Sending", arriving ? "from" : "to", who),
      transfer: true,
      done: a.done,
      total: a.total,
    };
  }
  if (arriving) return { ...addressed("New message", "from", who), picture: "Letter" };
  if (who === "Ask" && ["Thinking", "Making reply"].includes(a.stage))
    return { title: "Thinking", caption: "about your question", portrait: "Ask", picture: "Wait" };
  return { ...addressed("Sending", "to", who), picture: "Wait" };
}
function childPanel(v) {
  const sourced = v.notes.find(n=>n.source);
  const sourceLink=$("factSource");
  sourceLink.hidden = !sourced;
  if(sourced){
    const fact=JSON.parse(sourced.source);
    sourceLink.href=fact.url;
    sourceLink.textContent=fact.publisher+" · "+fact.scope+" · "+fact.year;
  }
  const inbox = v.notes.filter(
    (n) => n.dir === "out" && n.who === contact && n.state === "delivered",
  );
  const latest = inbox[0];
  $("parentInbox").textContent = latest
    ? ("Family inbox" + (latest.providerState ? " · WhatsApp " + latest.providerState : "")) +
      " · " +
      (latest.body || "Voice message")
    : "";
  const retryProvider=$("providerRetry");
  retryProvider.hidden=!(v.transport==="whatsapp" && ["rejected","check provider setup"].includes(latest?.providerState));
  retryProvider.onclick=()=>api("retry-provider",{id:latest.id}).catch(e=>tell(e.message));
  const audio = $("parentAudio");
  const id = latest?.audio ? latest.id : "";
  if ((audio.dataset.note || "") !== id) {
    audio.pause();
    audio.dataset.note = id;
    if (id) audio.src = "/audio/" + encodeURIComponent(id);
    else audio.removeAttribute("src");
    audio.load();
  }
  audio.hidden = !id;
  $("codec").value = v.codec;
  const a = v.activity;
  $("transferInfo").hidden = !a || !!capture || v.mode === "Recording";
  if (a) {
    $("transferTitle").textContent = a.stage;
    const bytes = (n) => n.toLocaleString("en-US") + " B";
    const parts = [];
    if (a.total && a.done > 0) {
      parts.push(
        bytes(a.done) + " / " + bytes(a.total),
        Math.floor((100 * a.done) / a.total) + "%",
      );
      if (a.kbps)
        parts.push(
          a.kbps + " kb/s simulated",
          "≈ " + Math.ceil((a.total - a.done) / (125 * a.kbps)) + " s left",
        );
      else parts.push("Paused");
    } else if (a.total || a.fileBytes)
      parts.push(bytes(a.total || a.fileBytes));
    if (a.codec) parts.push(a.codec);
    $("transferDetail").textContent = parts.join(" · ");
  }
  const sent = submitted && v.notes.find((n) => n.id === submitted);
  const reply = submitted && v.notes.find((n) => n.id === "ask-" + submitted);
  if (
    reply?.state === "delivered" &&
    !capture &&
    v.mode === "Ready" &&
    !radio3d.menu()
  ) {
    forgetSubmission();
    if (v.target === "Ask" && !v.replyTo)
      api("listen", { id: reply.id }).catch((e) => tell(e.message));
  } else if (sent?.state === "delivered" && sent.who !== "Ask") {
    forgetSubmission();
    tell(
      (sent.providerAccepted
        ? "Submitted to WhatsApp for "
        : "Saved in the local inbox for ") +
        sent.who +
        ".",
    );
  } else if (sent?.state === "failed" || reply?.state === "failed") {
    forgetSubmission();
    tell(
      reply?.reason || sent.reason || "Message saved. Try again from Tools.",
    );
  }
}
function forgetSubmission() {
  submitted = null;
  writeSession("pocket-submitted", null);
}
function show(v) {
  updateInboxHaptics(v, v.mode === "Ready" && !capture && !v.playing && !player);
  state = v;
  if (upload && v.notes.some((n) => n.id === upload.token)) clearUpload();
  const off = v.mode === "Off";
  $("link").textContent = off ? "Sleeping" : v.link;
  $("power").textContent = off ? "Wake up" : "Sleep";
  $("power").setAttribute(
    "aria-label",
    off ? "Wake up the handset" : "Put the handset to sleep",
  );
  $("power").classList.toggle("off", off);
  $("battery").value = String(v.batteryBars ?? 3);
  $("coverage").value = v.coverage;
  $("bandwidth").value = String(v.uplinkKbps || 0);
  document
    .querySelector(".connection")
    .classList.toggle("offline", off || v.link !== "LTE connected");
  document.querySelector(".foot").textContent =
    v.transport === "whatsapp"
      ? "Family messages use WhatsApp."
      : "Family messages stay in the local test inbox.";
  childPanel(v);
  radio3d.screen();
  if (!v.playing && playingId) stopAudio();
  if (v.playing && playingId !== v.playing) {
    stopAudio();
    playingId = v.playing;
    const id = v.playing;
    player = new Audio("/audio/" + id);
    const done = (a) => {
      if (playingId !== id) return;
      stopAudio();
      api(a, { id }).catch((e) => tell(e.message));
    };
    player.onended = () => done("ended");
    player.onerror = () => done("play-error");
    player.play().catch(() => {
      if (playingId !== id) return;
      tell("Press Enter to play the reply.");
      done("play-error");
    });
  }
}
async function mic() {
  const stream = await navigator.mediaDevices.getUserMedia({
    audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true },
    video: false,
  });
  let ac;
  try {
    ac = new AudioContext();
    await ac.resume();
    const code =
      "class Collect extends AudioWorkletProcessor {process(inputs){if(inputs[0]&&inputs[0][0])this.port.postMessage(inputs[0][0].slice());return true}}registerProcessor('collect',Collect)";
    const url = URL.createObjectURL(
      new Blob([code], { type: "text/javascript" }),
    );
    try {
      await ac.audioWorklet.addModule(url);
    } finally {
      URL.revokeObjectURL(url);
    }
    const input = ac.createMediaStreamSource(stream),
      processor = new AudioWorkletNode(ac, "collect"),
      mute = ac.createGain();
    mute.gain.value = 0;
    input.connect(processor);
    processor.connect(mute);
    mute.connect(ac.destination);
    const blocks = [];
    let length = 0, closed = false;
    processor.port.onmessage = (e) => {
      if (length < ac.sampleRate * 30) {
        blocks.push(e.data);
        length += e.data.length;
      }
    };
    return {
      close() {
        if (closed) return;
        closed = true;
        stream.getTracks().forEach((t) => t.stop());
        processor.disconnect();
        input.disconnect();
        ac.close().catch(()=>{});
      },
      wav() {
        const all = new Float32Array(length);
        let pos = 0;
        for (const b of blocks) {
          all.set(b, pos);
          pos += b.length;
        }
        const rate = ac.sampleRate,
          n = Math.min(480000, Math.floor((length * 16000) / rate)),
          buf = new ArrayBuffer(44 + 2 * n),
          dv = new DataView(buf);
        const str = (o, s) =>
          [...s].forEach((c, i) => dv.setUint8(o + i, c.charCodeAt(0)));
        str(0, "RIFF");
        dv.setUint32(4, 36 + n * 2, true);
        str(8, "WAVEfmt ");
        dv.setUint32(16, 16, true);
        dv.setUint16(20, 1, true);
        dv.setUint16(22, 1, true);
        dv.setUint32(24, 16000, true);
        dv.setUint32(28, 32000, true);
        dv.setUint16(32, 2, true);
        dv.setUint16(34, 16, true);
        str(36, "data");
        dv.setUint32(40, n * 2, true);
        for (let i = 0; i < n; i++) {
          let s = 0;
          const a = Math.floor((i * rate) / 16000),
            z = Math.max(a + 1, Math.floor(((i + 1) * rate) / 16000));
          for (let j = a; j < z; j++) s += all[j] || 0;
          dv.setInt16(
            44 + 2 * i,
            Math.max(-32768, Math.min(32767, (s / (z - a)) * 32767)),
            true,
          );
        }
        const bytes = new Uint8Array(buf);
        let out = "";
        for (let i = 0; i < bytes.length; i += 8192)
          out += String.fromCharCode(...bytes.subarray(i, i + 8192));
        return btoa(out);
      },
    };
  } catch (e) {
    stream.getTracks().forEach((t) => t.stop());
    if (ac) ac.close();
    throw e;
  }
}
function finishUI() {
  radio3d.motion("talk", false);
  if (state) childPanel(state);
}
async function begin(text = "") {
  if (
    !state ||
    capture ||
    parentCapture ||
    upload ||
    uploading ||
    !["Ready", "Playing"].includes(state.mode)
  )
    return;
  const op = { text, released: false, pressedAt: performance.now() };
  capture = op;
  radio3d.screen();
  try {
    if (!text) op.mic = await mic();
    if (op.released || capture !== op) {
      op.mic?.close();
      return;
    }
    const s = await api("talk-down");
    op.token = s.token;
    op.who = s.captureWho || s.target;
    op.started = performance.now();
    if (capture !== op || op.released) {
      op.mic?.close();
      await api("cancel", { token: op.token });
      return;
    }
    radio3d.screen();
    radio3d.motion("talk", true);
    childPanel(s);
    tell(
      op.who === "Ask"
        ? "Listening. Ask your question, then let go."
        : "Listening. Let go to send to " + op.who + ".",
    );
    op.timer = setTimeout(() => finish(false), 30000);
  } catch (e) {
    if (op.released || capture !== op) return;
    capture = null;
    op.mic?.close();
    finishUI();
    if (
      ["NotAllowedError", "NotFoundError", "NotReadableError"].includes(e.name)
    ) {
      document.querySelector(".grownups").open = true;
      $("script").focus({ preventScroll: true });
      tell(
        e.name === "NotAllowedError"
          ? "The mic is off. Enter a test phrase, then leave the field and hold T."
          : "I couldn’t hear a microphone. Enter a test phrase, then leave the field and hold T.",
      );
    } else tell("Couldn’t start the handset. Hold T to try again.");
  }
}
async function finish(cancel) {
  const op = capture;
  if (!op) return;
  capture = null;
  op.released = true;
  clearTimeout(op.timer);
  finishUI();
  if (!op.token) { op.mic?.close(); return; }
  try {
    if (cancel || performance.now() - op.started < 280) {
      op.mic?.close();
      op.mic = null;
      await api("cancel", { token: op.token });
      if (!cancel) tell("Try again and say a few words before sending.");
      return;
    }
    const data = op.text ? { text: op.text } : { wav: op.mic.wav() };
    op.mic?.close();
    op.mic = null;
    upload = { token: op.token, who: op.who, ...data };
    writeSession("pocket-upload", JSON.stringify(upload));
    await sendDraft();
  } catch (e) {
    tell(e.message);
  } finally {
    op.mic?.close();
  }
}
// A mouse-operated camera or bench button hands the keyboard back to the handset.
// Keyboard-focused bench controls retain their normal Enter behaviour.
document.addEventListener("click", event => {
  if (event.detail > 0) event.target.closest?.("button,summary")?.blur();
});
const pressed = new Set();
const keyNames = { KeyT: "talk", ArrowUp: "up", Enter: "select", ArrowDown: "down" };
let ignoreNavigation = false;
let navQueue = Promise.resolve();
let navPending = 0;
let navTimer, firedKey, keyGeneration = 0;
function cancelKeys() {
  clearTimeout(navTimer);
  keyGeneration++;
  for (const key of pressed) radio3d.motion(key, false);
  pressed.clear();
  ignoreNavigation = false;
  firedKey = null;
  if (capture) finish(true);
}
function navigate(key) {
  const generation = keyGeneration;
  navPending++;
  navQueue = navQueue.then(async () => {
    if (generation !== keyGeneration || !state || state.mode === "Off" || capture) return;
    if (key === "select") {
      if (radio3d.menu() || radio3d.away()) await radio3d.select();
      else await api("select-play");
      return;
    }
    const direction = key === "up" ? -1 : 1;
    if (radio3d.menu()) radio3d.next(direction);
    else {
      if (state.playing) await api("stop-playback", {id:state.playing});
      if (generation === keyGeneration) await radio3d.step(direction);
    }
  }).catch(error => tell(error.message)).finally(() => { navPending--; });
}
document.addEventListener("keydown", event => {
  const key = keyNames[event.code];
  if (!key || event.isComposing || event.ctrlKey || event.metaKey || event.altKey || event.shiftKey ||
      event.target.closest?.("input,textarea,select,[contenteditable=true]") ||
      (key === "select" && event.target.closest?.("button,summary,a")) ||
      !state || state.mode === "Off" || parentCapture) return;
  event.preventDefault();
  if (event.repeat || pressed.has(key)) return;
  pressed.add(key);
  radio3d.motion(key, true);
  if (pressed.size > 1 || capture) {
    ignoreNavigation = true;
    clearTimeout(navTimer);
  }
  if (key === "talk") {
    if (radio3d.menu()) radio3d.open();
    else if (radio3d.away()) tell("Talk works on a face. Press Up or Down to find Mom, Dad or Ask.");
    else if (!navPending) begin($("script").value.trim());
  } else if (!ignoreNavigation) {
    // Match the ladder's stable press. A held key advances exactly once.
    navTimer = setTimeout(() => {
      firedKey = key;
      navigate(key);
    }, 30);
  }
});
document.addEventListener("keyup", async event => {
  const key = keyNames[event.code];
  if (!pressed.delete(key)) return;
  event.preventDefault();
  radio3d.motion(key, false);
  clearTimeout(navTimer);
  const ignored = ignoreNavigation;
  if (!pressed.size) ignoreNavigation = false;
  if (key === "talk") { await finish(false); return; }
  // Browser key events are already discrete; accept a clean short tap as well.
  if (!ignored && key !== firedKey) navigate(key);
  if (key === firedKey) firedKey = null;
});
window.addEventListener("blur", cancelKeys);
document.addEventListener("visibilitychange", () => {
  if (document.hidden) cancelKeys();
});
$("codec").onchange = (e) => api("codec", {codec:e.target.value}).catch(e=>tell(e.message));
$("power").onclick = async () => {
  await finish(true);
  if (state)
    await api("power", { on: state.mode === "Off" }).catch(() =>
      tell("Can’t reach the handset yet."),
    );
};
$("bandwidth").onchange = (e) =>
  api("bandwidth", { kbps: Number(e.target.value) }).catch((e) =>
    tell(e.message),
  );
$("parentWho").onchange = (e) => {
  contact = e.target.value;
  if (state) childPanel(state);
};
$("battery").onchange = (e) =>
  api("battery", { bars: Number(e.target.value) }).catch((e) =>
    tell(e.message),
  );
$("coverage").onchange = (e) =>
  api("signal", {
    on: ["good", "weak", "data"].includes(e.target.value),
    coverage: e.target.value,
  }).catch((e) => tell(e.message));
$("parent").onsubmit = async (e) => {
  e.preventDefault();
  const t = $("reply").value.trim();
  if (!t) return;
  try {
    await api("reply", { who: contact, text: t, id: crypto.randomUUID() });
    $("reply").value = "";
    tell("Reply saved");
  } catch (err) {
    tell(err.message);
  }
};
let parentCapture = null;
async function finishParent(send) {
  const op = parentCapture;
  if (!op) return;
  parentCapture = null;
  clearTimeout(op.timer);
  $("parentMic").textContent = "Record voice reply";
  if (!op.audio) return;
  try {
    if (send) {
      const wav = op.audio.wav();
      await api("reply", { who: op.who, wav, id: op.id });
      tell("Voice reply saved");
    }
  } catch (e) {
    tell(e.message);
  } finally {
    op.audio.close();
  }
}
$("parentMic").onclick = async () => {
  if (parentCapture) {
    await finishParent(true);
    return;
  }
  if (capture) return;
  const op = { who: contact, id: crypto.randomUUID() };
  parentCapture = op;
  $("parentMic").textContent = "Opening microphone…";
  try {
    op.audio = await mic();
    if (parentCapture !== op) {
      op.audio.close();
      return;
    }
    $("parentMic").textContent = "Finish voice reply";
    op.timer = setTimeout(() => finishParent(true), 30000);
  } catch (e) {
    parentCapture = null;
    $("parentMic").textContent = "Record voice reply";
    tell(e.message);
  }
};
window.addEventListener("pagehide", () => {
  finishParent(false);
  cancelKeys();
});
poll();
setInterval(poll, 650);
