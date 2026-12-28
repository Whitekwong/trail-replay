import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "runtime"), str(ROOT / "scripts")]
import numpy as np
from compose import output_paths
from render import portrait_camera
from replay import jobs, preflight


class OrientationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name) / "松风.mp4"
        self.cfg = {"resolution": [1920, 1080], "audio_mode": "both"}

    def test_default_four(self):
        variants = jobs(self.cfg, self.out)
        self.assertEqual(
            [job["resolution"] for job, _ in variants], [[1920, 1080], [1080, 1920]]
        )
        paths = [
            p.name
            for job, target in variants
            for p in output_paths(target, job["audio_mode"]).values()
        ]
        self.assertEqual(
            paths,
            [
                "松风_横屏_无音乐版.mp4",
                "松风_横屏_运动配乐版.mp4",
                "松风_竖屏_无音乐版.mp4",
                "松风_竖屏_运动配乐版.mp4",
            ],
        )

    def test_single_and_hd(self):
        for mode, size in (("portrait", [720, 1280]), ("landscape", [1280, 720])):
            ((cfg, out),) = jobs(
                self.cfg | dict(resolution=[720, 1280], orientation=mode), self.out
            )
            self.assertEqual(cfg["resolution"], size)
            self.assertEqual(out, self.out)
        with self.assertRaises(ValueError):
            jobs(self.cfg | {"orientation": "horizontal"}, self.out)

    def test_preflight_across_formats(self):
        self.out.with_name("松风_竖屏_无音乐版.mp4").touch()
        with self.assertRaises(FileExistsError):
            preflight(jobs(self.cfg, self.out))
        self.assertEqual(len(list(self.out.parent.iterdir())), 1)

    def test_portrait_route_and_fox_bounds(self):
        for dx, dy in [(650, 2600), (1800, 600), (1500, 1500)]:
            xy = np.array([[0, 0], [dx, 0], [0, dy], [dx, dy]], float)
            for i in range(4):
                scale, origin = portrait_camera(xy, i, xy[i], 0, 0, 0, 0)
                bounds = xy * scale + origin
                self.assertTrue(
                    np.all(bounds >= [50, 300]) and np.all(bounds <= [904, 952])
                )
                course = np.roll(xy, i, axis=0)
                scale, origin = portrait_camera(course, -1, course[-1], 0, 0, 1, 1)
                bounds = course * scale + origin
                self.assertTrue(
                    np.all(bounds >= [50, 300]) and np.all(bounds <= [904, 952])
                )
                for panel in (0, 1):
                    scale, origin = portrait_camera(xy, i, xy[i], 1, panel, 1, 0)
                    x, y = xy[i] * scale + origin
                    self.assertTrue(
                        170 <= x <= (320 if panel else 775) and 570 <= y <= 910
                    )
