"""Check the isolated runtime without reading activity data."""

import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "runtime"))
import importlib

import cv2
import fitdecode
import imageio_ffmpeg
import numpy
import PIL
from fonts import family, font

for module in ("render", "parse_fit", "timeline", "map"):
    importlib.import_module(module)

if __name__ == "__main__":
    print(
        "trail-replay", (root / "VERSION").read_text().strip(), sys.version.split()[0]
    )
    print(
        "OpenCV",
        cv2.__version__,
        "NumPy",
        numpy.__version__,
        "Pillow",
        PIL.__version__,
        "fitdecode",
        fitdecode.__version__,
    )
    for style in "brnim":
        font(24, style)
    print("Font", family()[0].name)
    exe = imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.run(
        [
            exe,
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "color=size=64x64:duration=0.2",
            "-c:v",
            "libx264",
            "-f",
            "null",
            "-",
        ],
        check=True,
    )
    print("H.264 OK")
