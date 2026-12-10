"""Offline regression suite. Uses an isolated database and the production C++ core."""

import os, tempfile, unittest, base64, io, wave
from unittest.mock import patch

temp = tempfile.TemporaryDirectory()
os.environ["KIPHONE_DATA"] = temp.name
import server as s
from board_api import exchange, tag
from board_bridge import exchange as charge
import family


def wav():
    buf = io.BytesIO()
    with wave.open(buf, "wb") as f:
        f.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        f.writeframes(b"\0" * 16000)
    return buf.getvalue()


class Radio(unittest.TestCase):
    def setUp(self):
        for table in ("notes", "board_received", "receipts", "settings", "recording_tickets"):
            s.db.execute("delete from " + table)
        s.db.commit()
        s.core.radio_restore(1, 0)
        s.capture = s.playing = None
        s.signal = True
        s.coverage = "good"
        s.registered = 0

    def act(self, **p):
        return s.act(p)

    def test_wrap_debounce_and_deadline(self):
        c = s.core
        self.assertEqual(c.radio_event(2, 0xFFFFFF00, 0), 1)
        self.assertEqual(c.radio_event(2, 0xFFFFFF05, 0), 0)
        self.assertEqual(c.radio_event(3, 0xFFFFFF10, 0), 3)
        c.radio_event(2, 0xFFFFFF00, 0)
        self.assertEqual(c.radio_event(7, 29744, 0), 2)
        self.assertEqual(c.radio_event(3, 29745, 0), 0)
        c.radio_event(4, 0xFFFFFF00, 0)
        self.assertEqual(c.radio_event(5, 500, 0), 6)
        self.assertEqual(c.radio_target(), 1)

    def test_menu_stop_after_playback_is_idempotent(self):
        s.newnote("voice", "in", "Dad", "delivered", "Hi", wav())
        self.act(action="listen", id="voice")
        self.assertEqual(s.playing, "voice")
        for _ in range(2):
            self.act(action="stop-playback", id="voice")
            self.assertIsNone(s.playing)
            self.assertEqual(s.core.radio_mode(), 1)
        self.assertEqual(s.public()["unread"], 1)

    def test_cellular_responses(self):
        ready = b"+CPIN: READY"
        for pin, reg, att, want in [
            (b"+CPIN: SIM PUK", 1, 1, 7),
            (b"+CME ERROR: 10\r", 0, 0, 3),
            (ready, 3, 0, 6),
            (ready, 2, 0, 4),
            (ready, 1, 0, 5),
            (ready, 5, 1, 2),
            (ready, 0, 0, 0),
        ]:
            self.assertEqual(
                s.core.radio_network(
                    pin, f"+CEREG: 0,{reg}".encode(), f"+CGATT: {att}".encode()
                ),
                want,
            )
        self.assertEqual(s.core.radio_network(ready, b"noise", b""), 1)

    def test_muted_recording_never_reaches_transcription(self):
        with patch("audio.subprocess.run") as transcriber:
            with self.assertRaisesRegex(ValueError, "No speech recognized"):
                s.audio.words(wav())
            transcriber.assert_not_called()

    def test_power_and_cancel(self):
        t = self.act(action="talk-down")["token"]
        self.act(action="power", on=False)
        with self.assertRaises(ValueError):
            self.act(action="talk-up", token=t, text="old recording")
        self.assertFalse(s.public()["notes"])
        self.act(action="play-down")
        self.act(action="play-up")
        self.assertEqual(s.core.radio_mode(), 0)

    def test_panel_clear_border_and_status_gauges(self):
        def pixels(state):
            raw = base64.b64decode(state["paper"])
            return {(x,y) for y in range(800) for x in range(480)
                    if raw[y*60 + x//8] & (128 >> (x%8))}
        s.registered = 0
        def header(region):
            return {p for p in pixels(s.public()) if p[1] < 90 and region(p[0])}
        self.act(action="battery", bars=0)
        # The battery is the rightmost mark; signal bars sit just left of it.
        empty = header(lambda x: x >= 375)
        self.act(action="battery", bars=4)
        self.assertEqual(len(header(lambda x: x >= 375) - empty), 4*6*9)  # Four cells of 2 x 3 dots.
        full = header(lambda x: 300 <= x < 375)
        self.act(action="signal", on=True, coverage="weak")
        s.registered = 0
        weak = header(lambda x: 300 <= x < 375)
        self.assertTrue(weak < full)
        for target in ("Dad", "Mom", "Ask"):
            self.act(action="target", who=target)
            for notice in ("", "Saved for signal", "A"*50):
                s.status(notice)
                self.assertTrue(all(30 <= x < 450 and 30 <= y < 770
                                    for x,y in pixels(s.public())))

    def test_hard_power_cut_keeps_ink(self):
        before = s.public()["paper"]
        self.act(action="power", on=False)
        self.assertEqual(s.public()["paper"], before)

    def test_portrait_stride_and_older_retained_screen(self):
        raw = base64.b64decode(s.public()["paper"])
        self.assertEqual(len(raw), 60 * 800)
        self.assertTrue(all(b == 0 for b in raw[:60*30]))
        self.act(action="power", on=False)
        s.save("retained_screen", base64.b64encode(bytes(19 * 296)).decode())
        self.assertEqual(len(base64.b64decode(s.public()["paper"])), len(raw))

    def test_durable_and_duplicate_acks(self):
        with patch.object(s.time, "monotonic", return_value=1):
            t = self.act(action="talk-down")["token"]
        with patch.object(s.time, "monotonic", return_value=3):
            self.act(action="talk-up", text="One", token=t)
            self.act(action="talk-up", text="One", token=t)
        self.assertEqual(s.db.execute("select count(*) from notes").fetchone()[0], 1)
        for _ in range(2):
            family.accept(s.db, family.outbound(t, "Dad"), t)
        self.assertEqual(s.db.execute("select count(*) from receipts").fetchone()[0], 1)

    def test_interrupted_upload_keeps_its_recipient_and_id(self):
        self.act(action="target", who="Mom")
        token = self.act(action="talk-down")["token"]
        # Simulate the delay and loss of volatile state at relay restart.
        s.db.execute("update recording_tickets set issued=issued-2")
        s.capture = None
        s.core.radio_restore(1, 0)
        other = self.act(action="talk-down")["token"]
        for _ in range(2):
            self.act(action="talk-up", token=token, recovery=True, text="At school")
        self.assertEqual(s.capture[0], other)
        notes = s.public()["notes"]
        self.assertEqual([(n["id"], n["who"]) for n in notes], [(token, "Mom")])
        self.assertEqual(self.act(action="cancel", token=other), {})
        with self.assertRaises(ValueError):
            self.act(action="talk-up", token=other, recovery=True, text="Cancelled")

    def test_play_oldest_unread_then_replay(self):
        for key in ("old", "new"):
            s.newnote(key, "in", "Mom", "delivered", key, wav())
        for action in ("play-down", "play-up"):
            self.act(action=action)
        self.assertEqual(s.playing, "old")
        self.act(action="play-error", id="old")
        self.assertEqual(s.public()["unread"], 2)
        for expected in ("old", "new", "new"):
            self.act(action="play-down")
            self.act(action="play-up")
            self.assertEqual(s.playing, expected)
            self.act(action="ended", id=expected)

    def test_select_plays_only_the_visible_conversation(self):
        for key, who in (("mom-a", "Mom"), ("dad-a", "Dad"), ("mom-b", "Mom")):
            s.newnote(key, "in", who, "delivered", key, wav())
        for who, expected in (("Ask", None), ("Dad", "dad-a"), ("Mom", "mom-a"),
                              ("Mom", "mom-b"), ("Dad", "dad-a"), ("Mom", "mom-b")):
            self.act(action="target", who=who)
            self.act(action="select-play")
            self.assertEqual(s.playing, expected)
            if expected:
                self.act(action="ended", id=expected)
        self.act(action="select-play")
        self.act(action="select-play")
        self.assertIsNone(s.playing)
        self.assertEqual(s.public()["unread"], 0)

    def test_bridge_after_ack_loss(self):
        data = wav()
        p = lambda action, **kw: exchange(
            s.db, dict(board="prototype", action=action, **kw), s.newnote
        )
        for _ in range(2):
            self.assertEqual(
                p("push", id="q00000001-1.wav", wav=base64.b64encode(data).decode())[
                    "ack"
                ],
                "q00000001-1.wav",
            )
        self.assertEqual(s.public()["notes"][0]["who"], "Mom")
        s.newnote("reply", "in", "Dad", "delivered", "Hi", data)
        self.assertEqual(p("pull")["tag"], tag("reply"))
        self.assertEqual(p("pull")["who"], "Dad")
        for _ in range(2):
            p("stored", id="reply")
        self.assertEqual(p("pull"), {})
        p("heard", id=tag("reply"))
        self.assertEqual(s.public()["unread"], 0)

    def test_usb_framing(self):
        data = wav()
        record = []

        class USB:
            def __init__(self):
                self.line = b""
                self.received = b""

            def write(self, b):
                if b == data:
                    self.received = b
                    self.line = b"OK"
                    return
                l = b.decode().strip()
                record.append(l)
                self.line = (
                    b"RADIO 2 1 0 -"
                    if l == "STATUS"
                    else f"NOTE q00000001-0.wav {len(data)}".encode()
                    if l == "FETCH"
                    else b"READY"
                    if l.startswith("PUT")
                    else b"OK"
                )

            def read(self, n):
                return data[:n]

            def readline(self):
                return self.line + b"\n"

        usb = USB()
        s.newnote("reply", "in", "Dad", "delivered", "Hi", data)
        charge(
            usb,
            lambda a, **kw: exchange(
                s.db, dict(board="usb1", action=a, **kw), s.newnote
            ),
        )
        self.assertEqual(usb.received, data)
        self.assertIn("ACK q00000001-0.wav", record)
        self.assertTrue(record[-1].endswith(" 0"))

    def test_live_transport_resolves_only_saved_contacts(self):
        import json

        with patch.dict(
            os.environ,
            {
                "KIPHONE_WA_SENDER": "1234",
                "KIPHONE_WA_TOKEN": "fixture",
                "KIPHONE_MOM_E164": "+12025550123",
            },
        ):
            request = family.live_request("Mom", "I arrived at school")
            self.assertTrue(request.full_url.endswith("/1234/messages"))
            self.assertEqual(json.loads(request.data)["to"], "12025550123")
            self.assertEqual(
                json.loads(request.data)["text"]["body"], "I arrived at school"
            )
            with self.assertRaises(KeyError):
                family.live_request("+12025550123", "Unknown")
        with patch.dict(os.environ, {}, clear=True), self.assertRaises(ValueError):
            family.live_request("Mom", "Hello")

    def test_menu_selects_contact_and_specific_inbox_note(self):
        self.act(action="target", who="Mom")
        self.assertEqual(s.public()["target"], "Mom")
        s.newnote("older", "in", "Dad", "delivered", "One", wav())
        s.newnote("requested", "in", "Mom", "delivered", "Two", wav())
        self.act(action="listen", id="requested")
        self.assertEqual(s.playing, "requested")
        self.act(action="ended", id="requested")
        self.assertEqual(s.public()["unread"], 1)

    def test_parent_allowlist(self):
        with self.assertRaises(ValueError):
            self.act(action="reply", who="Unknown", text="test", id="123456789012")
        p = family.local_reply("a", "Dad", "hi")
        p["entry"][0]["changes"][0]["value"]["messages"][0]["from"] = "unknown"
        self.assertEqual(list(family.incoming(p)), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
