"""TLS family mailbox for one handset and its two parents. The simulator stays loopback-only."""

import argparse
import hashlib
import hmac
import json
import os
import re
import secrets
import ssl
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
import audio
import family
import provider
import server as radio
from board_api import tag

MAX_AUDIO = 960128
NOTE = re.compile(r"q[0-9a-f]{8}-[012]\.wav")
TOKEN_ID = re.compile(r"[A-Za-z0-9_-]{1,64}")


def provision(path):
    with os.fdopen(
        os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w"
    ) as f:
        json.dump(
            {role: secrets.token_urlsafe(32) for role in ("handset", "Mom", "Dad")},
            f,
            indent=2,
        )


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, code, body=b"", kind="application/json", headers=()):
        if isinstance(body, (list, dict)):
            body = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        for k, v in headers:
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def principal(self):
        raw = self.headers.get("Authorization", "")
        for role, token in self.server.tokens.items():
            if hmac.compare_digest(raw.encode(), ("Bearer " + token).encode()):
                return role
        return None

    def execute(self):
        method = self.command
        parsed = urlsplit(self.path)
        route = parsed.path
        if route == "/family" and method == "GET":
            return self.reply(
                200,
                (Path(__file__).parent / "web/family.html").read_bytes(),
                "text/html; charset=utf-8",
            )
        if route == "/v1/whatsapp" and method == "GET":
            q = parse_qs(parsed.query)
            verify = os.environ.get("POCKET_WA_VERIFY", "")
            if (
                verify
                and q.get("hub.mode") == ["subscribe"]
                and hmac.compare_digest(q.get("hub.verify_token", [""])[0], verify)
            ):
                return self.reply(
                    200, q.get("hub.challenge", [""])[0].encode(), "text/plain"
                )
            return self.reply(403)
        role = self.principal()
        if not role and route != "/v1/whatsapp":
            return self.reply(401)
        data = b""
        if method == "POST":
            n = int(self.headers.get("Content-Length", "0"))
            if not 0 <= n <= MAX_AUDIO:
                return self.reply(413)
            data = self.rfile.read(n)
            if len(data) != n:
                return self.reply(400)
        with radio.lock, radio.db:
            db = radio.db
            if route == "/v1/whatsapp" and method == "POST":
                if not provider.signed(
                    data,
                    self.headers.get("X-Hub-Signature-256", ""),
                    os.environ.get("POCKET_WA_SECRET", ""),
                ):
                    return self.reply(403)
                contacts = {
                    number[1:]: who
                    for who in family.CONTACTS
                    if (number := family.contact_number(who))
                }
                provider.webhook(
                    db,
                    json.loads(data),
                    os.environ.get("POCKET_WA_SENDER", ""),
                    contacts,
                    time.time(),
                )
                db.commit()
                return self.reply(200)
            if role == "handset":
                name = route.removeprefix("/v1/outbox/")
                if (
                    method == "POST"
                    and route.startswith("/v1/outbox/")
                    and NOTE.fullmatch(name)
                ):
                    wav = audio.unpack_voice(data)
                    dest = ("Dad", "Mom", "Ask")[int(name[-5])]
                    key = "board-handset-" + name
                    existing = db.execute(
                        "select wav from notes where id=?", (key,)
                    ).fetchone()
                    if existing and existing[0] != wav:
                        return self.reply(409)
                    radio.newnote(key, "out", dest, "queued", "", wav)
                    db.commit()
                    radio.wake.set()
                    return self.reply(200, {"ack": name}, headers=[("X-Note", name)])
                if method == "GET" and route == "/v1/inbox":
                    row = db.execute("""select id,who,wav from notes where dir='in' and state='delivered' and heard=0
                        and id not in(select id from board_received where board='handset') order by stamp limit 1""").fetchone()
                    if not row:
                        return self.reply(204)
                    return self.reply(
                        200,
                        audio.canonical(row["wav"]),
                        "audio/wav",
                        [
                            ("X-Note", tag(row["id"])),
                            ("X-Sender", str(radio.TARGETS.index(row["who"]))),
                        ],
                    )
                match = re.fullmatch(r"/v1/(stored|heard)/([0-9a-f]{16})", route)
                if method == "POST" and match:
                    verb, ref = match.groups()
                    if verb == "stored":
                        db.create_function("note_tag", 1, tag)
                        row = db.execute(
                            "select id from notes where dir='in' and note_tag(id)=?",
                            (ref,),
                        ).fetchone()
                        if not row:
                            return self.reply(404)
                        db.execute(
                            "insert or ignore into board_received values('handset',?,?)",
                            (row[0], ref),
                        )
                    else:
                        cur = db.execute(
                            """update notes set heard=1 where id in(select id from board_received
                                       where board='handset' and tag=?)""",
                            (ref,),
                        )
                        if not cur.rowcount:
                            return self.reply(404)
                    db.commit()
                    return self.reply(200, {"ack": ref})
            if role in ("Dad", "Mom"):
                if method == "GET" and route == "/v1/me":
                    return self.reply(200, {"who": role})
                if method == "GET" and route == "/v1/family":
                    rows = db.execute(
                        """select id,dir,body,stamp,heard,state from notes where who=?
                          and (dir='in' or state='delivered') order by stamp desc limit 100""",
                        (role,),
                    )
                    return self.reply(200, [dict(r) for r in rows])
                if method == "GET" and route.startswith("/v1/audio/"):
                    r = db.execute(
                        """select wav from notes where who=? and id=? and
                         (dir='in' or state='delivered')""",
                        (role, route[len("/v1/audio/") :]),
                    ).fetchone()
                    return (
                        self.reply(200, r[0], "audio/wav")
                        if r and r[0]
                        else self.reply(404)
                    )
                mid = route.removeprefix("/v1/reply/")
                if (
                    method == "POST"
                    and route.startswith("/v1/reply/")
                    and TOKEN_ID.fullmatch(mid)
                ):
                    wav = (
                        audio.canonical(data)
                        if data.startswith(b"RIFF")
                        else audio.import_voice(data)
                    )
                    key = "parent-" + role + "-" + mid
                    old = db.execute(
                        "select wav from notes where id=?", (key,)
                    ).fetchone()
                    if old and old[0] != wav:
                        return self.reply(409)
                    radio.newnote(key, "in", role, "delivered", "", wav)
                    db.execute(
                        "insert or ignore into captions values(?,'pending')", (key,)
                    )
                    db.commit()
                    return self.reply(200, {"ack": mid})
        self.reply(404)

    def handle_api(self):
        try:
            self.execute()
        except (ValueError, KeyError, EOFError, TypeError):
            self.reply(400)
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception:
            self.reply(400)

    do_POST = do_GET = handle_api


def service(host, port, tokens, cert, key):
    if (
        set(tokens) != {"Mom", "Dad", "handset"}
        or len(set(tokens.values())) != 3
        or any(len(v) < 32 for v in tokens.values())
    ):
        raise ValueError("Distinct provisioned credentials required")
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    ctx.load_cert_chain(cert, key)
    http = ThreadingHTTPServer((host, port), Handler)
    http.tokens = tokens
    http.socket = ctx.wrap_socket(http.socket, server_side=True)
    return http


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--credentials", type=Path, required=True)
    cli.add_argument("--init", action="store_true")
    cli.add_argument("--cert")
    cli.add_argument("--key")
    cli.add_argument("--bind", default="127.0.0.1")
    cli.add_argument("--port", type=int, default=18776)
    args = cli.parse_args()
    if args.init:
        provision(args.credentials)
    else:
        if args.credentials.stat().st_mode & 0o077:
            cli.error("Credentials must be private (0600)")
        service(
            args.bind,
            args.port,
            json.loads(args.credentials.read_text()),
            args.cert,
            args.key,
        ).serve_forever()
