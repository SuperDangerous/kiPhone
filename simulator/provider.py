"""Optional WhatsApp delivery after a family voice note is durable in the mailbox."""

import hashlib
import hmac
import json
import os
import secrets
import time
import urllib.request
from urllib.error import HTTPError
import audio
import family
from paths import env_setting


def media(who, data):
    template = family.live_request(who, "")
    boundary = "pocket-" + secrets.token_hex(16)
    fields = [
        ('name="messaging_product"', b"whatsapp"),
        ('name="type"', b"audio/ogg"),
        (
            'name="file"; filename="message.ogg"\r\nContent-Type: audio/ogg; codecs=opus',
            data,
        ),
    ]
    body = b"".join(
        (
            "--"
            + boundary
            + "\r\nContent-Disposition: form-data; "
            + header
            + "\r\n\r\n"
        ).encode()
        + value
        + b"\r\n"
        for header, value in fields
    )
    request = urllib.request.Request(
        template.full_url.rsplit("/", 1)[0] + "/media",
        data=body + ("--" + boundary + "--\r\n").encode(),
        headers={
            "Authorization": template.get_header("Authorization"),
            "Content-Type": "multipart/form-data; boundary=" + boundary,
        },
    )
    with urllib.request.urlopen(request, timeout=25) as res:
        return json.load(res)["id"]


def once(db, lock):
    with lock:
        row = db.execute(
            """select n.id,n.who,n.wav,j.status,w.last_inbound from provider_jobs j
            join notes n on n.id=j.note left join service_windows w on w.who=n.who
            where j.status in ('pending','waiting for parent') and
            (j.status='pending' or w.last_inbound>?) order by n.stamp limit 1""",
            (time.time() - 86400,),
        ).fetchone()
        if not row:
            return False
        note, who, wav, _, last = row
        if not last or last <= time.time() - 86400:
            db.execute(
                "update provider_jobs set status='waiting for parent' where note=?",
                (note,),
            )
            db.commit()
            return True
        old = db.execute(
            "select provider from dispatch where note=?", (note,)
        ).fetchone()
        if old:
            db.execute(
                "update provider_jobs set status=? where note=?",
                ("accepted" if old[0] else "check receipt", note),
            )
            db.commit()
            return True
    sending = False
    try:
        attachment = media(who, audio.opus(wav))
        request = family.live_request(who, "", media_id=attachment, correlation=note)
        with lock:
            # A crash after submitting could leave the outcome unknown. Never blindly resend.
            db.execute("insert into dispatch values(?,NULL)", (note,))
            db.commit()
        sending = True
        receipt = family.submit(request)
        with lock:
            db.execute(
                "update dispatch set provider=? where note=? and provider is null",
                (receipt, note),
            )
            db.execute(
                "update provider_jobs set status='accepted' where note=? and status in ('pending','waiting for parent','check receipt')",
                (note,),
            )
            db.commit()
    except Exception as exc:
        status = "check receipt" if sending else "check provider setup"
        with lock:
            if isinstance(exc, HTTPError) and 400 <= exc.code < 500:
                if sending:
                    db.execute(
                        "delete from dispatch where note=? and provider is null",
                        (note,),
                    )
                status = "rejected"
            db.execute(
                "update provider_jobs set status=? where note=? and status in ('pending','waiting for parent','check receipt')",
                (status, note),
            )
            db.commit()
    return True


def run(db, lock):
    if env_setting("TRANSPORT") != "whatsapp":
        return
    while True:
        received = receive(db, lock)
        if not once(db, lock) and not received:
            time.sleep(1)


def signed(raw, signature, secret):
    return bool(secret) and hmac.compare_digest(
        "sha256=" + hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest(),
        signature,
    )


