#!/usr/bin/env python3
"""PETAL & POUR No. 77 - a flower-and-coffee shopfront, drawn in pure stdlib.

Writes one 1024x1024 PNG: a tall portrait shop building standing on a
pavement, its name on the sign, its number on the door. The building itself
says what it sells: a petal roof and buckets of tulips for the flowers, a
coffee-cup chimney with steam and cups in the windows for the coffee.
"""
import math
import os
import struct
import zlib

W = H = 1024
buf = bytearray(W * H * 3)


def put(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i:i + 3] = bytes(c)


def rect(x0, y0, x1, y1, c):
    x0, x1 = max(0, int(x0)), min(W - 1, int(x1))
    y0, y1 = max(0, int(y0)), min(H - 1, int(y1))
    row = bytes(c) * (x1 - x0 + 1)
    for y in range(y0, y1 + 1):
        i = (y * W + x0) * 3
        buf[i:i + len(row)] = row


def circle(cx, cy, r, c):
    for y in range(int(cy - r), int(cy + r) + 1):
        dx = math.sqrt(max(0.0, r * r - (y - cy) ** 2))
        rect(cx - dx, y, cx + dx, y, c)


def ellipse(cx, cy, rx, ry, c):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        dx = rx * math.sqrt(max(0.0, 1 - t * t))
        rect(cx - dx, y, cx + dx, y, c)


def poly(pts, c):
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        n = len(pts)
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            rect(xs[i], y, xs[i + 1], y, c)


def line(x0, y0, x1, y1, w, c):
    steps = max(2, int(math.hypot(x1 - x0, y1 - y0)))
    for i in range(steps + 1):
        t = i / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, w / 2, c)


def bez(p0, p1, p2, w, c):
    prev = p0
    for i in range(1, 41):
        t = i / 40
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        line(prev[0], prev[1], x, y, w, c)
        prev = (x, y)


def arc(cx, cy, r, a0, a1, w, c):
    steps = max(8, int(abs(a1 - a0) * r / 4))
    prev = None
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        p = (cx + r * math.cos(a), cy + r * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], w, c)
        prev = p


# Stroke letterforms in a 0.7 x 1.0 box (y down). Each stroke is a polyline;
# "o" strokes are ellipses given as (cx, cy, rx, ry).
FONT = {
    "P": [[(0, 1), (0, 0), (0.42, 0), (0.62, 0.14), (0.62, 0.34), (0.42, 0.48), (0, 0.48)]],
    "E": [[(0.6, 0), (0, 0), (0, 1), (0.6, 1)], [(0, 0.5), (0.48, 0.5)]],
    "T": [[(0, 0), (0.7, 0)], [(0.35, 0), (0.35, 1)]],
    "A": [[(0, 1), (0.35, 0), (0.7, 1)], [(0.14, 0.62), (0.56, 0.62)]],
    "L": [[(0, 0), (0, 1), (0.6, 1)]],
    "&": [[(0.58, 0.86), (0.12, 0.42), (0.2, 0.12), (0.42, 0.06), (0.5, 0.24),
           (0.1, 0.68), (0.14, 0.94), (0.44, 0.96), (0.68, 0.66)]],
    "O": ["o"],
    "U": [[(0, 0), (0, 0.72), (0.14, 0.95), (0.35, 1), (0.56, 0.95), (0.7, 0.72), (0.7, 0)]],
    "R": [[(0, 1), (0, 0), (0.42, 0), (0.62, 0.14), (0.62, 0.34), (0.42, 0.48), (0, 0.48)],
          [(0.36, 0.48), (0.66, 1)]],
    "F": [[(0.6, 0), (0, 0), (0, 1)], [(0, 0.5), (0.48, 0.5)]],
    "W": [[(0, 0), (0.16, 1), (0.35, 0.3), (0.54, 1), (0.7, 0)]],
    "S": [[(0.62, 0.16), (0.44, 0.02), (0.18, 0.04), (0.06, 0.22), (0.14, 0.42),
           (0.52, 0.56), (0.62, 0.74), (0.48, 0.96), (0.16, 0.98), (0.02, 0.84)]],
    "C": [[(0.64, 0.2), (0.42, 0.02), (0.16, 0.08), (0.02, 0.34), (0.02, 0.66),
           (0.16, 0.92), (0.42, 0.98), (0.64, 0.8)]],
    "N": [[(0, 1), (0, 0), (0.7, 1), (0.7, 0)]],
    "7": [[(0.02, 0), (0.68, 0), (0.3, 1)]],
    "+": [[(0.35, 0.22), (0.35, 0.78)], [(0.07, 0.5), (0.63, 0.5)]],
    " ": [],
}


