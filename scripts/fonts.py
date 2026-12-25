"""Resolve fonts at run time without bundling system font files."""

import os
import sys
from functools import lru_cache
from pathlib import Path

from PIL import ImageFont


def candidates():
    override = os.getenv("TRAIL_REPLAY_FONT")
    if override:
        yield Path(override).expanduser()
        return
    if sys.platform == "win32":
        root = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
        yield from (
            root / name for name in ("msyh.ttc", "msyh.ttf", "simhei.ttf", "simsun.ttc")
        )
    if sys.platform == "darwin":
        yield Path("/System/Library/Fonts/PingFang.ttc")
        yield Path("/System/Library/Fonts/STHeiti Medium.ttc")
        yield Path("/System/Library/Fonts/Supplemental/Songti.ttc")
    for folder in (
        Path("/usr/share/fonts/opentype/noto"),
        Path("/usr/share/fonts/truetype/noto"),
        Path("/usr/local/share/fonts"),
        Path.home() / ".local/share/fonts",
        Path.home() / "Library/Fonts",
    ):
        for name in (
            "NotoSansCJK-Regular.ttc",
            "NotoSansCJKsc-Regular.otf",
            "SourceHanSansSC-Regular.otf",
            "NotoSansSC-Regular.ttf",
        ):
            yield folder / name
    yield Path("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc")


@lru_cache(None)
def family():
    for path in candidates():
        if not path.is_file():
            continue
        faces = (2, 0) if path.name == "NotoSansCJK-Regular.ttc" else (0,)
        for index in faces:
            try:
                face = ImageFont.truetype(str(path), 24, index=index)
                if bytes(face.getmask("山")) != bytes(face.getmask("地")):
                    return path, index
            except OSError:
                continue
    raise RuntimeError(
        "未找到中文字体。安装 Noto Sans CJK 或将 TRAIL_REPLAY_FONT 指向支持中文的字体文件。"
    )


@lru_cache(256)
def font(size, style):
    regular, index = family()
    win = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    if style == "b" and regular.name == "msyh.ttc":
        bold = regular.with_name("msyhbd.ttc")
        if bold.exists():
            return ImageFont.truetype(str(bold), size)
    if style in ("n", "i", "m"):
        for path in (
            win
            / {"n": "bahnschrift.ttf", "i": "impact.ttf", "m": "consolab.ttf"}[style],
            Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
            Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        ):
            if path.is_file():
                return ImageFont.truetype(str(path), size)
    return ImageFont.truetype(str(regular), size, index=index)