def webhook(db, payload, sender, contacts, now):
    """Process signed callback metadata. Only an actual inbound parent opens a window."""
    if payload.get("object") != "whatsapp_business_account" or not sender:
        return
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            if (
                change.get("field") != "messages"
                or value.get("metadata", {}).get("phone_number_id") != sender
            ):
                continue
            for msg in value.get("messages", []):
                who = contacts.get(msg.get("from"))
                stamp = int(msg.get("timestamp", "0"))
                mid = msg.get("id")
                if (
                    who
                    and isinstance(mid, str)
                    and 0 < len(mid) <= 512
                    and msg.get("type") in ("audio", "text")
                ):
                    key = "wa-" + hashlib.sha256(mid.encode()).hexdigest()
                    db.execute(
                        "insert or ignore into inbound_media values(?,?,?,'pending')",
                        (key, who, json.dumps(msg)),
                    )
                if who and now - 86400 < stamp <= now + 60:
                    db.execute(
                        """insert into service_windows values(?,?) on conflict(who) do update
                        set last_inbound=max(last_inbound,excluded.last_inbound)""",
                        (who, min(now, stamp)),
                    )
            levels = ("accepted", "sent", "delivered", "read")
            for status in value.get("statuses", []):
                new = status.get("status")
                if new not in (*levels, "failed"):
                    continue
                row = db.execute(
                    """select j.note,j.status,n.who from provider_jobs j join dispatch d on j.note=d.note
                              join notes n on n.id=j.note where d.provider=?""",
                    (status.get("id"),),
                ).fetchone()
                # A signed receipt can reconcile a lost HTTP response.
                opaque = status.get("biz_opaque_callback_data")
                if not row and isinstance(opaque, str) and status.get("id"):
                    candidate = db.execute(
                        """select j.note,j.status,n.who from provider_jobs j join notes n on n.id=j.note
                         join dispatch d on d.note=n.id where n.id=? and d.provider is null""",
                        (opaque,),
                    ).fetchone()
                    if (
                        candidate
                        and contacts.get(status.get("recipient_id")) == candidate[2]
                    ):
                        db.execute(
                            "update dispatch set provider=? where note=?",
                            (status["id"], opaque),
                        )
                        row = (candidate[0], "accepted", candidate[2])
                if not row or contacts.get(status.get("recipient_id")) != row[2]:
                    continue
                if row[1] in levels and (
                    (new == "failed" and row[1] not in ("delivered", "read"))
                    or (new in levels and levels.index(new) > levels.index(row[1]))
                ):
                    db.execute(
                        "update provider_jobs set status=? where note=?", (new, row[0])
                    )


def download(message):
    """Fetch a validated Meta audio object into a bounded buffer; leave the original voice intact."""
    from urllib.parse import urlsplit
    import re

    media_id = message.get("audio", {}).get("id", "")
    sender = env_setting("WA_SENDER", "")
    if not media_id.isdigit() or not sender.isdigit():
        raise ValueError("Invalid media reference")

    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args):
            return None

    opener = urllib.request.build_opener(NoRedirect())
    token = env_setting("WA_TOKEN")
    if token is None:
        raise KeyError("KIPHONE_WA_TOKEN")
    hdr = {"Authorization": "Bearer " + token}

    def read(url, limit):
        with opener.open(urllib.request.Request(url, headers=hdr), timeout=20) as res:
            data = res.read(limit + 1)
        if len(data) > limit:
            raise ValueError("Media exceeds handset limit")
        return data

    meta = json.loads(
        read(
            f"https://graph.facebook.com/v27.0/{media_id}?phone_number_id={sender}",
            16384,
        )
    )
    u = urlsplit(meta["url"])
    if (
        u.scheme != "https"
        or u.username
        or u.password
        or u.port not in (None, 443)
        or u.hostname not in ("lookaside.fbsbx.com", "lookaside.facebook.com")
    ):
        raise ValueError("Unrecognized media host")
    payload = read(meta["url"], 2_000_000)
    digest = meta.get("sha256", "")
    import base64

    checksum = hashlib.sha256(payload)
    if not (
        hmac.compare_digest(digest.lower(), checksum.hexdigest())
        or hmac.compare_digest(digest, base64.b64encode(checksum.digest()).decode())
    ):
        raise ValueError("Media checksum mismatch")
    return audio.import_voice(payload)


def receive(db, lock):
    with lock:
        row = db.execute(
            "select id,who,payload from inbound_media where status='pending' order by rowid limit 1"
        ).fetchone()
    if not row:
        return False
    note, who, raw = row
    try:
        msg = json.loads(raw)
        if msg["type"] == "audio":
            wav = download(msg)
            body = ""
        else:
            body = msg["text"]["body"].strip()[:700]
            wav = audio.voice(body)
        with lock:
            db.execute(
                """insert or ignore into notes(id,dir,who,state,body,wav,stamp)
                         values(?,'in',?,'delivered',?,?,?)""",
                (note, who, body, wav, time.time()),
            )
            if not body:
                db.execute(
                    "insert or ignore into captions values(?,'pending')", (note,)
                )
            db.execute("update inbound_media set status='done' where id=?", (note,))
            db.commit()
    except Exception:
        with lock:
            db.execute(
                "update inbound_media set status='check media' where id=?", (note,)
            )
            db.commit()
    return True
