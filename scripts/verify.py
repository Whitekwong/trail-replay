import re
import subprocess

import cv2
import imageio_ffmpeg


def verify(path, cfg, plan):
    cmd = [
        imageio_ffmpeg.get_ffmpeg_exe(),
        "-nostdin",
        "-v",
        "error",
        "-xerror",
        "-progress",
        "pipe:1",
        "-i",
        str(path),
        "-map",
        "0:v:0",
    ]
    if cfg["music_enabled"]:
        cmd += ["-map", "0:a:0"]
    report = subprocess.run(
        cmd + ["-f", "null", "-"], check=True, capture_output=True, text=True
    )
    counts = re.findall(r"^frame=(\d+)", report.stdout, re.M)
    if not counts or int(counts[-1]) != plan["frames"] or report.stderr.strip():
        raise ValueError(f"解码异常 {report.stderr}")
    cap = cv2.VideoCapture(str(path))
    try:
        if [int(cap.get(3)), int(cap.get(4))] != cfg["resolution"] or abs(
            cap.get(5) - cfg["fps"]
        ) > 0.01:
            raise ValueError("视频规格不符")
        samples = [(a + b) // 2 for a, b, _, _ in plan["groups"]] + [
            a + plan["actlen"] // 3 for a, _, _ in plan["acts"]
        ]
        for i in samples:
            cap.set(1, i)
            ok, img = cap.read()
            if not ok or img.std() < 8:
                raise ValueError(f"画面异常 {i}")
        cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 95])[1].tofile(
            str(path.with_suffix(".jpg"))
        )
    finally:
        cap.release()
    return len(samples)
