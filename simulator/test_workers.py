"""Family traffic stays independent during a slow AI answer or when the simulator is off."""

import os, tempfile, time, threading, unittest
from unittest.mock import patch

tmp = tempfile.TemporaryDirectory()
os.environ.update(KIPHONE_DATA=tmp.name, KIPHONE_TRANSPORT="local")
import server as s
from test_radio import wav


def wait(query, seconds=8):
    until = time.monotonic() + seconds
    while time.monotonic() < until:
        with s.lock:
            row = s.db.execute(query).fetchone()
        if row:
            return row
        time.sleep(0.05)
    raise AssertionError(query)


class Workers(unittest.TestCase):
    def test_independence_restart_and_source(self):
        s.core.radio_restore(1, 0)
        s.registered = 0
        started, release = threading.Event(), threading.Event()
        data = wav()

        def slow(*args):
            started.set()
            release.wait(10)
            return "answer", "Clouds hold water."

        transferring = threading.Event()
        take_transfer = s.transfer

        def held_transfer(row, total):
            if row["id"] == "browser-sending":
                transferring.set()
                release.wait(10)
            else:
                take_transfer(row, total)

        with (
            patch.object(s, "transfer", side_effect=held_transfer),
            patch.object(s.router, "interpret", side_effect=slow),
            patch.object(s.audio, "voice", return_value=data),
        ):
            with s.lock, s.db:
                s.newnote(
                    "board-test-question",
                    "out",
                    "Ask",
                    "queued",
                    "Why are clouds white?",
                    data,
                )
                s.newnote("browser-sending", "out", "Dad", "queued", "", data)
            for ask_worker in (False, True):
                for board in (False, True):
                    threading.Thread(
                        target=s.jobs, args=(ask_worker, board), daemon=True
                    ).start()
            self.assertTrue(transferring.wait(4))
            with s.lock:
                s.core.radio_restore(0, 0)
            self.assertTrue(started.wait(4))
            with s.lock, s.db:
                s.newnote("board-test-family", "out", "Mom", "queued", "", data)
            self.assertEqual(
                wait(
                    "select wav from notes where id='board-test-family' and state='delivered'"
                )[0],
                data,
            )
            release.set()
            wait(
                "select 1 from notes where id='ask-board-test-question' and state='delivered'"
            )
            with s.lock, s.db:
                s.newnote(
                    "board-population",
                    "out",
                    "Ask",
                    "queued",
                    "What's the population of Paris?",
                    data,
                )
            wait(
                "select 1 from notes where id='ask-board-population' and state='delivered'"
            )
            self.assertIsNotNone(
                wait("select source from fact_sources where note='board-population'")
            )


if __name__ == "__main__":
    unittest.main()
