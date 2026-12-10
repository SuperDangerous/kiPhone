"""Loopback family relay and single virtual handset."""

import argparse, base64, ctypes, hashlib, json, os, re, secrets, sqlite3, subprocess, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4
import audio
import family
import router
import facts
import provider
import shutil
from urllib.error import HTTPError
from board_api import exchange

ROOT = Path(__file__).resolve().parents[1]
TARGETS = ("Dad", "Mom", "Ask")
MODES = ("Off", "Ready", "Recording", "Playing")
from paths import data_directory, env_setting
DATA = data_directory()
DATA.mkdir(mode=0o700, parents=True, exist_ok=True)
src = ROOT / "firmware"
sources = [
    src / "src/host.cpp",
    src / "include/handset.h",
    src / "include/paper.h",
    src / "include/menu_icons.h",
    src / "include/ink_type.h",
    src / "include/ink_font_b31.h",
    src / "include/b31_art.h",
    src / "include/cellular.h",
]
tag = hashlib.sha256(b"h707_b31:" + b"".join(p.read_bytes() for p in sources)).hexdigest()[:14]
lib = DATA / f"handset-{tag}.dylib"
if not lib.exists():
    tmp = lib.with_suffix("." + secrets.token_hex(4) + ".tmp")
    subprocess.run(
        [
            "c++",
            "-std=c++17",
            "-DKIPHONE_B31",
            "-O2",
            "-shared",
            "-fPIC",
            "-I",
            src / "include",
            sources[0],
            "-o",
            tmp,
        ],
        check=True,
    )
    tmp.replace(lib)
core = ctypes.CDLL(str(lib))
core.radio_paper.restype = ctypes.POINTER(ctypes.c_uint8)
core.radio_paper.argtypes = [
    ctypes.c_int,
    ctypes.c_int,
    ctypes.c_int,
    ctypes.c_char_p,
    ctypes.c_char_p,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
]


def clock_minutes():
    """The handset clock: local minutes since midnight, as the modem's network time gives it."""
    now = time.localtime()
    return now.tm_hour * 60 + now.tm_min


core.radio_menu_icons.restype = ctypes.POINTER(ctypes.c_uint16)
core.radio_family_faces.restype = ctypes.POINTER(ctypes.c_uint32)
core.radio_ink_font.restype = ctypes.POINTER(ctypes.c_uint8)
core.radio_ink_art.restype = ctypes.POINTER(ctypes.c_uint8)
core.radio_net_name.restype = ctypes.c_char_p
lock = threading.RLock()
db = sqlite3.connect(DATA / "radio.sqlite", check_same_thread=False)
db.row_factory = sqlite3.Row
db.executescript("""PRAGMA journal_mode=WAL;
CREATE TABLE IF NOT EXISTS recording_tickets(token TEXT PRIMARY KEY, who TEXT NOT NULL, issued REAL NOT NULL);
CREATE TABLE IF NOT EXISTS wire_audio(note TEXT PRIMARY KEY,codec TEXT NOT NULL,payload BLOB NOT NULL);
CREATE TABLE IF NOT EXISTS fact_sources(note TEXT PRIMARY KEY,source TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS inbound_media(id TEXT PRIMARY KEY,who TEXT,payload TEXT,status TEXT);
CREATE TABLE IF NOT EXISTS provider_jobs(note TEXT PRIMARY KEY,status TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS service_windows(who TEXT PRIMARY KEY,last_inbound REAL NOT NULL);
CREATE TABLE IF NOT EXISTS captions(note TEXT PRIMARY KEY,state TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS decisions(note TEXT PRIMARY KEY,tool TEXT,content TEXT);
CREATE TABLE IF NOT EXISTS dispatch(note TEXT PRIMARY KEY,provider TEXT);
CREATE TABLE IF NOT EXISTS receipts(note TEXT PRIMARY KEY,provider TEXT,contact TEXT);
CREATE TABLE IF NOT EXISTS board_received(board TEXT,id TEXT,tag TEXT,PRIMARY KEY(board,id));
CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY,v TEXT);
CREATE TABLE IF NOT EXISTS transfer_offsets(note TEXT PRIMARY KEY, bytes INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS notes(id TEXT PRIMARY KEY,dir TEXT,who TEXT,state TEXT,body TEXT,wav BLOB,stamp REAL,heard INTEGER DEFAULT 0,reason TEXT DEFAULT '');
""")


