import base64
import io
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

import fitdecode
import numpy as np


def read(cfg):
    path = Path(cfg["fit"])
    data = path.read_bytes()
    if path.suffix.lower() == ".b64":
        data = base64.b64decode(data)
    records = []
    sessions = []
    with fitdecode.FitReader(
        io.BytesIO(data), check_crc=fitdecode.CrcCheck.RAISE
    ) as fit:
        for f in fit:
            if not isinstance(f, fitdecode.FitDataMessage) or f.name not in (
                "session",
                "record",
            ):
                continue
            r = {v.name: v.value for v in f.fields}
            if f.name == "session":
                sessions.append(r)
            elif r.get("timestamp"):
                records.append(
                    [
                        r["timestamp"].timestamp(),
                        r.get("position_lat"),
                        r.get("position_long"),
                        r.get("distance"),
                        r.get("enhanced_altitude", r.get("altitude")),
                        r.get("heart_rate"),
                        r.get("enhanced_speed", r.get("speed")),
                    ]
                )
    if len(sessions) > 1:
        raise ValueError("要使用单项运动 FIT，请先选择目标赛段")
    if len(records) < 2:
        raise ValueError("FIT 缺少轨迹")
    s = sessions[0] if sessions else {}
    a = np.array(records, float)
    a = a[np.unique(a[:, 0], return_index=True)[1]]
    start = s["start_time"].timestamp() if s.get("start_time") else a[0, 0]
    t = a[:, 0] - start
    elapsed = float(s.get("total_elapsed_time") or t[-1])
    if len(t) < 2 or elapsed <= 0 or abs(elapsed - t[-1]) > max(60, elapsed * 0.1):
        raise ValueError("请核对 FIT 计时与时间戳")
    zone = timezone(timedelta(hours=cfg["utc_offset"]))
    dt = datetime.fromtimestamp(start, zone)

    def clean(x, default=None):
        ok = np.isfinite(x)
        if not ok.any():
            if default is None:
                raise ValueError("FIT 缺少必要数据")
            return np.broadcast_to(default, t.shape).copy().astype(float)
        return np.interp(t, t[ok], x[ok])

    gps = a[:, 1:3] * 180 / 2**31
    gps[
        (np.abs(gps[:, 0]) > 85) | (np.abs(gps[:, 1]) > 180) | ~np.isfinite(gps).all(1)
    ] = np.nan
    lat, lon = [clean(q) for q in gps.T]
    if max(np.ptp(lat), np.ptp(lon)) < 1e-5:
        raise ValueError("没有足够的 GPS 轨迹")
    est = np.r_[
        0,
        np.cumsum(
            111195 * np.hypot(np.diff(lat), np.diff(lon) * np.cos(np.radians(lat[1:])))
        ),
    ]
    dist = np.maximum.accumulate(clean(a[:, 3], est))
    if dist[-1] <= 0:
        dist = est
    dist *= float(s.get("total_distance") or dist[-1]) / dist[-1]
    alt = clean(a[:, 4], 0)
    heart = clean(np.where(a[:, 5] > 0, a[:, 5], np.nan), 0)
    speed = clean(a[:, 6], np.gradient(dist, t))
    laps = []
    if cfg.get("laps"):
        groups = json.loads(Path(cfg["laps"]).read_text(encoding="utf-8-sig"))[
            "lapGroups"
        ]
        laps = next(
            (g["laps"] for g in groups if any(r["mode"] == 28 for r in g["laps"])), []
        )
    cp = []
    clock = 0
    for row in laps:
        if row["mode"] not in (28, 29):
            continue
        clock += row["time"]
        name = (row.get("name") or "").strip()
        if (
            row["mode"] == 28
            and name.lower() not in ("终点", "finish", "fin")
            and clock < elapsed - 2
        ):
            cp.append({"seconds": clock, "name": name})
    points = []
    for j, item in enumerate(cfg.get("checkpoints", cp)):
        name = item.get("name", "")
        match = re.match(r"(?i)^CP\s*(\d+)\s*", name)
        label = "CP" + (match[1] if match else str(j + 1))
        if not 0 <= item["seconds"] < elapsed:
            raise ValueError("CP 时间超出活动")
        points.append(
            (
                min(len(t) - 1, int(np.searchsorted(t, item["seconds"]))),
                label,
                name[match.end() :] if match else name,
                item.get("action"),
            )
        )
    up = np.r_[0, np.cumsum(np.maximum(0, np.diff(alt)))]
    ascent = s.get("total_ascent")
    if ascent is None:
        ascent = up[-1] if np.isfinite(a[:, 4]).any() else None
    gain = (up / up[-1] if up[-1] else dist / dist[-1]) * (ascent or 0)
    return dict(
        T=np.arange(len(t)),
        clock=t,
        start=dt,
        elapsed=elapsed,
        lat=lat,
        lon=lon,
        D=dist / 1000,
        alt=alt,
        heart=heart,
        speed=speed * 3.6,
        avg_hr=s.get("avg_heart_rate") or round(heart.mean()),
        has_alt=bool(np.isfinite(a[:, 4]).any()),
        gain=gain,
        ascent=ascent,
        cp=sorted(points, key=lambda p: p[0]),
    )
