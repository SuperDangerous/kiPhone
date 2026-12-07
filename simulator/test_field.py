"""Exercise the actual TLS mailbox, embedded encoder, provider receipts and offline fact source."""

import hashlib, hmac, io, json, math, os, secrets, ssl, struct, subprocess, tempfile, threading, time, unittest, urllib.request, wave
from pathlib import Path
from unittest.mock import patch

work = tempfile.TemporaryDirectory()
root = Path(work.name)
os.environ.update(KIPHONE_DATA=str(root / "relay"), KIPHONE_TRANSPORT="local")
import audio, facts, gateway, provider, server as s


def fixture():
    out = io.BytesIO()
    with wave.open(out, "wb") as f:
        f.setparams((1, 2, 16000, 0, "NONE", "NONE"))
        f.writeframes(
            b"".join(
                struct.pack("<h", round(9000 * math.sin(i * 0.12)))
                for i in range(31851)
            )
        )
    return out.getvalue()


class Field(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.voice = fixture()
        cls.tokens = {r: secrets.token_urlsafe(32) for r in ("handset", "Mom", "Dad")}
        cert = root / "test.pem"
        key = root / "test.key"
        subprocess.run(
            [
                "openssl",
                "req",
                "-new",
                "-x509",
                "-newkey",
                "rsa:2048",
                "-nodes",
                "-days",
                "1",
                "-subj",
                "/CN=localhost",
                "-addext",
                "subjectAltName=DNS:localhost",
                "-keyout",
                key,
                "-out",
                cert,
            ],
            capture_output=True,
            check=True,
        )
        cls.trust = ssl.create_default_context(cafile=str(cert))
        cls.srv = gateway.service("127.0.0.1", 0, cls.tokens, cert, key)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.url = "https://localhost:" + str(cls.srv.server_port)

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()

    def req(self, role, path, data=None):
        r = urllib.request.Request(
            self.url + path,
            data=data,
            headers={"Authorization": "Bearer " + self.tokens.get(role, "bad")},
        )
        try:
            with urllib.request.urlopen(r, context=self.trust, timeout=4) as res:
                return res.status, res.read(), res.headers
        except urllib.error.HTTPError as res:
            with res:
                return res.code, res.read(), res.headers

    def test_authenticated_voice_exchange(self):
        w = self.voice
        self.assertEqual(self.req("unknown", "/v1/family")[0], 401)
        for url in (self.url, self.url.replace("localhost", "127.0.0.1")):
            with self.assertRaises(urllib.error.URLError):
                urllib.request.urlopen(
                    url + "/v1/family",
                    context=None if url == self.url else self.trust,
                    timeout=3,
                )
        path = "/v1/outbox/q00000001-1.wav"
        for _ in range(2):
            self.assertEqual(self.req("handset", path, w)[0], 200)
        self.assertEqual(self.req("handset", path, w[:-2] + b"XX")[0], 409)
        with s.lock, s.db:
            s.db.execute(
                "update notes set state='delivered' where id like 'board-handset-%'"
            )
        mailbox = json.loads(self.req("Mom", "/v1/family")[1])
        self.assertEqual(len(mailbox), 1)
        self.assertEqual(self.req("Mom", "/v1/audio/" + mailbox[0]["id"])[1], w)
        self.assertEqual(self.req("Dad", "/v1/audio/" + mailbox[0]["id"])[0], 404)
        self.assertEqual(self.req("Dad", "/v1/inbox")[0], 404)
        for _ in range(2):
            self.assertEqual(self.req("Mom", "/v1/reply/abcdef", w)[0], 200)
        code, body, headers = self.req("handset", "/v1/inbox")
        self.assertEqual((code, body, headers["X-Sender"]), (200, w, "1"))
        ref = headers["X-Note"]
        self.assertEqual(self.req("handset", "/v1/inbox")[2]["X-Note"], ref)
        for path in ("stored", "stored", "heard", "heard"):
            self.assertEqual(
                self.req("handset", "/v1/" + path + "/" + ref, b"")[0], 200
            )
        self.assertEqual(self.req("handset", "/v1/inbox")[0], 204)
        self.assertEqual(json.loads(self.req("Mom", "/v1/family")[1])[0]["heard"], 1)

    def test_embedded_encoder_and_wire_formats(self):
        src = root / "encode.cpp"
        src.write_text("""
#include "voice_packet.h"
#include <stdio.h>
int main(){int16_t pcm[256];uint8_t out[132];int index=0;size_t n;
while((n=fread(pcm,2,256,stdin))) {size_t bytes=voice::encode(pcm,n,out,index);fwrite(out,1,bytes,stdout);} }
""")
        binary = root / "encode"
        subprocess.run(
            ["c++", "-std=c++17", "-I", s.ROOT / "firmware/include", src, "-o", binary],
            check=True,
        )
        w = self.voice
        raw = w[44:]
        count = len(raw) // 2
        wire = (
            b"LIMA"
            + struct.pack("<I", count)
            + subprocess.run(
                [binary], input=raw, capture_output=True, check=True
            ).stdout
        )
        decoded = audio.unpack_voice(wire)
        self.assertEqual(len(decoded), len(w))
        self.assertLess(len(wire), len(w) * 0.265)
        a = struct.unpack("<%dh" % count, raw)
        b = struct.unpack("<%dh" % count, decoded[44:])
        snr = 10 * math.log10(
            sum(x * x for x in a) / sum((x - y) ** 2 for x, y in zip(a, b))
        )
        self.assertGreater(snr, 28)
        for corrupt in (wire[:-1], wire + b"x", wire[:10] + b"\xff" + wire[11:]):
            with self.assertRaises(ValueError):
                audio.unpack_voice(corrupt)
        ogg = audio.opus(w)
        self.assertEqual(ogg[:4], b"OggS")
        self.assertLess(len(ogg), len(w) * 0.13)
        self.assertEqual(len(audio.import_voice(ogg)), len(w))
        print(
            f"{len(w)} PCM bytes, {len(wire)} embedded IMA bytes, {len(ogg)} Opus bytes; synthetic IMA SNR {snr:.1f} dB"
        )

    def test_whatsapp_window_and_receipt(self):
        now = time.time()
        note = "mock-provider"
        s.newnote(note, "out", "Dad", "delivered", "", self.voice)
        s.db.execute("insert into provider_jobs values(?,'pending')", (note,))
        s.db.commit()
        with (
            patch.object(provider, "media") as upload,
            patch.object(provider.family, "submit", return_value="receipt-a") as send,
            patch.object(provider.family, "live_request") as req,
        ):
            self.assertTrue(provider.once(s.db, s.lock))
            send.assert_not_called()

            def callback(messages=(), statuses=()):
                payload = {
                    "object": "whatsapp_business_account",
                    "entry": [
                        {
                            "changes": [
                                {
                                    "field": "messages",
                                    "value": {
                                        "metadata": {"phone_number_id": "test"},
                                        "messages": messages,
                                        "statuses": statuses,
                                    },
                                }
                            ]
                        }
                    ],
                }
                provider.webhook(s.db, payload, "test", {"1234": "Dad"}, now)
                s.db.commit()

            callback(
                [
                    {
                        "id": "inbound",
                        "from": "1234",
                        "timestamp": str(int(now)),
                        "type": "text",
                        "text": {"body": "Hi"},
                    }
                ]
            )

            def early_receipt(request):
                callback(
                    statuses=[
                        {
                            "id": "receipt-a",
                            "status": "delivered",
                            "recipient_id": "1234",
                            "biz_opaque_callback_data": note,
                        }
                    ]
                )
                return "receipt-a"

            send.side_effect = early_receipt
            upload.return_value = "media-id"
            self.assertTrue(provider.once(s.db, s.lock))
            req.assert_called_once_with(
                "Dad", "", media_id="media-id", correlation=note
            )
            send.assert_called_once()
            self.assertEqual(
                s.db.execute(
                    "select status from provider_jobs where note=?", (note,)
                ).fetchone()[0],
                "delivered",
            )
            for state in ("sent", "delivered", "read", "delivered"):
                callback(
                    statuses=[
                        {"recipient_id": "1234", "id": "receipt-a", "status": state}
                    ]
                )
            self.assertEqual(
                s.db.execute(
                    "select status from provider_jobs where note=?", (note,)
                ).fetchone()[0],
                "read",
            )
        raw = b"example"
        sig = "sha256=" + hmac.new(b"fixture", raw, hashlib.sha256).hexdigest()
        self.assertTrue(provider.signed(raw, sig, "fixture"))
        self.assertFalse(provider.signed(raw + b".", sig, "fixture"))

    def test_trusted_scope(self):
        self.assertEqual(
            facts.lookup("How many people live in Lyon, France?")[1]["scope"],
            "Lyon (commune 69123)",
        )
        self.assertIsNotNone(facts.clarify("What is the population of Paris Texas?"))
        self.assertIsNone(facts.clarify("Tell Mommy I arrived at school"))
        for question in (
            "What’s the population of Paris?",
            "How many people live in Paris, France?",
        ):
            answer, source = facts.lookup(question)
            self.assertIn("2023", answer)
            self.assertEqual(source["residents"], 2103778)
        for question in (
            "Tell Mom the population of Paris",
            "What is the population of Paris Texas?",
            "How many people live in Greater Paris?",
        ):
            self.assertIsNone(facts.lookup(question))


if __name__ == "__main__":
    unittest.main(verbosity=2)