def setting(k, default):
    r = db.execute("select v from settings where k=?", (k,)).fetchone()
    return r[0] if r else default


def save(k, v):
    db.execute("insert or replace into settings values(?,?)", (k, str(v)))


def event(e, avail=0):
    return core.radio_event(e, int(time.monotonic() * 1000) & 0xFFFFFFFF, avail)


core.radio_restore(int(setting("power", "1")), int(setting("target", "2")))
signal = setting("signal", "1") == "1"
coverage = setting("coverage", "good" if signal else "lost")
registered = time.monotonic() + 1.8
capture = None
playing = None
notice = ""
until = 0
wake = threading.Event()
activities = {}


def rate_kbps(incoming=False):
    rate = int(setting("uplink_kbps", "0")) or 256
    if coverage == "weak":
        rate = min(rate, 64)
    return rate * (2 if incoming else 1)


def stage(row, name, total=0, done=0, *, who=None):
    with lock:
        activities[row["id"]] = dict(id=row["id"], who=who or row["who"], stage=name, total=total, done=done,
                        incoming=row["dir"] == "in", fileBytes=len(row["wav"] or b""))


def wire(row, wav):
    with lock:
        saved = db.execute("select length(payload) from wire_audio where note=?", (row["id"],)).fetchone()
        if saved: return saved[0]
        # Preserve byte offsets created on the earlier, uncompressed handset.
        resumed = db.execute("select 1 from transfer_offsets where note=?", (row["id"],)).fetchone()
        codec = "PCM" if resumed else setting("codec", "Opus")
    blob = audio.opus(wav) if codec == "Opus" else wav
    with lock:
        db.execute("insert or ignore into wire_audio values(?,?,?)", (row["id"],codec,blob))
        db.commit()
        return db.execute("select length(payload) from wire_audio where note=?", (row["id"],)).fetchone()[0]


def transfer(row, total):
    """Simulate the handset-to-cloud hop after the local outbox owns the file."""
    incoming = row["dir"] == "in"
    with lock:
        offset = db.execute("select bytes from transfer_offsets where note=?", (row["id"],)).fetchone()
        done = min(offset[0], total) if offset else 0
        stage(row, "Receiving" if incoming else "Uploading", total, done)
    while done < total:
        with lock:
            online = link() == "LTE connected"
            speed = rate_kbps(incoming) if online else 0
        start = time.monotonic()
        time.sleep(0.20)
        with lock:
            if link() != "LTE connected" or not speed:
                continue
            done += min(total - done, int(min(0.30, time.monotonic()-start) * speed * 125))
            db.execute("insert or replace into transfer_offsets values(?,?)", (row["id"], done))
            db.commit()
            stage(row, "Receiving" if incoming else "Uploading", total, done)


def current_activity(online):
    # Prefer a family transfer while Ask works in parallel.
    active = min(activities.values(), key=lambda a: a["who"] == "Ask", default=None)
    current = dict(active) if active else None
    if current is None:
        row = db.execute("""select id, dir, who, coalesce(length(wav),length(cast(body as blob)),0) as total
            from notes where state in ('queued','waiting') order by stamp limit 1""").fetchone()
        if row:
            off = db.execute("select bytes from transfer_offsets where note=?", (row["id"],)).fetchone()
            current = dict(id=row["id"], who=row["who"], stage="Queued", total=row["total"],
                           done=off[0] if off else 0, incoming=row["dir"]=="in")
    if current:
        wire_format = db.execute("select codec,length(payload) from wire_audio where note=?", (current["id"],)).fetchone()
        if wire_format:
            current["codec"] = wire_format[0]
            if current["stage"] == "Queued": current["total"] = wire_format[1]
        moving = current["stage"] in ("Uploading","Receiving","Queued")
        current["kbps"] = rate_kbps(current["incoming"]) if moving and online else 0
        if moving and not online:
            current["stage"] = "Waiting for LTE"
    return current


