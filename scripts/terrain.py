import io
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image


def coords(lat, lon, zoom):
    return (
        np.array(
            [(lon + 180) / 360, (1 - np.arcsinh(np.tan(np.radians(lat))) / np.pi) / 2]
        )
        * 2**zoom
    )


def ground(cfg, lat, lon):
    if cfg.get("dem"):
        with np.load(cfg["dem"], allow_pickle=False) as f:
            z = f["dem"].astype("f")
            zoom = int(f["zoom"]) if "zoom" in f else 12
            x, y = f["base"]
    else:
        if not cfg.get("fetch_terrain"):
            raise ValueError("需要 dem 缓存或启用 fetch_terrain 获取地形瓦片")
        zoom = 14
        while zoom > 1 and np.ptp(coords(lat, lon, zoom), axis=1).max() > 1.9:
            zoom -= 1
        a, b = coords(lat, lon, zoom)
        x, y = round((a.max() + a.min()) / 2) - 2, round((b.max() + b.min()) / 2) - 2

        def tile(i, j):
            path = Path(f"tile-{zoom}-{i}-{j}.png")
            if not path.exists():
                url = f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{zoom}/{i}/{j}.png"
                with urllib.request.urlopen(url, timeout=30) as r:
                    data = r.read()
                Image.open(io.BytesIO(data)).verify()
                path.write_bytes(data)
            with Image.open(path) as im:
                m = np.array(im.convert("RGB"), dtype="f")
            return m[:, :, 0] * 256 + m[:, :, 1] + m[:, :, 2] / 256 - 32768

        z = np.block([[tile(x + i, y + j) for i in range(4)] for j in range(4)])
        np.savez("dem.npz", dem=z, base=[x, y], zoom=zoom)
    u, v = (coords(lat, lon, zoom) - np.array([[x], [y]])) * 256 - 0.5
    if u.min() < 0 or v.min() < 0 or u.max() >= z.shape[1] or v.max() >= z.shape[0]:
        raise ValueError("DEM 未覆盖整条路线")
    return z, u, v
