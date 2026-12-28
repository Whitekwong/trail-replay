import subprocess
import tempfile
from pathlib import Path

import imageio_ffmpeg
from verify import verify, video_hash


def render_once(frame, media, cfg, plan, target):
    fps = cfg["fps"]
    total = plan["frames"]
    length = total / fps
    cmd = [
        imageio_ffmpeg.get_ffmpeg_exe(),
        "-loglevel",
        "error",
        "-n",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "%dx%d" % tuple(cfg["resolution"]),
        "-r",
        str(fps),
        "-i",
        "-",
    ]
    cmd += ["-an"]
    cmd += [
        "-vf",
        "scale=out_color_matrix=bt709",
        "-colorspace",
        "bt709",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-c:v",
        "libx264",
        "-threads",
        "5",
        "-preset",
        "veryfast",
        "-crf",
        "16",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        "-t",
        str(length),
        str(target),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        try:
            for i in range(total):
                im = frame(i)
                proc.stdin.write(im.tobytes())
                if i % 200 == 0:
                    print(i, "/", total, flush=True)
            proc.stdin.close()
            if proc.wait():
                raise RuntimeError("编码失败")
        finally:
            media.close()
            if proc.poll() is None:
                proc.kill()
    for a, b, j, _ in plan["groups"]:
        if media.counts[j] != b - a:
            raise ValueError("素材帧数不符")


def audio_mode(cfg):
    if "audio_mode" in cfg:
        mode = cfg["audio_mode"]
        if mode not in ("both", "music", "silent"):
            raise ValueError("audio_mode 应为 both、music 或 silent")
        return mode
    if "music_enabled" in cfg:
        if not isinstance(cfg["music_enabled"], bool):
            raise ValueError("music_enabled 需要布尔值")
        return "music" if cfg["music_enabled"] else "silent"
    return "both"


def output_paths(out, mode):
    if mode != "both":
        return {mode: out}
    return {
        "silent": out.with_name(out.stem + "_无音乐版.mp4"),
        "music": out.with_name(out.stem + "_运动配乐版.mp4"),
    }


def music_brief(cfg, plan):
    event = cfg.get("event", "")
    if "徒步" in event or "登山" in event:
        style = "徒步 · 96–112 BPM，木吉他、手鼓与开阔弦乐，步伐从容"
    elif "越野" in event:
        style = "越野跑 · 136–148 BPM，弹性贝斯、清晰鼓点与明亮吉他，体现山野起伏"
    else:
        style = "跑步 · 144–160 BPM，稳定底鼓、合成器和有弹性的低音，突出步频"
    fps = cfg["fps"]
    cps = ", ".join(f"{a / fps:.1f}" for a, n, _ in plan["acts"] if n != 5)
    finish = plan["acts"][-1][0] / fps
    return (
        f"{plan['frames'] / fps:.1f} 秒原创运动器乐，无人声。{style}。"
        + (f"额外偏好 {cfg['music_style']}。" if cfg.get("music_style") else "")
        + (f"补给动作从第 {cps} 秒开始，适时收轻打击乐。" if cps else "")
        + f"起跑快速入拍，途中逐步增加声部，最后一段冲刺，在第 {finish:.1f} 秒领奖时落下明亮重拍，尾音自然收束。"
    )


def add_music(source, sound, target, length):
    if not sound or not Path(sound).is_file():
        raise ValueError("缺少本地配乐文件")
    subprocess.run(
        [
            imageio_ffmpeg.get_ffmpeg_exe(),
            "-nostdin",
            "-v",
            "error",
            "-xerror",
            "-n",
            "-i",
            str(source),
            "-stream_loop",
            "-1",
            "-i",
            str(Path(sound).resolve()),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-c:v",
            "copy",
            "-map_metadata",
            "-1",
            "-map_chapters",
            "-1",
            "-af",
            f"asetpts=N/SR/TB,atrim=duration={length},afade=t=in:d=0.25,afade=t=out:st={max(0, length - 1.2)}:d=1.2",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            str(target),
        ],
        check=True,
        timeout=max(120, round(length * 3)),
    )


def deliver(frame, media, cfg, plan, out):
    mode = audio_mode(cfg)
    paths = output_paths(out, mode)
    cover = out.with_suffix(".jpg")
    for file in [*paths.values(), cover, out.with_suffix(".json")]:
        if file.exists():
            raise FileExistsError(f"目标已存在，请更换名称 {file}")
    if mode == "music" and not cfg.get("music"):
        raise ValueError("仅配乐版需要本地配乐文件")
    report = {"videos": {}}
    with tempfile.TemporaryDirectory(dir=out.parent, prefix=".replay-") as tmp:
        base = Path(tmp) / "clean.mp4"
        song = Path(tmp) / "sport.mp4"
        jpg = Path(tmp) / "cover.jpg"
        render_once(frame, media, cfg, plan, base)
        report["samples_checked"] = verify(base, cfg, plan, False, jpg)
        if "music" in paths:
            try:
                add_music(base, cfg.get("music"), song, plan["frames"] / cfg["fps"])
                verify(song, cfg, plan, True)
                if video_hash(base) != video_hash(song):
                    raise ValueError("两版画面不一致")
            except (ValueError, OSError, subprocess.SubprocessError) as exc:
                if mode == "music":
                    raise
                report["warning"] = (
                    f"只生成无音乐版。配乐未通过检查（{type(exc).__name__}），请核对本地音轨。"
                )
            else:
                song.rename(paths["music"])
                report["videos"]["music"] = paths["music"].name
                if mode == "both":
                    report["identical_video"] = True
        if "silent" in paths:
            base.rename(paths["silent"])
            report["videos"]["silent"] = paths["silent"].name
        jpg.rename(cover)
    return report