# Only faults reach the e-ink screen in words (for grown-ups). Everything
# else is said by a picture there and in words on the bench caption.
FAULTS = {"That took too long. Try again"}


def status(msg, seconds=2.2):
    global notice, until
    notice, until = msg, time.monotonic() + seconds


def network():
    left = registered - time.monotonic()
    sim = (
        b"+CPIN: NOT INSERTED"
        if coverage == "sim"
        else b"+CPIN: SIM PIN"
        if coverage == "locked"
        else b"+CPIN: READY"
    )
    reg = (
        3
        if coverage == "denied"
        else 0
        if not signal or not core.radio_mode()
        else 2
        if left > 0.6
        else 1
    )
    cereg = b"" if signal and left > 1.25 else f"+CEREG: 0,{reg}".encode()
    attached = coverage != "data" and left <= 0
    return core.radio_network(sim, cereg, b"+CGATT: 1" if attached else b"+CGATT: 0")


def link():
    return (
        core.radio_net_name(network()).decode() if core.radio_mode() else "Powered off"
    )


def public():
    rows = [
        dict(r)
        for r in db.execute(
            "select id,dir,who,state,body,stamp,heard,reason,length(wav)>0 as audio, exists(select 1 from dispatch where note=notes.id and provider is not null) as providerAccepted, (select status from provider_jobs where note=notes.id) as providerState, (select source from fact_sources where note=notes.id) as source from notes order by stamp desc limit 160"
        )
    ]
    unread = db.execute(
        "select count(*) from notes where dir='in' and state='delivered' and heard=0"
    ).fetchone()[0]
    queued = db.execute(
        "select count(*) from notes where dir='out' and state in ('queued','processing')"
    ).fetchone()[0]
    l = link()
    msg = notice if time.monotonic() < until else ""
    reply=setting("reply_to","")
    sender = (
        db.execute("select who from notes where id=?", (playing,)).fetchone()
        if playing
        else db.execute(
            "select who from notes where dir='in' and state='delivered' and heard=0 and who=? order by stamp limit 1",
            (reply or TARGETS[core.radio_target()],)
        ).fetchone()
    )
    source = (
        ("Answer" if sender[0] == "Ask" else "From " + sender[0]) if sender else ""
    ).encode()
    # The card says in words how many are waiting from the person it shows.
    fresh = db.execute(
        "select count(*) from notes where dir='in' and state='delivered' and heard=0 and who=?",
        (reply or TARGETS[core.radio_target()],)
    ).fetchone()[0]
    battery = int(setting("battery_bars", "3"))
    bars = (1 if coverage == "weak" else 4) if network() in (2, 5) else 0
    bits = ctypes.string_at(
        core.radio_paper(network(), queued, unread, (msg if msg in FAULTS else "").encode(), source, bars, battery, TARGETS.index(reply) if reply in family.CONTACTS else -1, clock_minutes(), 0, -1, -1, fresh), core.radio_paper_bytes()
    )
    if core.radio_mode() == 0:
        retained = setting("retained_screen", "")
        if retained:
            saved_frame = base64.b64decode(retained)
            if len(saved_frame) == len(bits):
                bits = saved_frame
    return dict(
        transport=env_setting("TRANSPORT", "local"),
        mode=MODES[core.radio_mode()],
        target=TARGETS[core.radio_target()],
        replyTo=setting("reply_to", ""),
        captureWho=capture[1] if capture else None,
        signal=signal,
        coverage=coverage,
        batteryBars=battery,
        link=l,
        unread=unread,
        queued=queued,
        activity=current_activity(l == "LTE connected"),
        codec=setting("codec", "Opus"),
        uplinkKbps=int(setting("uplink_kbps", "0")),
        notes=rows,
        paper=base64.b64encode(bits).decode(),
        playing=playing,
        notice=msg,
        ai=bool(shutil.which("codex")),
    )


def newnote(id, side, who, state, body, wav):
    db.execute(
        "insert or ignore into notes(id,dir,who,state,body,wav,stamp) values(?,?,?,?,?,?,?)",
        (id, side, who, state, body, wav, time.time()),
    )


