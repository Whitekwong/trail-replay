import sys
import tempfile
import unittest
import wave
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "runtime"), str(ROOT / "scripts")]
import numpy as np
from compose import audio_mode, deliver, music_brief, output_paths
from PIL import Image


class MusicTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.out = Path(self.temp.name) / "测试.mp4"
        self.cfg = dict(fps=10, resolution=[128, 72], event="越野跑")
        self.plan = dict(frames=30, acts=[(10, 5, "完赛领奖")], actlen=10, groups=[])
        self.calls = []
        self.media = SimpleNamespace(counts=[], close=lambda: None)

    def frame(self, i):
        self.calls.append(i)
        return Image.fromarray(
            np.tile(np.arange(128, dtype="uint8") * 2, (72, 1))
        ).convert("RGB")

    def tone(self, silent=False):
        path = self.out.with_suffix(".wav")
        with wave.open(str(path), "wb") as w:
            w.setparams((1, 2, 16000, 0, "NONE", ""))
            w.writeframes(
                (np.sin(np.arange(16000) * 0.09) * (0 if silent else 2500))
                .astype("<i2")
                .tobytes()
            )
        self.cfg["music"] = str(path)

    def test_dual_render_once(self):
        self.tone()
        result = deliver(self.frame, self.media, self.cfg, self.plan, self.out)
        self.assertEqual(self.calls, list(range(30)))
        self.assertEqual(set(result["videos"]), {"silent", "music"})
        self.assertTrue(result["identical_video"])
        self.assertTrue((self.out.parent / "测试_无音乐版.mp4").exists())
        self.assertTrue((self.out.parent / "测试_运动配乐版.mp4").exists())

    def test_missing_and_silent_track(self):
        self.tone(True)
        for name in ("quiet", "missing"):
            if name == "missing":
                self.cfg.pop("music")
            result = deliver(
                self.frame,
                self.media,
                self.cfg,
                self.plan,
                self.out.with_name(name + ".mp4"),
            )
            self.assertEqual(list(result["videos"]), ["silent"])
            self.assertIn("warning", result)
            self.assertFalse(self.out.with_name(name + "_运动配乐版.mp4").exists())

    def test_existing_file(self):
        protected = self.out.with_name("测试_运动配乐版.mp4")
        protected.write_bytes(b"mine")
        with self.assertRaises(FileExistsError):
            deliver(self.frame, self.media, self.cfg, self.plan, self.out)
        self.assertFalse(self.calls)
        self.assertEqual(protected.read_bytes(), b"mine")

    def test_modes(self):
        self.assertEqual(audio_mode({}), "both")
        self.assertEqual(audio_mode({"music_enabled": False}), "silent")
        self.assertEqual(audio_mode({"music_enabled": True}), "music")
        self.assertEqual(output_paths(self.out, "silent"), {"silent": self.out})
        self.tone()
        for mode in ("silent", "music"):
            self.cfg["audio_mode"] = mode
            r = deliver(
                self.frame,
                self.media,
                self.cfg,
                self.plan,
                self.out.with_name(mode + ".mp4"),
            )
            self.assertEqual(list(r["videos"]), [mode])
        with self.assertRaises(ValueError):
            audio_mode({"audio_mode": "other"})

    def test_brief(self):
        a = music_brief(self.cfg, self.plan)
        b = music_brief(self.cfg | {"event": "徒步"}, self.plan)
        self.assertNotEqual(a, b)
        self.assertIn("1.0", a)
        self.assertNotIn("测试", a)
