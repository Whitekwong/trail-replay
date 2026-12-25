from functools import lru_cache
from math import cos, pi, sin

from PIL import Image, ImageDraw

K = "#20151d"
D = "#b34220"
R = "#e96013"
O = "#ff8828"
L = "#ffb44a"
W = "#fff8e6"
S = "#ffd4ad"
B = "#69322a"
P = "#f99580"
T = "#00857c"
U = "#14ceb3"
H = "#a4ffdc"
Y = "#ffce17"


@lru_cache(None)
def runner(phase, mode="run", flip=False):
    a = phase * 2 * pi / 16
    moving = mode != "idle"
    up = mode == "up"
    down = mode == "down"
    b = round(-2.5 * abs(cos(a))) if moving else round(sin(a))
    im = Image.new("RGBA", (64, 60))
    dr = ImageDraw.Draw(im)

    def poly(c, *points):
        dr.polygon(points, fill=c)

    def oval(c, x, y, w, h):
        dr.ellipse((x - w, y - h, x + w, y + h), fill=c)

    def path(c, width, *points):
        dr.line(points, fill=c, width=width, joint="curve")
        for x, y in points:
            oval(c, x, y, (width - 1) // 2, (width - 1) // 2)

    def segment(c, w, *points):
        path(K, w + 3, *points)
        path(c, w, *points)

    # Tail with a rising white brush tip
    q = round(3 * sin(a * 2 - 0.6) if moving else 3 * sin(a))
    j = round(2 * cos(a * 2 - 0.6)) if moving else 1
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

    def leg(side):
        u = a + pi * side
        hx = 34 - 2 * side
        hy = 42 + b
        if moving:
            stride = cos(u)
            knee = (
                hx + round(3 + 6 * stride),
                hy + round(6 - 3 * stride - 2 * max(0, -sin(u))) - (2 if up else 0),
            )
            foot = (
                hx + round((10 if up else 13) * stride),
                round(
                    50
                    - 4 * max(0, -sin(u))
                    + 3 * sin(u)
                    - 3 * max(0, -stride)
                    - 2 * abs(stride)
                )
                - (2 if up else 0),
            )
        else:
            knee = (hx + 3 - 3 * side, 48)
            foot = (hx + 5 - 9 * side, 53)
        segment(D if side else O, 6, (hx, hy), knee, foot)
        x, y = foot
        w = B if side else "#91492b"
        if moving and cos(u) < -0.25:
            segment(w, 5, (x + 1, y - 2), (x - 2, y + 2))
            path("#bf6740", 2, (x, y - 2), (x - 2, y))
        else:
            segment(w, 5, (x - 1, y), (x + 4, y - 1))
            if not side:
                path(S, 4, (x + 2, y + 1), (x + 5, y - 1))
                oval("#8c452b", x + 4, y, 1, 1)
                dr.point((x + 6, y - 2), B)

    leg(1)
    # Back arm
    ex = 33 + (3 if up else 0)
    ax = ex + round(10 + 7 * cos(a)) if moving else 43
    ay = 30 + b + round(4 * sin(a)) if moving else 40 + b
    segment(D, 5, (ex + 3, 32 + b), (ex + 9, 37 + b), (ax, ay))
    segment(B, 5, (ax, ay), (ax + 1, ay - 1))
    # Body
    poly(
        K,
        (29, 26 + b),
        (42, 26 + b),
        (44, 37 + b),
        (40, 44 + b),
        (34, 47 + b),
        (26, 44 + b),
        (25, 37 + b),
    )
    oval(R, 34, 36 + b, 8, 9)
    oval(O, 36, 36 + b, 6, 8)
    poly(
        W,
        (38, 30 + b),
        (42, 34 + b),
        (42, 39 + b),
        (39, 43 + b),
        (34, 43 + b),
        (36, 38 + b),
    )
    leg(0)
    # Hydration pack, strap and pocket
    x = 19
    y = 25 + b
    dr.rounded_rectangle((x, y, x + 13, y + 16), 3, fill=K)
    dr.rounded_rectangle((x + 2, y + 2, x + 11, y + 14), 2, fill=T)
    poly(U, (22, y + 3), (27, y + 2), (29, y + 5), (27, y + 10), (21, y + 10))
    path(K, 2, (21, y + 7), (28, y + 7))
    dr.rectangle((23, y + 6, 25, y + 8), fill=Y)
    path(H, 1, (22, y + 3), (25, y + 3))
    path(K, 4, (30, y + 4), (35, y + 8), (34, y + 14))
    path(T, 2, (30, y + 4), (35, y + 8), (34, y + 14))
    # Forearm swings opposite the near leg
    x1 = 32 - round(5 * cos(a)) if moving else 31
    y1 = 37 + b + round(2 * sin(a)) if moving else 37 + b
    x2 = 35 - round(6 * cos(a)) if moving else 33
    y2 = y1 - round(4 - 2 * cos(a)) if moving else y1 + 3
    segment(O, 5, (34, 31 + b), (x1, y1), (x2, y2))
    segment("#854129", 5, (x2, y2), (x2 + 1, y2 - 1))
    path("#c27440", 2, (x2 - 1, y2 - 1), (x2 + 1, y2 - 2))
    # fluttering scarf
    fy = round(sin(2 * a + 0.6) * 2)
    poly(
        K,
        (37, 28 + b),
        (28, 23 + b),
        (22, 23 + fy + b),
        (18, 21 + fy + b),
        (20, 26 + fy + b),
        (29, 29 + b),
        (33, 31 + b),
    )
    poly(
        Y,
        (35, 28 + b),
        (27, 25 + b),
        (21, 24 + fy + b),
        (23, 26 + fy + b),
        (32, 29 + b),
    )
    # head and ears, point coordinates relative to brow
    x = 39 + (2 if up else -1 if down else 0)
    y = 20 + b + (1 if up else 0)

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
    p(K, (3, 6), (10, 6), (8, 10), (6, 10), (4, 8))
    p("#f76a62", (5, 8), (8, 8), (7, 10))
    oval(W, x + 2, y - 4, 2, 1)
    if phase == 11 and mode == "idle":
        path(K, 2, (x + 3, y + 2), (x + 6, y + 1))
    else:
        oval(K, x + 5, y + 1, 2, 3)
        oval(W, x + 5, y, 1, 1)
    oval(K, x + 11, y, 1, 2)
    if flip:
        im = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    return im
