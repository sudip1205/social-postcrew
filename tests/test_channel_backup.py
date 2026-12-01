"""The YouTube channel backup on the owner's drive (owner, 2026-12-01)."""
import json
import os
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock
from zoneinfo import ZoneInfo

from postcrew import channel_backup, cleanup, scheduler
from tests.helpers import TempWorkspace


class FakeYT:
    def __init__(self, metas):
        self.metas = metas
        self.asked = []

    def channel_stats(self):
        return {"id": "UC1", "title": "DiptoDive", "uploads": "UU1"}

    def uploads(self, playlist, limit=200):
        return [m["id"] for m in reversed(self.metas)]   # newest first, like YouTube

    def videos(self, ids):
        self.asked.append(list(ids))
        return [m for m in self.metas if m["id"] in ids]


META = [{"id": "aaa", "title": 'Old one: what "is" it?', "published_at": "2026-10-31T15:00:00Z", "description": "first", "tags": ["a"]},
        {"id": "bbb", "title": "Redis Isn't Just a Cache", "published_at": "2026-11-30T15:00:00Z", "description": "second", "tags": ["redis"],
         "thumbnail_max": "https://i.ytimg.com/vi/bbb/maxresdefault.jpg"}]


class BackupTests(unittest.TestCase):
    def setUp(self):
        self.drive = tempfile.mkdtemp(prefix="drive-")
        (Path(self.drive) / ".postcrew-archive").write_text("")

    def _ws(self, ws):
        cfg = ws.config()
        cfg["backup"] = {"dir": self.drive}
        ws.save_config(cfg)
        (ws.root / "media").mkdir(exist_ok=True)
        (ws.root / "media" / "p2.mp4").write_bytes(b"original" * 100)
        ws.add_history({"id": "p2", "platform": "youtube", "media": "media/p2.mp4", "youtube": {"video_id": "bbb"}})

    def test_every_video_gets_its_own_dated_folder_oldest_first_and_a_rerun_skips_them(self):
        with TempWorkspace() as ws:
            self._ws(ws)
            got = []
            dl = lambda vid, out: (got.append(vid), Path(out).write_bytes(b"downloaded"))
            thumbs = lambda url, out: Path(out).write_bytes(b"jpg")
            res = channel_backup.run(ws, client=FakeYT(META), log=lambda m: None, download=dl, fetch=thumbs)
            self.assertEqual(res["saved"], 2)
            names = sorted(os.listdir(self.drive))
            self.assertIn("Redis Isn't Just a Cache", " ".join(names))
            old = [n for n in names if n.endswith("what is it")]
            self.assertEqual(len(old), 1, names)   # no ":" or '"' (an SMB share refuses them)
            red = Path(self.drive) / next(n for n in names if "Redis" in n)
            self.assertEqual((red / "video.mp4").read_bytes(), b"original" * 100)   # the original file, not a download
            self.assertEqual(got, ["aaa"])   # only the video no longer on this computer is downloaded
            info = json.loads((red / "info.json").read_text())
            self.assertEqual((info["title"], info["tags"], info["description"]), ("Redis Isn't Just a Cache", ["redis"], "second"))
            self.assertTrue((red / "thumbnail.jpg").exists() and (red / "description.txt").exists())
            yt = FakeYT(META)
            again = channel_backup.run(ws, client=yt, log=lambda m: None, download=dl, fetch=thumbs)
            self.assertEqual((again["saved"], again["already"]), (0, 2))
            self.assertEqual(yt.asked, [])

    def test_a_missing_thumbnail_is_noted_and_a_failed_video_does_not_stop_the_rest(self):
        with TempWorkspace() as ws:
            self._ws(ws)

            def dl(vid, out):
                raise RuntimeError("private video")

            def nothumb(url, out):
                raise OSError("404")
            res = channel_backup.run(ws, client=FakeYT(META), log=lambda m: None, download=dl, fetch=nothumb)
            self.assertEqual((res["saved"], len(res["failed"])), (1, 1))
            red = Path(self.drive) / next(n for n in os.listdir(self.drive) if "Redis" in n)
            self.assertIn("add it as thumbnail.jpg", json.loads((red / "info.json").read_text())["note"])

    def test_nothing_happens_when_the_drive_is_not_mounted(self):
        with TempWorkspace() as ws:
            cfg = ws.config()
            cfg["backup"] = {"dir": str(Path(self.drive) / "not-there")}
            ws.save_config(cfg)
            self.assertIn("not mounted", channel_backup.run(ws, client=FakeYT(META))["skipped"])


class CleanupTests(unittest.TestCase):
    def test_an_original_stays_until_it_is_backed_up_and_unpublished_episodes_are_kept(self):
        with TempWorkspace() as ws:
            cfg = ws.config()
            cfg["backup"] = {"dir": "/somewhere"}
            ws.save_config(cfg)
            (ws.root / "media").mkdir(exist_ok=True)
            old = datetime(2026, 11, 1).timestamp()
            for n in ("p1.mp4", "p2.mp4"):
                f = ws.root / "media" / n
                f.write_bytes(b"x")
                os.utime(f, (old, old))
            ws.add_history({"id": "p1", "media": "media/p1.mp4", "youtube": {"video_id": "v1"}})
            ws.add_history({"id": "p2", "media": "media/p2.mp4", "youtube": {"video_id": "v2"}})
            ws.save_state("channel-backup", {"v1": "2026-11-01 One"})
            fac = Path(tempfile.mkdtemp(prefix="fac-")) / "episodes"
            for slug in ("done-ep", "busy-ep"):
                (fac / slug).mkdir(parents=True)
                (fac / slug / "script.json").write_text("{}")
                os.utime(fac / slug / "script.json", (old, old))
            ws.save_state("factory-plans", {"items": [{"id": "1", "slug": "done-ep", "state": "published"},
                                                      {"id": "2", "slug": "busy-ep", "state": "made"}]})
            cleanup.clean(ws, keep_days=2, factory=[fac])
            self.assertFalse((ws.root / "media" / "p1.mp4").exists())   # on the drive: gone from the lab
            self.assertTrue((ws.root / "media" / "p2.mp4").exists())    # not on the drive yet: kept
            self.assertFalse((fac / "done-ep").exists())
            self.assertTrue((fac / "busy-ep").exists())                 # not published yet: kept


class ScheduleTests(unittest.TestCase):
    def test_every_other_day_backs_up_first_then_cleans(self):
        with TempWorkspace() as ws:
            cfg = ws.config()
            cfg["cleanup"].update(every_days=2, time="03:30")
            cfg["backup"] = {"dir": "/mnt/x"}
            ws.save_config(cfg)
            tz = ZoneInfo(cfg["schedule"]["timezone"])
            calls, noop = [], (lambda *a, **k: None)
            for day in (1, 2, 3, 4, 5):
                scheduler.tick(ws, datetime(2026, 12, day, 4, 0, tzinfo=tz), runner=noop, publisher=noop, checker=noop, planner=noop,
                               engager=lambda *a: False, cleaner=lambda w: calls.append(("clean", day)),
                               backer=lambda w: calls.append(("backup", day)))
            self.assertEqual(calls, [("backup", 1), ("clean", 1), ("backup", 3), ("clean", 3), ("backup", 5), ("clean", 5)])


if __name__ == "__main__":
    unittest.main()
