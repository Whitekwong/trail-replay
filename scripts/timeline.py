import random
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

ACTIONS = ["chicken", "noodles", "water", "nap", "tired", "medal"]
LABELS = ["大口啃鸡腿", "捧碗嗦面", "喝水补给", "坐下打盹", "累趴再出发", "完赛领奖"]


def plan(cfg, data):
    fps = cfg["fps"]
    t = data["clock"]
    dist = data["D"]
    cps = data["cp"]
    event = []
    hints = {}
    for j, m in enumerate(cfg["media"]):
        path = Path(m["path"])
        if not path.is_file():
            raise FileNotFoundError(path)
        seconds = m.get("seconds_at")
        if seconds is None:
            when = datetime.fromisoformat(m["time"])
            if not when.tzinfo:
                raise ValueError("实拍时间需要时区")
            seconds = (when - data["start"]).total_seconds()
        if not -60 <= seconds <= data["elapsed"] + 60:
            raise ValueError(f"请核对素材时区和时间 {path.name}")
        i = min(len(t) - 1, int(np.searchsorted(t, seconds)))
        if seconds >= data["elapsed"] - 5:
            i = len(t) - 1
        video = path.suffix.lower() in (".mov", ".m4v", ".mp4", ".avi", ".mkv", ".webm")
        span = cfg["photo_seconds"]
        if video:
            cap = cv2.VideoCapture(str(path))
            rate = cap.get(cv2.CAP_PROP_FPS)
            available = cap.get(cv2.CAP_PROP_FRAME_COUNT) / (rate or 1)
            cap.release()
            trim = float(m.get("trim", 0))
            if trim < 0 or rate <= 0 or available <= trim:
                raise ValueError(f"视频时间无效 {path.name}")
            span = min(available - trim, m.get("seconds", cfg["video_seconds"]))
        if span <= 0:
            raise ValueError("素材时长必须为正")
        event.append((i, "video" if video else "photo", j, max(1, round(span * fps))))
        if cps and m.get("action"):
            k = min(range(len(cps)), key=lambda k: abs(t[cps[k][0]] - seconds))
            if abs(t[cps[k][0]] - seconds) <= 1800:
                hints[k] = m["action"]
    rng = random.Random(
        cfg["seed"] if cfg["seed"] is not None else data["start"].timestamp()
    )
    pool = []
    prev = None
    length = round(cfg["action_seconds"] * fps)
    if length < 1:
        raise ValueError("补给时长必须为正")
    for k, (i, _, _, explicit) in enumerate(cps):
        hint = explicit or hints.get(k)
        if not pool:
            pool = list(range(5))
        if hint:
            kind = ACTIONS[:5].index(hint)
        else:
            kind = rng.choice(
                [n for n in pool if n != prev] or [n for n in range(5) if n != prev]
            )
        if kind in pool:
            pool.remove(kind)
        prev = kind
        event.append((i, "action", kind, length))
    event.append((len(t) - 1, "action", 5, length))
    event.sort(key=lambda x: x[0])
    intro = round(1.5 * fps)
    end = round(1.6 * fps)
    fixed = intro + end + sum(e[3] for e in event)
    travel = (
        round(fps * min(60, 18 + dist[-1] * 0.32))
        if cfg["duration"] == "auto"
        else round(cfg["duration"] * fps) - fixed
    )
    if travel < fps * 5:
        raise ValueError(f"请将时长增加至 {(fixed / fps + 5):.1f} 秒以上或减少素材")
    base = (
        np.rint(
            travel * (0.78 * dist / dist[-1] + 0.22 * (t - t[0]) / (t[-1] - t[0]))
        ).astype(int)
        + intro
    )
    offset = 0
    groups = []
    acts = []
    keys = [(0, 0), (intro, 0)]
    timeline = base.copy()
    for i, kind, n, count in event:
        a = int(base[i] + offset)
        keys.extend([(a, i), (a + count, i)])
        if kind == "action":
            acts.append((a, n, LABELS[n]))
        else:
            groups.append((a, a + count, n, kind))
        offset += count
        timeline[i + 1 :] += count
    frames = travel + fixed
    indices = np.interp(np.arange(frames), *np.array(keys).T)
    return dict(
        idx=indices,
        groups=groups,
        acts=acts,
        frames=frames,
        actlen=length,
        timeline=timeline / fps,
        finishAt=timeline[-1] / fps,
    )