def payload(p):
    text = str(p.get("text", "")).strip()[:700]
    data = p.get("wav")
    wav = audio.pcm(base64.b64decode(data, validate=True)) if data else None
    if not text and not wav:
        raise ValueError("Record a voice note or enter test words.")
    return text, wav


def act(p):
    global capture, playing, signal, registered, coverage
    a = p["action"]
    now = time.monotonic()
    if a == "power":
        on = bool(p["on"])
        if on != bool(core.radio_mode()):
            if not on:
                save("retained_screen", public()["paper"])
            if capture:
                db.execute("delete from recording_tickets where token=?", (capture[0],))
                status("Draft discarded")
            save("reply_to", "")
            capture = None
            playing = None
            event(1 if on else 0)
            save("power", int(on))
            if on:
                registered = now + 1.8
    elif a == "signal":
        new = bool(p["on"])
        if new and (not signal or coverage != p.get("coverage", "good")):
            registered = now + 1.8
        coverage = p.get("coverage", "good" if new else "lost")
        signal = new
        save("signal", int(signal))
        save("coverage", coverage)
    elif a == "bandwidth":
        rate = p.get("kbps")
        if type(rate) is not int or rate not in (0, 64, 256, 1000):
            raise ValueError("Choose a listed uplink rate")
        save("uplink_kbps", rate)
    elif a == "battery":
        bars = p.get("bars")
        if type(bars) is not int or not 0 <= bars <= 4:
            raise ValueError("Choose a battery level from 0 to 4")
        save("battery_bars", bars)
    elif a == "back-home":
        save("reply_to", "")
    elif a == "target":
        if core.radio_mode() != 1 or p.get("who") not in TARGETS:
            raise ValueError("Choose a contact when ready")
        save("reply_to", "")
        while TARGETS[core.radio_target()] != p["who"]:
            event(8)
        save("target", core.radio_target())
    elif a == "listen":
        note = db.execute(
            "select id from notes where id=? and dir='in' and state='delivered'",
            (p.get("id"),),
        ).fetchone()
        if not note or core.radio_mode() != 1:
            raise ValueError("Message unavailable")
        event(4)
        if event(5, 1) == 4:
            playing = note[0]
    elif a == "cycle":
        event(8)
        save("target", core.radio_target())
    elif a == "talk-down":
        if event(2) == 1:
            playing = None
            capture = (uuid4().hex, setting("reply_to", "") or TARGETS[core.radio_target()], now)
            db.execute("delete from recording_tickets where issued < ?", (time.time() - 7 * 86400,))
            db.execute("insert into recording_tickets values(?,?,?)", (*capture[:2], time.time()))
        else:
            raise ValueError("kiPhone is busy or powered off.")
        return {"token": capture[0]}
    elif a == "cancel":
        if capture and secrets.compare_digest(capture[0], str(p.get("token", ""))):
            event(3)
            capture = None
            status("Cancelled")
        db.execute("delete from recording_tickets where token=?", (str(p.get("token", "")),))
    elif a == "talk-up":
        token = str(p.get("token", ""))
        if db.execute("select 1 from notes where id=?", (token,)).fetchone():
            return {}
        ticket = db.execute("select who, issued from recording_tickets where token=?", (token,)).fetchone()
        if not ticket:
            raise ValueError("This recording has ended.")
        text, wav = payload(p)
        if capture and token == capture[0]:
            keep = event(3) == 2
            capture = None
        else:
            # A browser can retry an explicitly submitted draft after a relay
            # restart. Its original ticket fixes the recipient and note ID.
            age = time.time() - ticket["issued"]
            if not p.get("recovery") or not 0.28 <= age <= 7 * 86400:
                raise ValueError("This recording has ended.")
            keep = True
        if keep:
            newnote(token, "out", ticket["who"], "queued", text, wav)
            save("reply_to", "")
            status("Saved. Sends with signal" if link() != "LTE connected" else "Sending")
        else:
            status("Hold Talk a bit longer")
        db.execute("delete from recording_tickets where token=?", (token,))
    elif a == "play-cancel":
        event(9)
    elif a == "play-down":
        event(4)
    elif a in ("play-up", "play-tap", "select-play"):
        if a in ("play-tap", "select-play"):
            event(9)
            event(4)
        channel = (setting("reply_to", "") or TARGETS[core.radio_target()]) if a == "select-play" else None
        note = db.execute(
            "select id from notes where dir='in' and state='delivered' and (? is null or who=?) "
            "order by heard asc, case when heard=0 then stamp end asc,stamp desc limit 1",
            (channel, channel),
        ).fetchone()
        result = event(5, bool(note))
        save("target", core.radio_target())
        if result == 4:
            playing = note[0]
        elif result == 5:
            playing = None
        elif not note and result != 6 and core.radio_mode() == 1:
            status("No messages yet" if channel else "No messages yet")
    elif a in ("ended", "stop-playback", "play-error"):
        if playing and playing == p.get("id"):
            if a == "ended":
                db.execute("update notes set heard=1 where id=?", (playing,))
                sender = db.execute("select who from notes where id=?", (playing,)).fetchone()
                save("reply_to", sender[0] if sender and sender[0] in family.CONTACTS else "")
            playing = None
            event(6)
    elif a == "reply":
        who = p.get("who")
        if who not in TARGETS[:2]:
            raise ValueError("Choose a family contact.")
        text, wav = payload(p)
        key = str(p.get("id", ""))
        if not re.fullmatch(r"[a-zA-Z0-9-]{12,64}", key):
            raise ValueError("Missing reply ID")
        for sender, message in family.incoming(family.local_reply(key, who, text)):
            newnote(
                "in-" + message["id"],
                "in",
                sender,
                "waiting",
                message["text"]["body"],
                wav,
            )
    elif a == "retry-provider":
        if env_setting("TRANSPORT")!="whatsapp":
            raise ValueError("WhatsApp transport is disabled")
        cur=db.execute("update provider_jobs set status='pending' where note=? and status in ('rejected','check provider setup')",(p.get("id"),))
        if not cur.rowcount: raise ValueError("Check the existing provider receipt first")
    elif a == "codec":
        if p.get("codec") not in ("Opus","PCM"): raise ValueError("Unknown voice format")
        save("codec", p["codec"])
    elif a == "retry":
        db.execute(
            "update notes set state=case dir when 'out' then 'queued' else 'waiting' end,reason='' where id=? and state='failed'",
            (p.get("id"),),
        )
    else:
        raise ValueError("Unknown handset action")
    return {}


