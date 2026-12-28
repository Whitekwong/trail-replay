import re
import subprocess

import cv2
import imageio_ffmpeg
import numpy as np


def video_hash(path):
    return subprocess.check_output(
        [
            imageio_ffmpeg.get_ffmpeg_exe(),
            "-nostdin",
            "-v",
            "error",
            "-i",
            str(path),
            "-map",
            "0:v:0",
            "-c:v",
            "copy",
            "-f",
            "hash",
            "-hash",
            "sha256",
            "-",
        ],
        text=True,
    ).strip()


def audio_check(path, expected, length):
    exe = imageio_ffmpeg.get_ffmpeg_exe()
    if not expected:
        info = subprocess.run(
            [exe, "-hide_banner", "-i", str(path)],
            capture_output=True,
            encoding="utf8",
            errors="replace",
        )
        if re.search(r"Stream #.*Audio:", info.stderr):
            raise ValueError("无音乐版不应包含音轨")
        return
    data = subprocess.check_output(
        [
            exe,
            "-nostdin",
            "-v",
            "error",
            "-xerror",
            "-i",
            str(path),
            "-map",
            "0:a:0",
            "-ac",
            "1",
            "-ar",
            "8000",
            "-f",
            "s16le",
            "-",
        ]
    )
    samples = np.frombuffer(data, dtype="<i2")
    if (
        abs(len(samples) / 8000 - length) > 0.12
        or not len(samples)
        or np.max(np.abs(samples.astype(float))) < 32
    ):
        raise ValueError("音乐时长不符或音轨近乎静音")


def verify(path, cfg, plan, music=False, cover=None):
    audio_check(path, music, plan["frames"] / cfg["fps"])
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
    if music:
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
        if cover is not None:
            cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 95])[1].tofile(
                str(cover)
            )
    finally:
        cap.release()
    return len(samples)
