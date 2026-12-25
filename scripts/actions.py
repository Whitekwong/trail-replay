import random
from functools import lru_cache
from math import cos, pi, sin

from fox import B, D, H, K, L, O, R, S, T, U, W, Y
from PIL import Image, ImageDraw


def clamp(t):
    return max(0, min(1, t))


def ease(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)


def gate(f, a, b, k=4):
    return ease((f - a) / k) * ease((b - f) / k)


def hump(t):
    return 4 * clamp(t) * (1 - clamp(t))


def canvas(w=112, h=99):
    global im, dr
    im = Image.new("RGBA", (w, h))
    dr = ImageDraw.Draw(im)


def poly(c, *p):
    dr.polygon(p, fill=c)


def oval(c, x, y, w, h):
    dr.ellipse((x - w, y - h, x + w, y + h), fill=c)


def path(c, w, *p):
    dr.line(p, fill=c, width=w, joint="curve")
    for x, y in p:
        oval(c, x, y, (w - 1) // 2, (w - 1) // 2)


def seg(c, w, *p):
    path(K, w + 3, *p)
    path(c, w, *p)


def box(c, x, y, w, h):
    dr.rectangle((x, y, x + w - 1, y + h - 1), fill=c)


def paste(img, x, y):
    im.alpha_composite(img, (round(x), round(y)))


def tail(q, j):
    canvas(36, 50)
    b = 0
    poly(
        K,
        (32, 36 + b),
        (26, 33 + b),
        (22, 25 + q),
        (17, 21 + q),
        (10, 20 + q),
        (4, 22 + q),
        (0, 27 + q),
        (6, 27 + q),
        (8, 31 + q),
        (9, 38 + j),
        (14, 43 + j),
        (20, 45 + j),
        (29, 44 + b),
        (33, 40 + b),
    )
    poly(
        R,
        (31, 37 + b),
        (25, 34 + b),
        (21, 27 + q),
        (14, 23 + q),
        (6, 25 + q),
        (10, 31 + q),
        (11, 37 + j),
        (15, 41 + j),
        (21, 43 + j),
        (30, 41 + b),
    )
    poly(
        O,
        (30, 38 + b),
        (24, 33 + b),
        (20, 26 + q),
        (12, 23 + q),
        (8, 26 + q),
        (13, 35 + j),
        (19, 39 + j),
        (23, 40 + j),
    )
    poly(
        S,
        (5, 25 + q),
        (9, 27 + q),
        (11, 34 + q),
        (13, 32 + q),
        (16, 33 + q),
        (15, 29 + q),
        (19, 30 + q),
        (19, 25 + q),
        (15, 23 + q),
        (10, 22 + q),
    )
    poly(
        W,
        (4, 25 + q),
        (9, 26 + q),
        (12, 31 + q),
        (13, 29 + q),
        (15, 30 + q),
        (14, 27 + q),
        (18, 28 + q),
        (17, 24 + q),
        (11, 22 + q),
    )

    return im


def head(mood):
    canvas(38, 37)
    x = 16
    y = 17

    def p(c, *pts):
        poly(c, *[(x + xx, y + yy) for xx, yy in pts])

    p(K, (-10, 8), (8, 9), (4, 18), (-6, 14))
    p(Y, (-8, 9), (6, 10), (3, 16), (-5, 13))
    p(K, (1, -6), (6, -15), (9, -16), (11, -13), (13, -3), (10, 2))
    p(O, (3, -6), (8, -14), (10, -11), (11, -3))
    p(W, (6, -7), (8, -11), (10, -5))
    p(
        K,
        (-13, -4),
        (-14, -14),
        (-12, -16),
        (-8, -15),
        (-3, -10),
        (4, -10),
        (10, -8),
        (13, -3),
        (14, 1),
        (18, 2),
        (19, 4),
        (16, 7),
        (11, 8),
        (9, 11),
        (3, 13),
        (-5, 12),
        (-10, 10),
        (-14, 6),
        (-13, 3),
        (-15, 1),
    )
    p(
        O,
        (-11, -3),
        (-12, -13),
        (-9, -13),
        (-4, -8),
        (4, -8),
        (9, -6),
        (12, -2),
        (12, 3),
        (16, 4),
        (12, 7),
        (6, 10),
        (-5, 10),
        (-11, 6),
        (-11, 3),
        (-13, 1),
    )
    p(R, (-10, -5), (-12, -13), (-5, -7))
    p(W, (-10, -4), (-10, -10), (-6, -6))
    p(L, (-4, -7), (4, -8), (9, -6), (1, -6))
    p(
        S,
        (-12, 5),
        (-8, 2),
        (-4, 2),
        (2, 5),
        (8, 4),
        (12, 2),
        (16, 4),
        (13, 6),
        (10, 7),
        (8, 10),
        (2, 11),
        (-4, 10),
    )
    p(
        W,
        (-11, 5),
        (-8, 2),
        (-5, 2),
        (2, 5),
        (8, 4),
        (12, 2),
        (16, 4),
        (12, 6),
        (9, 8),
        (3, 10),
        (-2, 9),
        (-5, 7),
    )
    p(K, (13, 2), (18, 3), (16, 5), (14, 5))

    if mood == "sip":
        path(K, 1, (x + 6, y + 6), (x + 9, y + 6))
    elif mood == "sleep":
        path(K, 1, (x + 6, y + 6), (x + 9, y + 5))
    elif mood == "pant":
        oval(K, x + 7, y + 7, 4, 2)
        oval("#fc6567", x + 7, y + 10, 2, 3)
    else:
        p(K, (3, 6), (10, 6), (8, 10), (6, 10), (4, 8))
        p("#f76a62", (5, 8), (8, 8), (7, 10))
    oval(W, x + 2, y - 4, 2, 1)
    if mood in ("happy", "sleep", "sip", "pant"):
        s = 2 if mood == "sleep" else -2
        path(K, 2, (x + 2, y + 1), (x + 5, y + 1 + s), (x + 7, y + 1))
        path(K, 1, (x + 10, y), (x + 11, y + s // 2), (x + 12, y))
        oval("#ff9a78", x + 1, y + 4, 2, 1)
    else:
        oval(K, x + 5, y + 1, 2, 3)
        oval(W, x + 5, y, 1, 1)
        oval(K, x + 11, y, 1, 2)
    return im


def bag():
    canvas(35, 19)
    x = 19
    y = 1
    dr.rounded_rectangle((x, y, x + 13, y + 16), 3, fill=K)
    dr.rounded_rectangle((x + 2, y + 2, x + 11, y + 14), 2, fill=T)
    poly(U, (22, y + 3), (27, y + 2), (29, y + 5), (27, y + 10), (21, y + 10))
    path(K, 2, (21, y + 7), (28, y + 7))
    dr.rectangle((23, y + 6, 25, y + 8), fill=Y)
    path(H, 1, (22, y + 3), (25, y + 3))

    return im.crop((18, 0, 35, 19))


tails = {(q, j): tail(q, j) for q in range(-5, 6) for j in range(-2, 3)}
heads = {k: head(k) for k in ("sip", "happy", "sleep", "pant", "normal")}
backpack = bag()


def paw(x, y):
    oval(K, x, y, 4, 4)
    oval(B, x, y, 3, 3)
    path("#c07742", 1, (x - 2, y - 1), (x, y - 2))


def star(x, y, r, c):
    path(c, 1, (x - r, y), (x + r, y))
    path(c, 1, (x, y - r - 1), (x, y + r + 1))
    oval(c, x, y, max(0, r // 2), max(0, r // 2))


def heart(x, y):
    pts = ["0110110", "1222221", "1322221", "1222221", "0122210", "0012100", "0001000"]
    for j, row in enumerate(pts):
        for i, v in enumerate(row):
            if v != "0":
                box(
                    [None, K, "#ff4263", "#ffcfb6"][int(v)],
                    x + 2 * i - 7,
                    y + 2 * j - 7,
                    2,
                    2,
                )


def drop(x, y):
    poly(
        "#14324a",
        (x, y - 6),
        (x - 4, y + 1),
        (x - 3, y + 4),
        (x + 2, y + 4),
        (x + 4, y + 1),
    )
    oval("#58dafa", x, y + 1, 2, 2)
    path("#abf5ff", 1, (x, y - 3), (x - 1, y + 1))


def sleepZ(x, y, r):
    for c, w in [(K, 4), (W, 2)]:
        path(c, w, (x, y), (x + r, y), (x, y + r), (x + r, y + r))


def leg(hx, hy, fx, fy, side):
    knee = (round(hx + (fx - hx) * 0.55 + 1), min(fy - 2, hy + 5))
    seg(D if side else O, 6, (hx, hy), knee, (fx, fy))
    seg(B if side else "#904122", 5, (fx - 1, fy), (fx + 4, fy - 1))
    if not side:
        path(S, 2, (fx + 2, fy + 1), (fx + 5, fy - 1))


def draw_food(f, hx, hy):
    bite = gate(f, 2, 14, 4) + gate(f, 14, 27, 4)
    x = hx + round(23 - 10 * bite)
    y = hy + round(16 - 9 * bite)
    seg(W, 3, (x + 4, y + 3), (x + 10, y + 9))
    for xx, yy in [(x + 12, y + 8), (x + 9, y + 11)]:
        oval(K, xx, yy, 3, 3)
        oval(W, xx, yy, 2, 2)
    seg("#ad4618", 10, (x, y), (x + 4, y + 3))
    oval("#ef8025", x, y - 1, 5, 4)
    path("#ffcf64", 2, (x - 3, y - 2), (x, y - 4), (x + 2, y - 3))
    if f >= 12:
        oval(W, x - 3, y - 3, 2, 1)
    end = (x + 7, y + 6)
    seg(O, 5, (hx - 6, hy + 16), (hx + 2, hy + 20), end)
    paw(*end)
    if f >= 25:
        heart(hx + 17, hy - 7 - round((f - 25) * 1.4))
    elif f in (8, 9, 20, 21, 22):
        star(x + 8, y - 7, 3, Y)


def noodles(f, hx, hy):
    y = hy + 20
    x = hx + 12
    v = round(5 + 6 * abs(sin((f - 1) * pi / 18)))
    for dx in [-2, 1, 4]:
        for i in range(v + 1):
            py = y - 2 - i
            path(
                "#ffdb5b",
                2,
                (x + dx + round(sin(i * 0.8 + f * 0.5)), py),
                (x + dx + 1, py),
            )
    if v >= 5:
        path(Y, 2, (hx + 8, hy + 6), (x - 3, y - v - 3), (x - 2, y - 2))
        path("#fff2ac", 1, (hx + 9, hy + 6), (x, y - v - 3), (x, y - 1))
    for i in [0, 3]:
        seg("#bb693a", 1, (x - 3, y - v - 1), (x + 14, y - v - 8 + i))
    poly(
        K,
        (x - 13, y - 2),
        (x + 12, y - 2),
        (x + 9, y + 5),
        (x + 5, y + 8),
        (x - 6, y + 8),
        (x - 10, y + 5),
    )
    poly(W, (x - 11, y), (x + 10, y), (x + 7, y + 5), (x - 4, y + 6), (x - 8, y + 4))
    box("#ec4532", x - 10, y + 1, 20, 2)
    box("#fcab42", x - 9, y - 1, 18, 1)
    seg(O, 5, (hx - 7, hy + 16), (hx - 2, hy + 21), (x - 8, y + 5))
    paw(x - 8, y + 5)
    for i in range(2):
        xx = x + 6 + i * 5
        yy = y - 6 - (f + 8 * i) % 14
        path("#c7e7da", 1, (xx, yy), (xx + 1, yy - 2), (xx, yy - 4))


def drink(f, hx, hy):
    r = gate(f, 2, 34, 7)
    a = 1.04 - 1.62 * r
    x = hx + 11 + round(6 * (1 - r))
    y = hy + 3 + round(10 * (1 - r))

    def pt(i, j=0):
        return round(x + cos(a) * i - sin(a) * j), round(y + sin(a) * i + cos(a) * j)

    seg("#b8f4ff", 3, pt(0), pt(6))
    seg("#54cfff", 8, pt(7), pt(18))
    path("#e3ffff", 2, pt(7, -2), pt(17, -2))
    path("#2477c2", 4, pt(10, -3), pt(10, 3))
    path("#18bec5", 2, pt(1, -2), pt(1, 2))
    px, py = pt(13, 4)
    seg(O, 4, (hx - 5, hy + 15), (hx + 5, hy + 18), (px, py))
    paw(px, py)
    if 7 < f < 30:
        for j in [0, 1]:
            k = (f + j * 8) % 16
            oval("#73eaff", hx + 22 + j * 5, hy - 10 - k, 1 + k // 7, 1 + k // 7)
            oval("#c5ffff", hx + 22 + j * 5, hy - 11 - k, 1, 1)


@lru_cache(None)
def pose(kind, f):
    canvas()
    a = f * 2 * pi / 20
    rest = gate(f, 0, 39, 6) if kind == 3 else 0
    tired = gate(f, 1, 36, 6) if kind == 4 else 0
    jump = hump((f - 5) / 15) + 0.69 * hump((f - 22) / 13) if kind == 5 else 0
    bounce = round(14 * jump + (9 * hump((f - 34) / 5) if kind == 4 else 0))
    sit = round(10 * rest + 11 * tired)
    nod = round(1.2 * sin(a * 2)) if kind <= 2 else round(sin(a))
    bx = 49 - round(4 * rest + 6 * tired)
    by = 65 + sit - bounce + nod
    hx = bx + 5 + round(15 * tired)
    hy = by - 16 + round(12 * tired + rest * 2)
    if kind == 0:
        hx += round(2 * sin(a * 1.6))
    if kind == 1:
        hy += round(1.6 * cos(f * pi / 9))
    if kind == 2:
        hy -= round(gate(f, 2, 34, 7) * 3)
    eyes = "normal"
    if kind == 0 and (5 < f < 12 or 17 < f < 34):
        eyes = "happy"
    if kind == 1 and 4 < f < 34:
        eyes = "sip"
    if kind == 2 and 6 < f < 32:
        eyes = "sip"
    if rest > 0.4:
        eyes = "sleep"
    if tired > 0.4:
        eyes = "pant"
    if jump > 0.1:
        eyes = "happy"
    q = round(4 * sin(a))
    j = round(1.6 * cos(a))
    paste(tails[q, j], bx - 32, by - 36 - round(tired * 4))
    fy = 82 - bounce
    leg(
        bx - 3,
        by + 5,
        bx - 5 + round(14 * rest - 8 * tired - 4 * jump),
        fy - round(jump * 4),
        1,
    )
    if kind == 5:
        fx = bx + 17
        fy2 = by + 3 - round(19 * gate(f, 2, 38, 4))
    else:
        fx = hx + 10
        fy2 = hy + 19 if kind < 3 else by + 6
    seg(D, 5, (bx + 4, by - 3), (fx, fy2))
    paw(fx, fy2)
    if tired > 0.45:
        oval(K, bx + 5, by, 16, 10)
        oval(O, bx + 5, by, 14, 8)
    else:
        oval(K, bx, by, 10, 12)
        oval(O, bx, by, 8, 10)
        oval(W, bx + 4, by + 1, 4, 8)
    leg(bx, by + 6, bx + 5 + round(10 * rest - 16 * tired + 4 * jump), fy, 0)
    paste(backpack, bx - 16, by - 13 - round(6 * tired))
    path(T, 3, (bx - 5, by - 7), (bx, by - 3), (bx, by + 4))
    poly(
        Y,
        (hx - 5, hy + 11),
        (hx - 17, hy + 8),
        (hx - 19, hy + 5 + nod),
        (hx - 10, hy + 6),
    )
    paste(heads[eyes], hx - 16, hy - 17)
    if kind == 0:
        draw_food(f, hx, hy)
    elif kind == 1:
        noodles(f, hx, hy)
    elif kind == 2:
        drink(f, hx, hy)
    elif kind == 3:
        seg(O, 5, (bx - 3, by - 1), (bx, by + 4), (bx + 7, by + 3))
        paw(bx + 7, by + 3)
        if rest > 0.5:
            for n in range(3):
                k = f - 5 - 7 * n
                if 0 <= k < 14:
                    sleepZ(hx + 18 + k // 2, hy - 6 - k * 2, 4 + k // 5)
    elif kind == 4:
        xx = hx + round(1 + 8 * tired)
        seg(O, 5, (bx - 2, by + 1), (bx + 2, by + 6), (xx, by + 7))
        paw(xx, by + 7)
        if tired > 0.85:
            paste(heads[eyes].crop((0, 0, 38, 31)), hx - 16, hy - 17)
        if tired > 0.5:
            drop(hx - 19, hy - 7 + f % 10)
            for n in [0, 7]:
                k = (f + n) % 14
                oval("#d2e8e6", hx + 13 + k, hy + 7 - k // 3, 1 + k // 4, 1 + k // 6)
        if f > 33:
            star(hx + 17, hy - 8, 4, Y)
    else:
        xx = bx - 16
        yy = by + 4 - round(22 * gate(f, 1, 38, 5))
        seg(O, 5, (bx - 4, by - 3), (bx - 12, by - 7), (xx, yy))
        paw(xx, yy)
        path("#ee3341", 3, (bx, by - 5), (bx + 4, by + 2), (bx + 9, by - 5))
        oval(K, bx + 4, by + 4, 6, 6)
        oval("#f59023", bx + 4, by + 4, 5, 5)
        oval(Y, bx + 4, by + 3, 4, 4)
        box(W, bx + 3, by + 1, 2, 5)
        box(W, bx + 2, by + 2, 2, 1)
        rng = random.Random(78)
        for i in range(39):
            u = (f - rng.randrange(4, 13)) / 27
            d = rng.choice([-1, 1])
            rate = rng.uniform(35, 75)
            lift = rng.uniform(30, 70)
            x = round(55 + d * rate * u)
            y = round(54 - 4 * u * (1 - u) * lift + u * 35)
            if (
                0 < u < 1
                and 2 < x < 109
                and 3 < y < 85
                and (abs(x - 54) > 22 or y < hy - 14)
            ):
                path(
                    [Y, U, "#ff546c", W, "#99ff63"][i % 5],
                    2,
                    (x, y),
                    (x + round(2 * cos(a + i)), y + 2),
                )
        if jump > 0.3:
            star(84, hy - 1, 4, Y)
            star(23, hy - 12, 3, W)
    return im
