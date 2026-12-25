import math
from datetime import timedelta

import cv2
import numpy as np
from actions import pose
from fonts import font
from fox import runner
from media import Media
from PIL import Image, ImageDraw, ImageOps


def renderer(cfg, data, plan, land, XY):
    W, H = 1920, 1080
    FPS = cfg["fps"]
    T, clock, D, alt, heart, speed, gain, cp, start, elapsed = [
        data[k]
        for k in (
            "T",
            "clock",
            "D",
            "alt",
            "heart",
            "speed",
            "gain",
            "cp",
            "start",
            "elapsed",
        )
    ]
    idx, acts, groups, actlen, frames, finishAt, timeline = [
        plan[k]
        for k in ("idx", "acts", "groups", "actlen", "frames", "finishAt", "timeline")
    ]
    peak = int(np.argmax(alt))
    maxalt = round(alt[peak])
    avg = 3600 * D[-1] / elapsed
    events = [p[:3] for p in cp]
    if data["has_alt"]:
        events.append((peak, "TOP", "全程最高点"))
    events.sort()
    events.append((len(T) - 1, "FIN", "终点"))
    tim = np.arange(frames) / FPS
    media = Media(cfg)

    def local(t):
        return (start + timedelta(seconds=float(t))).strftime("%H:%M:%S")

    def currentAction(fi):
        for k, (a, typ, title) in enumerate(acts):
            if a <= fi < a + actlen:
                return k, fi - a, typ, ease(min(fi - a + 1, a + actlen - fi) / 7)
        return -1, -20, -1, 0

    def curtain(f):
        return max(
            (
                ease((f - a + 22) / 22) * ease((b + 22 - f) / 22)
                for a, b, _, _ in groups
            ),
            default=0,
        )

    def smooth(q, width):
        return np.convolve(
            np.pad(q, width, "edge"), np.ones(2 * width + 1) / (2 * width + 1), "valid"
        )

    speed = smooth(speed, 12)
    heart = smooth(heart, 5)
    speeds = smooth(smooth(np.interp(idx, T, speed), 4), 3)
    hearts = smooth(np.interp(idx, T, heart), 3)
    frameDist = np.interp(idx, T, D)
    focus = np.array([smooth(smooth(np.interp(idx, T, q), 31), 27) for q in XY.T]).T
    # reduce repeated pixels in path
    routeix = np.r_[0, np.searchsorted(D, np.arange(0.006, D[-1], 0.006)), len(T) - 1]
    route = XY[routeix]
    ink = (6, 21, 24)
    white = (247, 249, 240)
    lime = (213, 251, 71)
    muted = (165, 191, 186)
    cyan = (80, 211, 255)
    coral = (255, 121, 92)

    def col(x):
        return tuple(map(int, x))

    def mix(a, b, f):
        return col(np.array(a) * (1 - f) + np.array(b) * f)

    def clamp(x):
        return min(1, max(x, 0))

    def ease(x):
        x = clamp(x)
        return x * x * (3 - 2 * x)

    def txt(d, x, y, msg, sz, c=white, style="b", anch="lm", stroke=0):
        d.text(
            (round(x), round(y)),
            str(msg),
            font=font(sz, style),
            fill=c,
            anchor=anch,
            stroke_width=stroke,
            stroke_fill=ink,
        )

    def duration(t):
        t = round(t)
        return f"{t // 3600:02d}:{t // 60 % 60:02d}:{t % 60:02d}"

    def pace(v):
        if v < 1:
            return "–:––"
        k = round(3600 / v)
        return f"{k // 60}:{k % 60:02d}"

    def radial(x, y, r, angle):
        a = math.radians(angle)
        return round(x + r * math.cos(a)), round(y + r * math.sin(a))

    def dial(d, x, y, high, step, c):
        d.ellipse(
            (x - 135, y - 135, x + 135, y + 135),
            fill=(9, 30, 34),
            outline=(53, 81, 82),
            width=2,
        )
        d.arc((x - 126, y - 126, x + 126, y + 126), 145, 395, (53, 79, 83), width=8)
        for i in range(125):
            if c == cyan:
                color = mix((38, 110, 235), cyan, i / 125)
            else:
                q = i / 125 * 3
                stops = [(61, 182, 252), (76, 234, 157), (249, 221, 73), (249, 65, 49)]
                color = mix(stops[int(q)], stops[int(q) + 1], q % 1)
            d.arc(
                (x - 126, y - 126, x + 126, y + 126),
                145 + i * 2,
                148 + i * 2,
                color,
                width=7,
            )
        for i in range(51):
            angle = 145 + 250 * i / 50
            d.line(
                (
                    radial(x, y, 113, angle),
                    radial(x, y, 102 if i % 5 == 0 else 109, angle),
                ),
                white if i % 5 == 0 else (103, 133, 133),
                2,
            )
            if i % 5 == 0:
                a, b = radial(x, y, 88, angle)
                txt(d, a, b, round(high * i / 50), 17, muted, "n", "mm")
        txt(d, x, y - 37, "km/h" if c == cyan else "BPM", 19, c, "n", "mm")
        txt(d, x, y + 86, "配速  /km" if c == cyan else "心率", 18, c, "b", "mm")

    def needle(d, x, y, pct, c):
        a = 145 + 250 * clamp(pct)
        d.polygon(
            [
                radial(x, y, 103, a),
                radial(x, y, 6, a + 90),
                radial(x, y, 13, a + 180),
                radial(x, y, 6, a - 90),
            ],
            c,
        )
        d.ellipse((x - 9, y - 9, x + 9, y + 9), fill=c)
        d.ellipse((x - 4, y - 4, x + 4, y + 4), fill=ink)

    def badge(d, x, y, name, color, dx, dy):
        ex, ey = x + dx, y + dy
        width = d.textlength(name, font(19, "b")) + 26
        d.line((x, y, ex, ey), color, 2)
        d.ellipse((x - 7, y - 7, x + 7, y + 7), fill=color, outline=ink, width=2)
        d.rounded_rectangle(
            (ex - width / 2, ey - 18, ex + width / 2, ey + 18),
            radius=17,
            fill=(7, 28, 30),
            outline=color,
            width=2,
        )
        txt(d, ex, ey - 1, name, 19, color, "b", "mm")

    # hand-built, four-phase pixel runner
    # pre-render the instruments and full elevation silhouette
    Y = 785
    bottom = Image.new("RGB", (W, H - Y), ink)
    bd = ImageDraw.Draw(bottom)
    bd.line((0, 0, W, 0), (70, 99, 94), 2)
    has_hr = bool(np.any(heart) or data["avg_hr"])
    pace_x = 184 if has_hr else 328
    for x, high, c in [(pace_x, 20, cyan), (480, 200, coral)]:
        if c == coral and not has_hr:
            continue
        dial(bd, x, 146, high, 10, c)
    gx0, gx1 = 670, 1850
    gy = 238
    gd = np.linspace(0, D[-1], gx1 - gx0 + 1)
    elev = np.interp(gd, D, alt)

    curve = np.round(gy - 6 - (elev - alt.min()) * 121 / max(1, np.ptp(alt))).astype(
        int
    )
    for x in range(gx0, gx1 + 1):
        bd.line((x, int(curve[x - gx0]), x, gy), (44, 72, 72))
    bd.line([(gx0 + i, int(y)) for i, y in enumerate(curve)], (140, 175, 163), 2)

    if not data["has_alt"]:
        txt(bd, 1260, 166, "里程进度   /   无海拔记录", 22, muted, "b", "mm")
    for n, i in enumerate(np.linspace(0, D[-1], 6)):
        x = gx0 + round(i / D[-1] * (gx1 - gx0))
        bd.line((x, gy - 6, x, gy + 5), muted, 2)
        txt(
            bd,
            x,
            gy + 26,
            f"{i:.2f} km" if n == 5 else f"{i:.1f}".removesuffix(".0"),
            20,
            muted,
            "n",
            "rm" if n == 5 else "lm" if n == 0 else "mm",
        )
    filled = bottom.copy()
    fd = ImageDraw.Draw(filled)
    for i, h in enumerate(curve):
        x = gx0 + i
        fd.line(
            (x, int(h), x, gy), mix((95, 151, 75), lime, 0.1 + 0.75 * i / len(curve))
        )
    fd.line([(gx0 + i, int(y)) for i, y in enumerate(curve)], lime, 3)
    # soft darkening around overlay and map edges
    yy, xx = np.mgrid[0:Y, 0:W].astype("f")
    mask = (
        0.94
        - 0.74 * np.exp(-((xx / 385) ** 2))
        - 0.18 * (xx / W) ** 6
        - 0.20 * (abs(yy - 430) / 420) ** 3
    ).clip(0.12, 0.99)
    fade = np.clip((xx[:, :510] - 295) / 210, 0, 1)
    fade = 0.10 + 0.9 * fade**2 * (3 - 2 * fade)
    fade = np.repeat(np.uint8(fade[:, :, None] * 255), 3, axis=2)
    mask = np.repeat(np.uint8(mask[:, :, None] * 255), 3, axis=2)

    def panel(img, fi):
        for g, (a, b, j, kind) in enumerate(groups):
            if not a <= fi < b:
                continue
            q = fi - a
            tile = media.get(j, kind, q)
            title = cfg["media"][j].get("title", "沿途记录")
            w = tile.width + 28
            h = 666
            alpha = ease(min(q + 1, b - fi) / 4)
            x = 1864 - w + round(40 * (1 - alpha))
            y = 96
            box = Image.new("RGB", (w, h), ink)
            dr = ImageDraw.Draw(box)
            dr.rounded_rectangle(
                (0, 0, w - 1, h - 1),
                radius=20,
                fill=(6, 24, 26),
                outline=(108, 140, 127),
                width=2,
            )
            dr.ellipse((19, 22, 29, 32), fill=lime)
            txt(dr, 40, 26, f"沿途实拍   {g + 1:02d} / {len(groups):02d}", 19, white)
            txt(dr, w - 20, 27, f"{frameDist[fi]:.2f} km", 23, lime, "n", "rm")
            box.paste(tile, (14, 53))
            dr.rectangle((14, 581, w - 15, 585), fill=(64, 82, 81))
            dr.rectangle(
                (14, 581, 14 + round(tile.width * (q + 1) / (b - a)), 585), fill=lime
            )
            txt(dr, 19, 624, title[:12], 22, white)
            txt(dr, w - 18, 625, local(clock[round(idx[fi])]), 20, muted, "n", "rm")
            mask = Image.new("L", (w, h))
            ImageDraw.Draw(mask).rounded_rectangle(
                (0, 0, w - 1, h - 1), radius=20, fill=round(alpha * 255)
            )
            img.paste(box, (x, y), mask)

            break

    # Keep the direction stable when the trail is nearly vertical.
    xs = smooth(np.interp(idx, T, XY[:, 0]), 5)
    dxs = np.interp(tim + 0.20, tim, xs) - np.interp(tim - 0.20, tim, xs)
    faces = []
    facing = bool(dxs[np.argmax(np.abs(dxs) > 9)] < 0)
    for dd in dxs:
        if abs(dd) > 9:
            facing = bool(dd < 0)
        faces.append(facing)

    def frame(fi):
        sec = fi / FPS
        t = idx[fi]
        i = round(t)
        dist = frameDist[fi]
        finish = sec >= finishAt
        z = ease((sec - 0.65) / 3.4) * (1 - ease((sec - (finishAt - 3.15)) / 3.7))

        which, beat, typ, blend = currentAction(fi)
        panelWeight = curtain(fi)

        # Fit the track in the free region and follow the runner when zoomed.
        edge = 1850 - panelWeight * 470
        span = np.maximum(1, np.ptp(XY, axis=0))
        fit = min((edge - 540) / span[0], 460 / span[1], 1.8)
        # Leave enough room below the finish point for the full route during the medal jump.
        ending = ease((sec - finishAt + 2) / 2)
        overview = min(fit, 335 / max(1, XY[:, 1].max() - XY[-1, 1]))
        scale = (fit * (1 - ending) + overview * ending) * (1 + 0.48 * z)
        center = (XY.max(0) + XY.min(0)) / 2
        anchor = np.array([(edge + 480) / 2, 457])
        origin = anchor - scale * center
        # Move the camera towards the fox, reserving its headroom during actions.
        origin += (focus[fi] - center) * (-scale * 0.48 * z)
        pt = XY[i] * scale + origin
        origin += (
            np.clip(pt, [575, 265 + 130 * max(blend, ending)], [edge - 128, 680]) - pt
        )

        m = np.array([[scale, 0, origin[0]], [0, scale, origin[1]]])
        mat = cv2.warpAffine(
            land, m, (W, Y), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT
        )
        cv2.multiply(mat, mask, mat, scale=1 / 255)
        p = route * scale + origin
        cur = XY[i] * scale + origin
        k = np.searchsorted(routeix, i)
        active = np.vstack([p[:k], cur])

        def line(pts, c, w):
            if len(pts) > 1:
                cv2.polylines(
                    mat, [np.rint(pts * 16).astype("i")], False, c, w, cv2.LINE_AA, 4
                )

        line(p, (7, 22, 21), 9)
        line(p, (227, 232, 206), 4)
        line(active, (45, 61, 19), 10)
        line(active, lime, 6)
        mat[:, :510] = cv2.multiply(mat[:, :510], fade, scale=1 / 255)
        img = Image.new("RGB", (W, H))
        img.paste(Image.fromarray(mat))
        img.paste(bottom, (0, Y))
        d = ImageDraw.Draw(img)

        labels = [(ii, key) for ii, key, _, _ in cp] + [
            (0, "起点"),
            (len(T) - 1, "终点"),
        ]
        if data["has_alt"]:
            labels.append((peak, f"▲ {maxalt} m"))
        used = []
        for ii, key in labels:
            x, y = XY[ii] * scale + origin
            if not (500 < x < edge - 15 and 112 < y < Y - 24):
                continue
            if (
                abs(x - cur[0]) < 95 + 95 * blend
                and cur[1] - 180 - 165 * blend < y < cur[1] + 60
            ):
                continue
            for dx, dy in [(48, -38), (-48, -38), (48, 40), (-48, 40)]:
                bx, by = x + dx, y + dy
                if not (525 < bx < edge - 59 and 106 < by < Y - 26):
                    continue
                if any(abs(bx - xx) < 112 and abs(by - yy) < 43 for xx, yy in used):
                    continue
                if (
                    abs(bx - cur[0]) < 135 + 90 * blend
                    and cur[1] - 190 - 165 * blend < by < cur[1] + 65
                ):
                    continue
                badge(d, x, y, key, lime if t >= ii else white, dx, dy)
                used.append((bx, by))
                break
        x, y = map(round, cur)
        d.ellipse((x - 28, y - 9, x + 28, y + 9), fill=ink, outline=lime, width=3)
        d.ellipse((x - 10, y - 4, x + 10, y + 4), fill=white)
        lo, hi = np.minimum(
            len(D) - 1, np.searchsorted(D, [dist - 0.055, dist + 0.055])
        )
        grade = (alt[hi] - alt[lo]) / max(40.0, 1000 * (D[hi] - D[lo]))
        mode = (
            "idle"
            if finish or sec < timeline[0] or speeds[fi] < 0.8
            else "up"
            if grade > 0.08
            else "down"
            if grade < -0.08
            else "run"
        )
        phase = int(sec * 32) % 16
        flip = faces[fi]
        size = 2.25 + (1.53 if typ != 5 else 1.09) * blend
        if 0 <= beat < actlen:
            flip = faces[acts[which][0] - 4]
            person = pose(typ, min(39, beat * 40 // actlen))
            if flip:
                person = person.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            person = person.resize(
                (round(112 * size), round(99 * size)), Image.Resampling.NEAREST
            )
            pos = (x - round((59 if flip else 53) * size), y - round(86 * size))
        else:
            person = runner(phase, mode, flip).resize(
                (round(64 * size), round(60 * size)), Image.Resampling.NEAREST
            )
            pos = (x - round((31 if not flip else 33) * size), y - round(56 * size))
        img.paste(person, pos, person)
        portrait = cfg["resolution"][0] < cfg["resolution"][1]
        if portrait:
            d.rectangle((0, 72, 449, 784), ink)
        # header
        d.rectangle((0, 0, W, 72), ink)
        d.polygon([(54, 48), (78, 21), (87, 32), (73, 48)], lime)
        d.polygon([(80, 48), (100, 24), (120, 48)], white)
        txt(d, 142, 36, cfg.get("source", "FIT")[:6], 27, white, "b")
        txt(d, 278, 37, "/   TRAIL REPLAY    /    FOX", 24, lime, "n")

        txt(
            d,
            1854,
            37,
            start.strftime("%Y.%m.%d")
            + ("     /     " + cfg["location"] if cfg["location"] else ""),
            24,
            white,
            "b",
            "rm",
        )
        txt(
            d,
            65,
            143,
            cfg["event"] + ("    /    越野跑" if cfg["event"] != "越野跑" else ""),
            26,
            lime,
        )
        title = cfg["name"]
        size0 = 85
        while (
            size0 > 24
            and d.textlength(title, font(size0, "b"))
            + d.textlength(cfg["category"], font(size0, "i"))
            > 380
        ):
            size0 -= 1
        txt(d, 59, 222, title, size0, white)
        txt(
            d,
            74 + d.textlength(title, font(size0, "b")),
            220,
            cfg["category"],
            size0,
            white,
            "i",
        )
        txt(d, 66, 301, cfg["device"], 22, muted, "n")
        d.line((66, 344, 378, 344), (78, 107, 101), 2)
        txt(d, 65, 390, "完赛用时" if finish else "已用时间", 24, muted)
        txt(d, 60, 449, duration(elapsed if finish else clock[i]), 64, white, "n")
        txt(d, 64, 533, "累计爬升", 24, muted)
        txt(
            d,
            62,
            589,
            "+" + format(round(gain[i]), ",") + " m"
            if data["ascent"] is not None
            else "—",
            52,
            lime,
            "n",
        )
        et, key, name = next((q for q in events if q[0] >= i), events[-1])
        lead = "下一站"
        if sec < timeline[0]:
            lead, key, name = "出发", "START", local(0)
        if finish:
            lead, key, name = "完赛", "FINISH", local(clock[-1])
        if 0 <= beat < actlen:
            lead = cp[which][1] if typ != 5 else "FINISH"
            key = acts[which][2]
            name = cp[which][2] if typ != 5 else local(clock[-1])
        d.rectangle((66, 672, 71, 746), lime)
        txt(d, 91, 681, lead + "   /   " + key, 22, lime)
        txt(d, 90, 725, name[:12], min(32, 350 // max(1, len(name[:12]))), white, "b")
        # altitude profile and data
        px = round(gx0 + (gx1 - gx0) * dist / D[-1])
        if px > gx0:
            img.paste(filled.crop((gx0, 96, px + 1, gy + 1)), (gx0, Y + 96))
        d.line((px, Y + 93, px, Y + gy + 3), white, 2)
        py = Y + int(curve[px - gx0])
        d.ellipse((px - 7, py - 7, px + 7, py + 7), fill=white, outline=ink, width=2)

        height = f"{maxalt if finish else round(alt[i])} m" if data["has_alt"] else "—"
        for xx0, lab, val in [
            (670, "里程", f"{dist:.2f} km"),
            (1005, "海拔" if not finish else "最高海拔", height),
            (
                1318,
                "平均配速" if finish else "当地时间",
                pace(avg) + " /km" if finish else local(clock[i]),
            ),
            (1650, "进度", f"{100 if finish else min(99, int(100 * dist / D[-1]))}%"),
        ]:
            txt(d, xx0, Y + 33, lab, 21, muted)
            txt(d, xx0, Y + 71, val, 37, lime if xx0 == 670 else white, "n")
        v = avg if finish else speeds[fi]
        hr = data["avg_hr"] if finish else round(hearts[fi])
        for dx, val, high, c, st in [
            (pace_x, v, 20, cyan, pace(v)),
            (480, hr, 200, coral, str(hr) if hr else "—"),
        ]:
            if c == coral and not has_hr:
                continue
            if val:
                needle(d, dx, Y + 146, val / high, c)
            txt(d, dx, Y + 192, st, 42, white, "n", "mm", 1)
            if finish:
                d.rectangle((dx - 75, Y + 218, dx + 75, Y + 249), (9, 30, 34))
                txt(
                    d,
                    dx,
                    Y + 231,
                    "平均配速" if dx == pace_x else "平均心率",
                    19,
                    c,
                    "b",
                    "mm",
                )

        txt(
            d,
            960,
            37,
            "TERRAIN    /    " + cfg["terrain_credit"],
            18,
            (139, 164, 157),
            "n",
            "mm",
        )
        if portrait:
            map_layer = img.crop((450, 72, 1920, 785))
        panel(img, fi)
        if portrait:
            # Stack the map, race data and instruments without cropping the route.
            out = Image.new("RGB", (1080, 1920), ink)
            out.paste(img.crop((35, 0, 590, 72)).resize((525, 72)), (0, 0))
            out.paste(img.crop((1355, 0, 1890, 72)), (535, 0))
            right = 1420 if any(a <= fi < b for a, b, _, _ in groups) else 1920
            view = map_layer.crop((0, 0, round(edge + 50 - 450), 713))
            view = ImageOps.contain(view, (1080, 690))
            out.paste(view, ((1080 - view.width) // 2, 75 + (690 - view.height) // 2))
            out.paste(img.crop((32, 82, 450, 770)), (46, 776))
            if right == 1420:
                out.paste(
                    img.crop((1422, 92, 1870, 768)).resize((414, 624)), (574, 774)
                )
            else:
                # Show an overview mini-map and mark the current location.
                mini = Image.new("RGB", (490, 490), (9, 30, 34))
                md = ImageDraw.Draw(mini)
                coords = (route - center) * min(406 / span[0], 380 / span[1]) + [
                    245,
                    237,
                ]
                md.line(list(map(tuple, coords)), white, 4)
                if k > 1:
                    md.line(list(map(tuple, coords[:k])), lime, 5)
                mx, my = (XY[i] - center) * min(406 / span[0], 380 / span[1]) + [
                    245,
                    237,
                ]
                md.ellipse((mx - 12, my - 12, mx + 12, my + 12), lime, white, 3)
                txt(
                    md,
                    245,
                    453,
                    "全程路线   /   " + f"{D[-1]:.2f} km",
                    25,
                    white,
                    "b",
                    "mm",
                )
                out.paste(mini, (536, 842))
            out.paste(img.crop((30, 786, 638, 1078)).resize((480, 230)), (300, 1424))
            txt(ImageDraw.Draw(out), 50, 1546, cfg["terrain_credit"], 17, muted, "n")
            out.paste(img.crop((648, 786, 1872, 1080)).resize((1060, 255)), (10, 1658))
            img = out
        if img.size != tuple(cfg["resolution"]):
            img = img.resize(tuple(cfg["resolution"]), Image.Resampling.LANCZOS)
        return img

    return frame, media