def recover_jobs():
    with lock:
        db.execute(
            "update notes set state=case dir when 'out' then 'queued' else 'waiting' end where state='processing'"
        )
        db.commit()


def jobs(ask_worker=False, board=False):
    while True:
        wake.wait(0.35)
        wake.clear()
        with lock:
            simulated_online = link() == "LTE connected"
            row = db.execute(
                """select * from notes where state in ('waiting','queued')
                   and (who='Ask' and dir='out')=? and (id like 'board-%' or id like 'ask-board-%')=?
                   and (? or ?) order by stamp limit 1""", (ask_worker,board,board,simulated_online)
            ).fetchone()
            if not row:
                continue
            db.execute("update notes set state='processing' where id=?", (row["id"],))
            db.commit()
        try:
            body, wav = row["body"], row["wav"]
            outgoing = row["dir"] == "out"
            if outgoing and not row["id"].startswith("board-"):
                transfer(row, wire(row, wav) if wav else len(body.encode()))
            if not body and wav and ask_worker:
                stage(row, "Transcribing")
                body = audio.words(wav)
            if not wav:
                stage(row, "Making audio")
                wav = audio.voice(body)
            if not outgoing and not row["id"].startswith("ask-board-"):
                transfer(row, wire(row,wav))
            who = row["who"]
            response = None
            if outgoing:
                with lock:
                    decision = db.execute("select tool,content from decisions where note=?", (row["id"],)).fetchone()
                # Preserve any decision committed before a retry or upgrade.
                # New family notes are addressed by the selected contact itself.
                if decision is None and who == "Ask":
                    stage(row, "Thinking")
                    with lock:
                        recent = db.execute("select dir,body from notes where who='Ask' and state='delivered' and stamp<? order by stamp desc limit 6", (row["stamp"],)).fetchall()
                    history = [dict(role="assistant" if r["dir"]=="in" else "user", content=r["body"]) for r in reversed(recent)]
                    card = facts.lookup(body)
                    if card: decision=("answer",card[0])
                    elif clarification:=facts.clarify(body): decision=("clarify",clarification)
                    else: decision=router.interpret(body,who,history)
                    if card:
                        with lock:
                            db.execute("insert or replace into fact_sources values(?,?)", (row["id"],json.dumps(card[1])))
                    with lock:
                        db.execute("insert into decisions values(?,?,?)", (row["id"], *decision))
                        db.commit()
                if decision is not None:
                    tool, content = decision
                    if tool in ("answer","clarify"):
                        who, response = "Ask", content
                    else:
                        who = {"message_dad":"Dad","message_mom":"Mom"}[tool]
                        body = content
            live = (
                outgoing
                and who in family.CONTACTS
                and env_setting("TRANSPORT") == "whatsapp"
            )
            if response:
                stage(row, "Making reply", who="Ask")
            reply_audio = audio.voice(response) if response else None
            with lock:
                # The full payload has crossed the simulated link.
                state = "delivered"
                db.execute(
                    "update notes set who=?,body=?,wav=?,state=? where id=?",
                    (who, body, wav, state, row["id"]),
                )
                if (
                    state == "delivered"
                    and row["dir"] == "out"
                    and who in family.CONTACTS
                ):
                    family.accept(db, family.outbound(row["id"], who), row["id"])
                    if live:
                        db.execute("insert or ignore into provider_jobs values(?, 'pending')", (row["id"],))
                if who in family.CONTACTS and wav and not body:
                    db.execute("insert or ignore into captions values(?, 'pending')", (row["id"],))
                if response and state == "delivered":
                    newnote(
                        "ask-" + row["id"],
                        "in",
                        "Ask",
                        "waiting",
                        response,
                        reply_audio,
                    )
                if row["dir"] == "in" and state == "delivered":
                    status("New message")
                elif state == "delivered":
                    status("Question received" if who == "Ask" else "Sent to " + who)
                db.commit()
        except Exception as exc:
            with lock:
                db.execute(
                    "update notes set state='failed',reason=? where id=?",
                    (
                        "Check WhatsApp receipt before retry."
                        if db.execute(
                            "select 1 from dispatch where note=?", (row["id"],)
                        ).fetchone()
                        else "No words heard. Hold Talk to try again."
                        if isinstance(exc, ValueError) and str(exc) == "No speech recognized"
                        else "The local speech model is missing. Ask a grown-up to check kiPhone."
                        if isinstance(exc, RuntimeError) and str(exc) == "Local speech model unavailable"
                        else "Your note is saved. It sends again once the connection is back.",
                        row["id"],
                    ),
                )
                db.commit()
            print("Job failed", type(exc).__name__, flush=True)
        finally:
            with lock:
                activities.pop(row["id"], None)


