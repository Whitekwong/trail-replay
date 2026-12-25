import cv2
import numpy as np
from terrain import ground


def build(cfg, lat, lon):
    z, u, v = ground(cfg, lat, lon)
    # Frame the route with a margin for camera tracking.
    cx, cy = (u.min() + u.max()) / 2, (v.min() + v.max()) / 2
    ratio = max(np.ptp(u) / 375, np.ptp(v) / 250, 0.08)
    xp, yp = np.meshgrid(np.arange(730), np.arange(540))
    z = cv2.remap(
        z,
        ((xp - 365) * ratio + cx).astype("f"),
        ((yp - 270) * ratio + cy).astype("f"),
        cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_REPLICATE,
    )
    u = (u - cx) / ratio + 365
    v = (v - cy) / ratio + 270
    z -= np.median(z)
    slope = 0.74
    s = 6
    rise = min(0.044 / ratio, 52 / max(1, np.ptp(z)))

    def blur(m, sig):
        return cv2.GaussianBlur(m, (0, 0), sig)

    elev = np.concatenate(
        [
            cv2.remap(
                z, uu.astype("f")[None, :], vv.astype("f")[None, :], cv2.INTER_CUBIC
            ).ravel()
            for uu, vv in zip(
                np.array_split(u, len(u) // 30000 + 1),
                np.array_split(v, len(v) // 30000 + 1),
            )
        ]
    )
    xy = np.c_[u * s, (v * slope - elev * rise) * s]
    # light falls from upper left; horizon blocking on valley floors
    shadow = np.zeros_like(z)
    for i in range(1, 46):
        shadow = np.maximum(
            shadow, np.roll(z, (i, round(i * 0.82)), (0, 1)) - z - 13 * i
        )
    shadow = blur(np.exp(-shadow / 37), 0.55)
    gy, gx = np.gradient(blur(z, 0.62))
    nx = gx / 17
    ny = gy / 17
    light = (
        np.clip((nx * 0.65 + ny * 0.56 + 0.52) / np.sqrt(nx * nx + ny * ny + 1), 0, 1)
        * shadow
    )
    crest = np.clip((z - blur(z, 4)) / 90, -0.6, 0.6)
    ao = np.clip((z - blur(z, 11)) / 170, -0.6, 0.6)
    lum = np.clip(
        0.09
        + 0.51 * light
        + 0.16 * crest
        + 0.18 * ao
        + 0.16 * np.clip((z - z.min()) / 530, 0, 1),
        0,
        1,
    )

    # supersample displacement, relief and texture
    def big(m):
        return cv2.resize(m, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC)

    h = big(z)
    L = big(lum)
    rng = np.random.default_rng(11)
    noise = rng.standard_normal(h.shape, dtype="f")
    L += 0.023 * noise + 0.08 * blur(noise, 1.05) + 0.10 * blur(noise, 2.7)
    L += np.clip(1 - np.abs((h + 25) % 50 - 25) / 2, 0, 1) * 0.055
    L = np.clip(L, 0, 1)
    colors = np.array(
        [
            [7, 23, 28],
            [13, 46, 48],
            [27, 72, 68],
            [58, 101, 82],
            [110, 142, 101],
            [180, 194, 132],
            [219, 218, 159],
        ],
        "f",
    )
    lut = np.array(
        [np.interp(np.linspace(0, 6, 256), np.arange(7), k) for k in colors.T]
    ).T.astype("uint8")
    rgb = lut[(L * 255).astype("uint8")]
    H, W = h.shape
    # scan visible surface from nearest to farthest, solving projected row for each column
    yy = np.rint(
        (np.arange(H, dtype="f")[:, None] - (s - 1) / 2) * slope - h * rise * s
    ).astype("i")
    outH = int(H * slope)
    lookup = np.zeros((outH, W), "i")
    jj = np.arange(W)
    for i in range(H):
        lookup[yy[i].clip(0, outH - 1), jj] = i
    np.maximum.accumulate(lookup, axis=0, out=lookup)
    terrain = rgb[lookup, jj]
    return terrain, xy
