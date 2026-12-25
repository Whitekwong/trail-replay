import subprocess
from pathlib import Path

import imageio_ffmpeg


def export(frame, media, cfg, plan, target):
    fps = cfg["fps"]
    total = plan["frames"]
    length = total / fps
    music = cfg.get("music") if cfg["music_enabled"] else None
    if cfg["music_enabled"] and not music:
        raise ValueError("请先提供原创音轨或设置 music_enabled=false")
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
    if music:
        if not Path(music).is_file():
            raise FileNotFoundError(music)
        cmd += [
            "-stream_loop",
            "-1",
            "-i",
            music,
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-af",
            f"atrim=duration={length},asetpts=N/SR/TB,afade=t=in:d=0.4,afade=t=out:st={length - 1.4}:d=1.4",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
        ]
    else:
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