def caption_job():
    with lock:
        row = db.execute("""select n.id,n.wav from notes n join captions c on c.note=n.id
                            where c.state='pending' order by n.stamp limit 1""").fetchone()
    if not row:
        return False
    try:
        text = audio.words(row["wav"])
    except (ValueError, RuntimeError, OSError, subprocess.SubprocessError):
        text = ""
    with lock:
        if text:
            db.execute("update notes set body=? where id=? and body=''", (text, row["id"]))
        db.execute("update captions set state=? where note=?", ("done" if text else "unavailable", row["id"]))
        db.commit()
    return True


def caption_worker():
    while True:
        if not caption_job():
            time.sleep(0.5)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send(self, code, data, mime):
        self.send_response(code)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def jsonout(self, data, code=200):
        self.send(code, json.dumps(data).encode(), "application/json")

    def local(self):
        port = self.server.server_address[1]
        hosts = (f"localhost:{port}", f"127.0.0.1:{port}")
        return self.headers.get("Host") in hosts and self.headers.get("Origin", "") in (
            "",
            *("http://" + h for h in hosts),
        )

    def do_GET(self):
        if not self.local():
            return self.jsonout({"error": "Loopback only"}, 403)
        path = urlsplit(self.path).path
        if path == "/menu-icons.bin":
            return self.send(200, ctypes.string_at(core.radio_menu_icons(), core.radio_menu_icons_bytes()), "application/octet-stream")
        if path == "/family-faces.bin":
            return self.send(200, ctypes.string_at(core.radio_family_faces(), core.radio_family_faces_bytes()), "application/octet-stream")
        if path == "/eink-art.bin":
            return self.send(200, ctypes.string_at(core.radio_ink_art(), core.radio_ink_art_bytes()), "application/octet-stream")
        if path == "/paper-font.bin":
            return self.send(200, ctypes.string_at(core.radio_ink_font(), core.radio_ink_font_bytes()), "application/octet-stream")
        if path == "/api/health":
            return self.jsonout(dict(
                service="kiphone",
                handset="B31",
                display=[480, 800],
                controls=["talk", "up", "select", "down"],
                framebufferBytes=core.radio_paper_bytes(),
                ai="codex" if shutil.which("codex") else None,
                transcription=audio.MODEL.is_file() and bool(shutil.which("whisper-cli")),
                speech=bool(audio.speech_engine() and shutil.which("ffmpeg")),
                transport=env_setting("TRANSPORT", "local"),
            ))
        if path == "/api/state":
            with lock:
                global capture
                if capture and time.monotonic() - capture[2] > 37:
                    event(7)
                    capture = None
                    status("That took too long. Try again")
                snapshot = public()
            return self.jsonout(snapshot)
        if path.startswith("/audio/"):
            with lock:
                r = db.execute(
                    "select wav from notes where id=?", (path[7:],)
                ).fetchone()
            if r and r[0]:
                return self.send(200, r[0], "audio/wav")
        assets = {
            "/": ("index.html", "text/html; charset=utf-8"),
            "/style.css": ("style.css", "text/css"),
            "/art.js": ("art.js", "text/javascript"),
            "/app.js": ("app.js", "text/javascript"),
        }
        shared = {"paper.js": "text/javascript", "cad/layout.js": "text/javascript"}
        shared.update({"cad/" + name + ".webp": "image/webp" for name in ("front", "left", "right")})
        fonts = {"/fonts/instrument-sans.woff2", "/fonts/geist-mono.woff2"}
        if path in fonts:
            return self.send(200, (ROOT / "site/assets" / path[1:]).read_bytes(), "font/woff2")
        if path[1:] in shared:
            return self.send(200, (ROOT / "site/simulator" / path[1:]).read_bytes(), shared[path[1:]])
        if path in assets:
            f, t = assets[path]
            return self.send(200, (Path(__file__).parent / "web" / f).read_bytes(), t)
        self.jsonout({"error": "Not found"}, 404)

    def do_POST(self):
        if not self.local():
            return self.jsonout({"error": "Loopback only"}, 403)
        if (
            self.path not in ("/api/action", "/api/board")
            or self.headers.get_content_type() != "application/json"
        ):
            return self.jsonout({"error": "JSON actions only"}, 400)
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 1400000:
                raise ValueError("Voice note too large")
            p = json.loads(self.rfile.read(length))
            with lock:
                try:
                    if self.path == "/api/board":
                        result = exchange(db, p, newnote)
                    else:
                        extra = act(p)
                        result = dict(**public(), **extra)
                    db.commit()
                except Exception:
                    db.rollback()
                    raise
            wake.set()
            self.jsonout(result)
        except Exception as exc:
            self.jsonout({"error": str(exc)[:145]}, 400)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", default=18773, type=int)
    args = parser.parse_args()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    recover_jobs()
    for ask_worker in (False, True):
        for board in (False, True):
            threading.Thread(target=jobs, args=(ask_worker, board), daemon=True).start()
    for worker in (caption_worker, lambda: provider.run(db,lock)):
        threading.Thread(target=worker, daemon=True).start()
    print(f"kiPhone on http://127.0.0.1:{args.port}", flush=True)
    server.serve_forever()
