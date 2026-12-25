import json
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "runtime"), str(ROOT / "scripts")]
import numpy as np
from markers import parse
from terrain import ground
from timeline import plan


class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.cfg = json.loads(
            (ROOT / "assets/presets/mountain-fox.json").read_text(encoding="utf8")
        )
        self.data = dict(
            start=datetime(2026, 1, 1, 23, 50, tzinfo=timezone.utc),
            elapsed=1000,
            clock=np.arange(1001),
            D=np.linspace(0, 5, 1001),
            cp=[],
        )

    def test_no_cp(self):
        schedule = plan(self.cfg, self.data)
        self.assertEqual([x[1] for x in schedule["acts"]], [5])
        self.assertTrue(np.all(np.diff(schedule["idx"]) >= 0))
        self.assertEqual(schedule["idx"][-1], 1000)

    def test_simultaneous_photos_and_cp(self):
        self.data["cp"] = [(200, "CP1", "test", None)]
        self.cfg.update(
            duration=30,
            media=[dict(path=__file__, seconds_at=200, action="noodles")] * 2,
        )
        schedule = plan(self.cfg, self.data)
        self.assertEqual(schedule["frames"], 900)
        self.assertEqual(schedule["acts"][0][1], 1)
        a, b = schedule["groups"]
        self.assertEqual(a[1], b[0])
        self.assertEqual(b[1], schedule["acts"][0][0])
        self.assertTrue(np.all(schedule["idx"][a[0] : b[1] + 60] == 200))

    def test_short_duration(self):
        with self.assertRaises(ValueError):
            plan(self.cfg | dict(duration=3), self.data)

    def test_rollover(self):
        raw = "Markers (1 marker)\n1. 00:10:12 — PHOTO (Hill) at location\n  Media: photo https://osssts.coros.com/demo.jpg"
        self.assertIn("2026-01-02", parse(raw, self.data["start"])[0][1]["time"])
        with self.assertRaises(ValueError):
            parse(raw.replace("osssts.coros.com", "example.org"), self.data["start"])

    def test_dem_coverage(self):
        with tempfile.TemporaryDirectory() as folder:
            f = Path(folder) / "sample.npz"
            np.savez(f, dem=np.zeros((10, 10)), base=[0, 0], zoom=12)
            with self.assertRaises(ValueError):
                ground(dict(dem=f), np.array([0.0]), np.array([0.0]))
