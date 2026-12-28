import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "runtime"))
import cv2
from compose import audio_mode, deliver, music_brief, output_paths
from map import build
from parse_fit import read
from render import renderer
from timeline import plan


def jobs(cfg, out):
    """Resolve both orientations before rendering so a late name collision cannot split a set."""
    mode = cfg.get("orientation", "both")
    if mode not in ("both", "landscape", "portrait"):
        raise ValueError("orientation 应为 both、landscape 或 portrait")
    short, long = sorted(cfg["resolution"])
    result = []
    for direction, suffix, size in (
        ("landscape", "横屏", [long, short]),
        ("portrait", "竖屏", [short, long]),
    ):
        if mode not in ("both", direction):
            continue
        target = out.with_name(f"{out.stem}_{suffix}.mp4") if mode == "both" else out
        result.append((cfg | {"resolution": size, "orientation": direction}, target))
    return result


def preflight(variants):
    for cfg, target in variants:
        paths = output_paths(target, audio_mode(cfg))
        for file in [
            *paths.values(),
            target.with_suffix(".jpg"),
            target.with_suffix(".json"),
        ]:
            if file.exists():
                raise FileExistsError(f"目标已存在，请更换名称 {file}")


def produce(cfg, data, schedule, land, xy, out, preview=False):
    variants = jobs(cfg, out)
    if not preview:
        preflight(variants)
    for variant, target in variants:
        render_variant(variant, data, schedule, land, xy, target, preview)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("config", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args()
    out = args.output.resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.suffix.lower() != ".mp4":
        parser.error("输出应为 mp4")
    cfg = json.loads(
        (ROOT / "assets/presets/mountain-fox.json").read_text(encoding="utf8")
    )
    settings = Path.home() / ".config" / "trail-replay" / "settings.json"
    custom = {}
    if settings.is_file():
        custom = json.loads(settings.read_text(encoding="utf-8-sig"))
        allowed = {
            "fps",
            "resolution",
            "orientation",
            "photo_seconds",
            "video_seconds",
            "action_seconds",
            "duration",
            "audio_mode",
            "music_enabled",
            "music_style",
            "utc_offset",
            "seed",
        }
        if set(custom) - allowed:
            parser.error("个人设置包含不支持的键 " + str(sorted(set(custom) - allowed)))
        cfg.update(custom)
    activity = json.loads(args.config.read_text(encoding="utf-8-sig"))
    for layer in (custom, activity):
        if "audio_mode" in layer or "music_enabled" in layer:
            cfg["audio_mode"] = audio_mode(layer)
    cfg.update(activity)
    os.chdir(args.config.resolve().parent)
    if not cfg.get("name") or not cfg.get("fit"):
        parser.error("需要 name 和 fit")
    if (
        cfg["resolution"][0] * cfg["resolution"][1] <= 0
        or any(x % 2 for x in cfg["resolution"])
        or tuple(cfg["resolution"])
        not in [(1920, 1080), (1280, 720), (1080, 1920), (720, 1280)]
    ):
        parser.error("支持 1080p/720p 横屏或竖屏")
    if not isinstance(cfg["fps"], int) or not 10 <= cfg["fps"] <= 60:
        parser.error("fps 取 10–60 整数")
    cv2.setNumThreads(3)
    data = read(cfg)
    schedule = plan(cfg, data)
    land, xy = build(cfg, data["lat"], data["lon"])
    produce(cfg, data, schedule, land, xy, out, args.preview)


def render_variant(cfg, data, schedule, land, xy, out, preview):
    fps = cfg["fps"]
    summary = dict(
        name=cfg["name"],
        date=str(data["start"].date()),
        distance_km=float(data["D"][-1]),
        ascent_m=data["ascent"],
        elapsed_s=data["elapsed"],
        peak_m=float(data["alt"].max()) if data["has_alt"] else None,
        avg_hr=data["avg_hr"] or None,
        frames=schedule["frames"],
        fps=fps,
        resolution=cfg["resolution"],
        orientation=cfg["orientation"],
        duration_s=schedule["frames"] / fps,
        audio_mode=audio_mode(cfg),
        music_brief=music_brief(cfg, schedule) if audio_mode(cfg) != "silent" else None,
        actions=[
            dict(
                station=(data["cp"][j][1] + " " + data["cp"][j][2])
                if typ != 5
                else "终点",
                action=title,
                frame=int(a),
                count=schedule["actlen"],
            )
            for j, (a, typ, title) in enumerate(schedule["acts"])
        ],
        media=[
            dict(index=j + 1, kind=kind, frame=a, count=b - a)
            for a, b, j, kind in schedule["groups"]
        ],
    )
    print(json.dumps(summary, ensure_ascii=False), flush=True)
    frame, media = renderer(cfg, data, schedule, land, xy)
    if preview:
        for i in sorted(
            set(
                [0, schedule["frames"] - 1]
                + [a + schedule["actlen"] // 3 for a, _, _ in schedule["acts"]]
                + [(a + b) // 2 for a, b, _, _ in schedule["groups"]]
            )
        ):
            im = frame(i)
            im.thumbnail((960, 960))
            im.save(out.with_name(out.stem + f"-{i:05d}.jpg"), quality=91)
        media.close()
        return
    report = deliver(frame, media, cfg, schedule, out)
    summary.update(report)
    summary["music"] = "music" in report["videos"]
    summary["decoded_frames"] = schedule["frames"]
    out.with_suffix(".json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf8"
    )
    print("Verified", report["videos"])
    if "warning" in report:
        print(report["warning"], file=sys.stderr)


if __name__ == "__main__":
    main()