def text(s, cx, y, size, w, c, tracking=0.22):
    adv = size * (0.7 + tracking)
    total = adv * len(s) - size * tracking
    x = cx - total / 2
    for ch in s:
        for stroke in FONT[ch]:
            if stroke == "o":
                for i in range(49):
                    a = i / 48 * 2 * math.pi
                    px = x + (0.35 + 0.33 * math.cos(a)) * size
                    py = y + (0.5 + 0.5 * math.sin(a)) * size
                    circle(px, py, w / 2, c)
            else:
                for (x0, y0), (x1, y1) in zip(stroke, stroke[1:]):
                    line(x + x0 * size, y + y0 * size,
                         x + x1 * size, y + y1 * size, w, c)
        x += adv
    return total


INK = (58, 36, 32)
CREAM = (255, 243, 219)
PINK = (244, 114, 140)
PINK_D = (214, 74, 108)
CORAL = (255, 138, 101)
TEAL = (23, 107, 105)
TEAL_D = (16, 79, 80)
GOLD = (255, 196, 64)
LEAF = (74, 160, 90)
LEAF_D = (46, 120, 66)
BROWN = (122, 74, 44)
GLASS = (178, 226, 224)
GLASS_D = (120, 196, 198)


def flower(cx, cy, r, petal, center):
    for i in range(6):
        a = i * math.pi / 3
        circle(cx + r * 0.72 * math.cos(a), cy + r * 0.72 * math.sin(a), r * 0.62, petal)
    circle(cx, cy, r * 0.5, center)


def tulip(cx, cy, s, c):
    poly([(cx - 0.42 * s, cy - 0.5 * s), (cx - 0.14 * s, cy - 0.18 * s),
          (cx, cy - 0.62 * s), (cx + 0.14 * s, cy - 0.18 * s),
          (cx + 0.42 * s, cy - 0.5 * s), (cx + 0.34 * s, cy + 0.42 * s),
          (cx, cy + 0.62 * s), (cx - 0.34 * s, cy + 0.42 * s)], c)
    line(cx, cy + 0.6 * s, cx, cy + 1.7 * s, max(3, s * 0.14), LEAF_D)


def cup(cx, cy, s, body, coffee=(90, 52, 32)):
    poly([(cx - 0.62 * s, cy - 0.4 * s), (cx + 0.62 * s, cy - 0.4 * s),
          (cx + 0.46 * s, cy + 0.42 * s), (cx - 0.46 * s, cy + 0.42 * s)], body)
    ellipse(cx, cy - 0.4 * s, 0.62 * s, 0.16 * s, coffee)
    arc(cx + 0.72 * s, cy, 0.3 * s, -1.25, 1.25, max(4, s * 0.16), body)
    ellipse(cx, cy + 0.58 * s, 0.72 * s, 0.14 * s, body)
    bez((cx - 0.25 * s, cy - 0.75 * s), (cx - 0.5 * s, cy - 1.15 * s),
        (cx - 0.2 * s, cy - 1.5 * s), max(4, s * 0.13), (255, 255, 255))
    bez((cx + 0.28 * s, cy - 0.75 * s), (cx + 0.03 * s, cy - 1.15 * s),
        (cx + 0.33 * s, cy - 1.5 * s), max(4, s * 0.13), (255, 255, 255))


