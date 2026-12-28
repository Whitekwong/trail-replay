"""Render a fictional course on a procedural landscape, without GPS files or a network."""

import argparse
import json
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument("output", type=Path)
parser.add_argument("--skill-dir", type=Path, default=root)
parser.add_argument("--music", type=Path)
args = parser.parse_args()
root = args.skill_dir.resolve()
sys.path.insert(0, str(root / "scripts"))
sys.path.insert(0, str(root / "runtime"))
import cv2
import numpy as np
from compose import deliver
from map import build
from render import renderer
from timeline import plan


def demo(out):
    if any(out.with_suffix(s).exists() for s in (".mp4", ".jpg")):
        raise SystemExit("请换一个新的文件名")
    if out.suffix != ".mp4":
        raise SystemExit("输出扩展名应为 .mp4")
    out.parent.mkdir(parents=True, exist_ok=True)
    cv2.setNumThreads(2)
    cfg = json.loads(
        (root / "assets/presets/mountain-fox.json").read_text(encoding="utf8")
    )
    cfg.update(
        name="松风",
        category="10K",
        source="DEMO",
        event="山野小狐",
        location="虚构路线",
        terrain_credit="PROCEDURAL DEMO",
        audio_mode="both" if args.music else "silent",
        music=str(args.music) if args.music else None,
        duration=17,
        resolution=[1280, 720],
        fps=24,
    )
    t = np.arange(3901)
    theta = t / t[-1] * 2 * np.pi
    radius = (
        1
        + 0.14 * np.sin(5 * theta)
        + 0.055 * np.sin(17 * theta)
        + 0.025 * np.cos(37 * theta)
    )
    u = 512 + 228 * radius * np.sin(theta)
    v = 512 - 133 * radius * np.cos(theta) + 39 * np.sin(2 * theta)
    rng = np.random.default_rng(24)
    z = np.zeros((1024, 1024), "f")
    for n in (5, 10, 20, 40, 80, 160, 320):
        z += cv2.resize(
            rng.normal(size=(n, n)).astype("f"), z.shape, interpolation=cv2.INTER_CUBIC
        ) * (500 / n**0.8)
    z -= z.min() - 65
    alt = z[np.rint(v).astype(int), np.rint(u).astype(int)]
    dist = np.r_[0, np.cumsum(np.hypot(np.diff(u), np.diff(v)))]
    gain = np.r_[
        0,
        np.cumsum(
            np.maximum(
                0, np.diff(cv2.GaussianBlur(alt.reshape(1, -1), (101, 1), 14)[0])
            )
        ),
    ]
    data = dict(
        T=t,
        clock=t,
        start=datetime(2026, 1, 1, 7, tzinfo=timezone.utc),
        elapsed=t[-1],
        D=10 * dist / dist[-1],
        alt=alt,
        speed=9.6 + 2 * np.sin(theta * 4),
        heart=144 - 12 * np.sin(theta * 3),
        avg_hr=144,
        has_alt=True,
        ascent=gain[-1],
        gain=gain,
        cp=[(1100, "CP1", "松林", "noodles"), (2800, "CP2", "山脊", "nap")],
    )
    with tempfile.TemporaryDirectory() as tmp:
        cfg["dem"] = str(Path(tmp) / "demo.npz")
        np.savez(cfg["dem"], dem=z, base=[0, 0], zoom=2)
        lat = np.degrees(np.arctan(np.sinh((1 - 2 * (v + 0.5) / 1024) * np.pi)))
        lon = (u + 0.5) / 1024 * 360 - 180
        land, xy = build(cfg, lat, lon)
    schedule = plan(cfg, data)
    frame, media = renderer(cfg, data, schedule, land, xy)
    print(deliver(frame, media, cfg, schedule, out))


if __name__ == "__main__":
    demo(args.output)
