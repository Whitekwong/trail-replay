from functools import lru_cache

import cv2
from PIL import Image, ImageFilter, ImageOps


def fit_card(im):
    size = (412, 528)
    tile = ImageOps.contain(im, size, Image.Resampling.LANCZOS)
    if tile.size == size:
        return tile
    bg = ImageOps.fit(im, size).filter(ImageFilter.GaussianBlur(16))
    bg = Image.blend(bg, Image.new("RGB", size, (6, 24, 26)), 0.5)
    bg.paste(tile, ((size[0] - tile.width) // 2, (size[1] - tile.height) // 2))
    return bg


@lru_cache(3)
def photo(path):
    with Image.open(path) as src:
        src.draft("RGB", (950, 1100))
        return fit_card(ImageOps.exif_transpose(src).convert("RGB"))


class Media:
    def __init__(self, cfg):
        self.cfg = cfg
        self.cap = None
        self.j = None
        self.counts = [0] * len(cfg["media"])

    def close(self):
        if self.cap is not None:
            self.cap.release()
        self.cap = None

    def get(self, j, kind, q):
        m = self.cfg["media"][j]
        if kind == "photo":
            tile = photo(m["path"])
        else:
            if self.j != j:
                self.close()
                self.cap = cv2.VideoCapture(m["path"])
                self.rate = self.cap.get(cv2.CAP_PROP_FPS)
                self.j = j
                self.last = -1
            target = min(
                int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT)) - 1,
                int((m.get("trim", 0) + q / self.cfg["fps"]) * self.rate),
            )
            if target != self.last:
                if target < self.last or target > self.last + 8:
                    self.cap.set(cv2.CAP_PROP_POS_FRAMES, target)
                else:
                    for _ in range(target - self.last - 1):
                        self.cap.grab()
                ok, frame = self.cap.read()
                if not ok:
                    raise ValueError(f"无法解码素材 {j + 1} 第 {target} 帧")
                h, w = frame.shape[:2]
                r = min(1, 900 / max(h, w))
                frame = cv2.resize(
                    frame, None, fx=r, fy=r, interpolation=cv2.INTER_AREA
                )
                self.tile = fit_card(
                    Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                )
                self.last = target
            tile = self.tile
        self.counts[j] += 1
        return tile