def draw():
    # Sky: warm morning gradient with a low sun and soft clouds.
    for y in range(H):
        t = y / H
        rect(0, y, W - 1, y, (int(255 - 60 * t), int(214 - 44 * t), int(178 + 30 * t)))
    circle(128, 150, 62, GOLD)
    circle(128, 150, 48, (255, 222, 110))
    for cx, cy, s in [(880, 130, 1.0), (108, 560, 0.65), (916, 580, 0.7)]:
        for dx, dy, r in [(-52, 8, 34), (0, -12, 46), (54, 8, 36), (0, 16, 40)]:
            ellipse(cx + dx * s, cy + dy * s, r * s, r * 0.62 * s, (255, 250, 238))

    # Pavement with perspective slabs and a kerb.
    poly([(0, 884), (W, 884), (W, H), (0, H)], (196, 172, 158))
    rect(0, 884, W - 1, 900, (168, 142, 128))
    for i, x in enumerate(range(-80, W + 120, 150)):
        line(x, 900, x - 46, H, 5, (168, 142, 128))
    line(0, 956, W, 956, 5, (176, 150, 136))
    ellipse(512, 912, 360, 26, (178, 152, 138))

    bx0, bx1, by0, by1 = 222, 802, 236, 890  # building body

    # Petal roof: five rounded petals fanning over the top.
    def petal(base, tip, wdt, c):
        a = math.atan2(tip[1] - base[1], tip[0] - base[0])
        side = (math.cos(a + math.pi / 2), math.sin(a + math.pi / 2))
        mid = ((base[0] + tip[0]) / 2, (base[1] + tip[1]) / 2)
        pts = []
        for sgn in (1, -1):
            ctrl = (mid[0] + sgn * side[0] * wdt, mid[1] + sgn * side[1] * wdt)
            p0, p2 = (base, tip) if sgn == 1 else (tip, base)
            for i in range(21):
                t = i / 20
                pts.append(((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * ctrl[0] + t * t * p2[0],
                            (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * ctrl[1] + t * t * p2[1]))
        poly(pts, c)
        line(base[0], base[1], tip[0], tip[1], 5, PINK_D)

    for i, ang in enumerate([-62, -31, 0, 31, 62]):
        a = math.radians(ang - 90)
        tip = (512 + 318 * math.cos(a), 258 + 222 * math.sin(a))
        petal((512, 266), tip, 150 if ang == 0 else 132,
              PINK if i % 2 == 0 else CORAL)

    # Coffee-cup chimney on the roof's right shoulder, steam curling up.
    cup(742, 168, 62, TEAL)
    rect(700, 196, 784, 246, BROWN)

    # Body: coral-pink walls, teal corner pilasters, cream cornice.
    rect(bx0, by0, bx1, by1, (255, 171, 145))
    rect(bx0, by0, bx0 + 26, by1, TEAL)
    rect(bx1 - 26, by0, bx1, by1, TEAL)
    rect(bx0 - 14, by0, bx1 + 14, by0 + 22, CREAM)
    rect(bx0 - 14, by0 + 22, bx1 + 14, by0 + 30, INK)
    for x in range(bx0 + 44, bx1 - 30, 46):  # brick hints
        line(x, by0 + 44, x + 24, by0 + 44, 4, (244, 140, 112))

    # Flower heart where the petals meet, above the cornice.
    circle(512, 240, 40, GOLD)
    for i in range(10):
        a = i * math.pi / 5
        circle(512 + 26 * math.cos(a), 240 + 26 * math.sin(a), 6, BROWN)

    # The sign: cream board, ink border, the name in two huge lines so it
    # reads in one look, then a teal ribbon saying what the shop sells.
    rect(252, 282, 772, 472, CREAM)
    for i in range(4):
        rect(252 + i * 3, 282 + i * 3, 772 - i * 3, 286 + i * 3, INK)
        rect(252 + i * 3, 468 - i * 3, 772 - i * 3, 472 - i * 3, INK)
        rect(252 + i * 3, 282, 256 + i * 3, 472, INK)
        rect(768 - i * 3, 282, 772 - i * 3, 472, INK)
    text("PETAL &", 512, 292, 76, 15, INK, tracking=0.08)
    flower(322, 428, 24, PINK, GOLD)
    flower(702, 428, 24, PINK, GOLD)
    text("POUR", 512, 390, 76, 15, PINK_D, tracking=0.1)
    rect(252, 472, 772, 514, TEAL)
    text("FLOWERS + COFFEE", 512, 480, 30, 6, CREAM, tracking=0.26)

    # Upper arched window: bouquets and a cup on a shelf behind glass.
    rect(372, 544, 652, 648, TEAL_D)
    ellipse(512, 544, 140, 30, TEAL_D)
    rect(384, 554, 640, 636, GLASS)
    ellipse(512, 554, 128, 22, GLASS)
    line(512, 528, 512, 636, 9, TEAL_D)
    rect(384, 592, 640, 602, BROWN)
    for cx, c in [(428, PINK), (472, CORAL), (556, (255, 105, 180)), (600, GOLD)]:
        tulip(cx, 556, 26, c)
    cup(512, 622, 24, PINK_D)
    flower(432, 618, 19, CORAL, GOLD)
    flower(596, 618, 19, PINK, GOLD)
    poly([(404, 636), (462, 554), (494, 554), (436, 636)], (220, 244, 242))

    # Ground floor: scalloped striped awning over the whole front.
    for i in range(10):
        x = 238 + i * 55
        c = PINK if i % 2 == 0 else CREAM
        poly([(x, 664), (x + 55, 664), (x + 48, 716), (x + 7, 716)], c)
        ellipse(x + 27, 716, 27, 15, c)
    rect(238, 656, 788, 668, INK)

    # Side windows full of flower buckets (left) and coffee (right).
    for wx0 in (262, 634):
        rect(wx0, 736, wx0 + 128, 856, TEAL_D)
        rect(wx0 + 10, 746, wx0 + 118, 846, GLASS)
    for i, c in enumerate([PINK, GOLD, CORAL]):
        tulip(296 + i * 32, 776, 26, c)
    poly([(282, 818), (358, 818), (348, 848), (292, 848)], TEAL)
    cup(698, 800, 42, CREAM)
    flower(662, 768, 18, PINK, GOLD)
    flower(736, 762, 16, CORAL, GOLD)

    # The door, centre: teal, arched glass, number 77 in gold, brass knob.
    rect(438, 724, 586, 890, TEAL_D)
    rect(450, 736, 574, 890, TEAL)
    ellipse(512, 772, 42, 34, GLASS)
    arc(512, 772, 42, 0, 2 * math.pi, 6, TEAL_D)
    flower(512, 772, 18, PINK, GOLD)
    rect(462, 818, 562, 882, TEAL_D)
    text("77", 512, 826, 50, 11, GOLD, tracking=0.14)
    circle(560, 806, 8, GOLD)
    rect(424, 890, 600, 902, (150, 124, 110))

    # Pavement life: tulip buckets, planters, an OPEN board, string lights.
    for cx, cols in [(168, [PINK, GOLD, CORAL]), (856, [CORAL, PINK, GOLD])]:
        for i, c in enumerate(cols):
            tulip(cx - 34 + i * 34, 824, 30, c)
        poly([(cx - 52, 872), (cx + 52, 872), (cx + 40, 934), (cx - 40, 934)], TEAL)
        rect(cx - 52, 872, cx + 52, 884, TEAL_D)
    for cx in (300, 724):
        rect(cx - 44, 884, cx + 44, 922, BROWN)
        for dx, c in [(-26, PINK), (0, GOLD), (26, CORAL)]:
            flower(cx + dx, 874, 17, c, GOLD if c != GOLD else PINK_D)
    poly([(80, 918), (208, 918), (200, 1006), (88, 1006)], INK)
    poly([(90, 928), (198, 928), (192, 996), (96, 996)], CREAM)
    text("OPEN", 144, 936, 26, 6, TEAL_D, tracking=0.08)
    cup(144, 982, 15, PINK_D)
    for x0, x1 in [(60, 222), (802, 964)]:
        bez((x0, 470), ((x0 + x1) / 2, 540), (x1, 470), 4, INK)
        for i in range(1, 6):
            t = i / 6
            x = (1 - t) ** 2 * x0 + 2 * (1 - t) * t * (x0 + x1) / 2 + t * t * x1
            y = (1 - t) ** 2 * 470 + 2 * (1 - t) * t * 540 + t * t * 470
            circle(x, y + 14, 10, GOLD if i % 2 else PINK)


def save(path):
    raw = b"".join(b"\x00" + bytes(buf[y * W * 3:(y + 1) * W * 3]) for y in range(H))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


if __name__ == "__main__":
    draw()
    out = "/output/entry.png" if os.path.isdir("/output") else "entry.png"
    print(out, save(out))
