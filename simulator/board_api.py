"""Idempotent transfer from the physical USB bench bridge."""

import base64, hashlib, re
import audio


def exchange(db, p, insert):
    device = str(p.get("board", ""))
    if not re.fullmatch("[a-zA-Z0-9_-]{1,32}", device):
        raise ValueError("Invalid board reference")
    action = p.get("action")
    note = str(p.get("id", ""))
    if action == "push":
        if not re.fullmatch(r"q[0-9a-f]{8}-[012]\.wav", note):
            raise ValueError("Invalid note ID")
        dest = ("Dad", "Mom", "Ask")[int(note[-5])]
        data = audio.canonical(base64.b64decode(p["wav"], validate=True))
        insert("board-" + device + "-" + note, "out", dest, "queued", "", data)
        return {"ack": note}
    if action == "heard":
        r = db.execute(
            "select id from board_received where board=? and tag=?", (device, note)
        ).fetchone()
        if r:
            db.execute("update notes set heard=1 where id=?", (r["id"],))
        return {"ok": True}
    if action == "stored":
        row = db.execute(
            "select id from notes where id=? and dir='in'", (note,)
        ).fetchone()
        if not row:
            raise ValueError("Unknown incoming note")
        db.execute(
            "insert or ignore into board_received values(?,?,?)",
            (device, note, tag(note)),
        )
        return {"ok": True}
    if action == "pull":
        r = db.execute(
            "select id,wav,who from notes where dir='in' and state='delivered' and heard=0 and id not in (select id from board_received where board=?) order by stamp limit 1",
            (device,),
        ).fetchone()
        if not r:
            return {}
        return {
            "id": r["id"],
            "tag": tag(r["id"]),
            "who": r["who"],
            "wav": base64.b64encode(audio.canonical(r["wav"])).decode(),
        }
    raise ValueError("Unknown bridge operation")


def tag(id):
    return hashlib.sha256(id.encode()).hexdigest()[:16]
