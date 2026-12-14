#!/usr/bin/env python3
"""Bip-7, attempt 47: a flour-dusted robot presents its first sourdough.

The reversal is in the posture: Bip is not holding the loaf up so much as
being slowly defeated by it, leaning back while the loaf leans the other
way, one floury footprint already sliding.

Pure standard library only: the grader image has no Pillow, so this draws
into a bytearray canvas at 2x, downsamples to 1024x1024, and encodes the
PNG by hand with zlib/struct. Text uses a small stroke font defined below.
"""
import math
import os
import random
import struct
import zlib

S = 2  # supersample factor
W = H = 1024 * S
random.seed(47)
BUF = bytearray(W * H * 3)


def _span(y, x0, x1, col, alpha=255):
    """Fill one horizontal span on row y (canvas pixels)."""
    if y < 0 or y >= H:
        return
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    n = x1 - x0 + 1
    if alpha >= 255:
        BUF[i:i + n * 3] = bytes(col) * n
    else:
        a = alpha / 255.0
        b = 1.0 - a
        r, g, bl = col
        for k in range(i, i + n * 3, 3):
            BUF[k] = int(r * a + BUF[k] * b)
            BUF[k + 1] = int(g * a + BUF[k + 1] * b)
            BUF[k + 2] = int(bl * a + BUF[k + 2] * b)


def gradient(top, bottom):
    for y in range(H):
        t = y / H
        c = bytes(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        i = y * W * 3
        BUF[i:i + W * 3] = c * W


def rect(box, col, alpha=255):
    x0, y0, x1, y1 = [int(round(c * S)) for c in box]
    for y in range(y0, y1 + 1):
        _span(y, x0, x1, col, alpha)


def ellipse(box, col, alpha=255, outline=None, width=1):
    x0, y0, x1, y1 = [c * S for c in box]
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    rx, ry = max(1.0, (x1 - x0) / 2), max(1.0, (y1 - y0) / 2)
    for y in range(int(math.floor(cy - ry)), int(math.ceil(cy + ry)) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        _span(y, int(round(cx - dx)), int(round(cx + dx)), col, alpha)
    if outline is not None:
        wdt = width * S
        steps = max(48, int(2 * math.pi * max(rx, ry) / 3))
        pts = [(cx / S + (rx / S) * math.cos(2 * math.pi * i / steps),
                cy / S + (ry / S) * math.sin(2 * math.pi * i / steps))
               for i in range(steps + 1)]
        polyline(pts, outline, wdt / S)


def rounded_rect(box, r, col, alpha=255, outline=None, width=1):
    x0, y0, x1, y1 = box
    r = min(r, (x1 - x0) / 2, (y1 - y0) / 2)
    rect((x0 + r, y0, x1 - r, y1), col, alpha)
    rect((x0, y0 + r, x1, y1 - r), col, alpha)
    for cx, cy in [(x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)]:
        ellipse((cx - r, cy - r, cx + r, cy + r), col, alpha)
    if outline is not None:
        pts = []
        for cx, cy, a0 in [(x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0),
                           (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)]:
            for i in range(13):
                a = math.radians(a0 + 90 * i / 12)
                pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        pts.append(pts[0])
        polyline(pts, outline, width)


def polygon(pts, col, alpha=255):
    p = [(x * S, y * S) for x, y in pts]
    ys = [q[1] for q in p]
    for y in range(int(math.floor(min(ys))), int(math.ceil(max(ys))) + 1):
        xs = []
        for (ax, ay), (bx, by) in zip(p, p[1:] + p[:1]):
            if ay == by:
                continue
            if min(ay, by) <= y < max(ay, by):
                xs.append(ax + (bx - ax) * (y - ay) / (by - ay))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(y, int(round(xs[i])), int(round(xs[i + 1])), col, alpha)


def capsule(a, b, col, width, alpha=255):
    ax, ay = a[0] * S, a[1] * S
    bx, by = b[0] * S, b[1] * S
    r = width * S / 2
    dx, dy = bx - ax, by - ay
    length2 = dx * dx + dy * dy or 1.0
    y_lo = int(math.floor(min(ay, by) - r))
    y_hi = int(math.ceil(max(ay, by) + r))
    for y in range(y_lo, y_hi + 1):
        # closest point on the segment for this row, then span around it;
        # widen by checking the row's x-extent against the capsule radius
        x_lo = int(math.floor(min(ax, bx) - r))
        x_hi = int(math.ceil(max(ax, bx) + r))
        # binary-search-free scan is fine: widths here are modest
        run = None
        for x in range(x_lo, x_hi + 1):
            t = ((x - ax) * dx + (y - ay) * dy) / length2
            t = 0.0 if t < 0 else 1.0 if t > 1 else t
            px, py = ax + t * dx - x, ay + t * dy - y
            inside = px * px + py * py <= r * r
            if inside and run is None:
                run = x
            elif not inside and run is not None:
                _span(y, run, x - 1, col, alpha)
                run = None
        if run is not None:
            _span(y, run, x_hi, col, alpha)


def polyline(pts, col, width, alpha=255):
    for a, b in zip(pts, pts[1:]):
        capsule(a, b, col, width, alpha)
    for x, y in pts:
        r = width / 2
        ellipse((x - r, y - r, x + r, y + r), col, alpha)


def arc(box, a0, a1, col, width):
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    rx, ry = (x1 - x0) / 2, (y1 - y0) / 2
    steps = max(16, int(abs(a1 - a0) / 4))
    pts = []
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    polyline(pts, col, width)


# ---- tiny stroke font: glyphs as polylines on a 10 x 14 grid ----
GLYPHS = {
    "A": [[(0, 14), (5, 0), (10, 14)], [(2, 9), (8, 9)]],
    "B": [[(1, 14), (1, 0), (6, 0), (9, 3), (6, 7), (1, 7)],
          [(6, 7), (9, 10), (6, 14), (1, 14)]],
    "C": [[(9, 3), (6, 0), (3, 1), (1, 4), (1, 10), (3, 13), (6, 14), (9, 11)]],
    "D": [[(1, 14), (1, 0), (5, 0), (9, 4), (9, 10), (5, 14), (1, 14)]],
    "E": [[(9, 0), (1, 0), (1, 14), (9, 14)], [(1, 7), (7, 7)]],
    "F": [[(9, 0), (1, 0), (1, 14)], [(1, 7), (7, 7)]],
    "H": [[(1, 0), (1, 14)], [(9, 0), (9, 14)], [(1, 7), (9, 7)]],
    "I": [[(5, 0), (5, 14)], [(2, 0), (8, 0)], [(2, 14), (8, 14)]],
    "L": [[(1, 0), (1, 14), (9, 14)]],
    "O": [[(5, 0), (9, 2), (10, 7), (9, 12), (5, 14), (1, 12), (0, 7),
           (1, 2), (5, 0)]],
    "P": [[(1, 14), (1, 0), (6, 0), (9, 3), (6, 7), (1, 7)]],
    "R": [[(1, 14), (1, 0), (6, 0), (9, 3), (6, 7), (1, 7)],
          [(5, 7), (9, 14)]],
    "U": [[(1, 0), (1, 10), (3, 14), (7, 14), (9, 10), (9, 0)]],
    "V": [[(0, 0), (5, 14), (10, 0)]],
    "a": [[(8, 6), (5, 5), (2, 7), (2, 11), (5, 14), (8, 12), (8, 14)],
          [(8, 5), (8, 14)]],
    "c": [[(8, 7), (5, 5), (2, 7), (2, 11), (5, 14), (8, 12)]],
    "e": [[(2, 10), (8, 10), (8, 7), (5, 5), (2, 7), (2, 11), (5, 14),
           (8, 12)]],
    "f": [[(8, 1), (5, 0), (4, 3), (4, 14)], [(2, 6), (7, 6)]],
    "i": [[(5, 6), (5, 14)], [(5, 1), (5, 2)]],
    "l": [[(5, 0), (5, 13), (7, 14)]],
    "m": [[(1, 14), (1, 5)], [(1, 8), (4, 5), (6, 8), (6, 14)],
          [(6, 8), (8, 5), (10, 8), (10, 14)]],
    "p": [[(2, 18), (2, 5)], [(2, 7), (5, 5), (8, 7), (8, 11), (5, 14),
                                (2, 12)]],
    "r": [[(2, 14), (2, 5)], [(2, 8), (5, 5), (8, 6)]],
    "s": [[(8, 7), (5, 5), (2, 7), (3, 10), (8, 11), (7, 14), (2, 13)]],
    "t": [[(5, 2), (5, 12), (8, 14)], [(2, 6), (8, 6)]],
    "w": [[(0, 5), (2, 14), (5, 8), (7, 14), (10, 5)]],
    "y": [[(1, 5), (5, 11), (9, 5)], [(5, 11), (4, 16), (1, 18)]],
    "4": [[(7, 14), (7, 0), (1, 10), (10, 10)]],
    "7": [[(1, 0), (10, 0), (5, 14)]],
    "#": [[(4, 0), (3, 14)], [(8, 0), (7, 14)], [(1, 5), (10, 5)],
          [(1, 10), (10, 10)]],
    "-": [[(2, 7), (8, 7)]],
    ",": [[(6, 12), (4, 16)]],
    "!": [[(5, 0), (5, 10)], [(5, 13), (5, 14)]],
    " ": [],
}


def text(x, y, s, size, col, center=False):
    """Draw s with cap height `size`; (x, y) is top-left, or center if set."""
    unit = size / 14.0
    advance = 12 * unit
    width = advance * len(s) - 2 * unit
    if center:
        x -= width / 2
        y -= size / 2
    thick = max(2.0, size * 0.16)
    for ch in s:
        for stroke in GLYPHS.get(ch, []):
            pts = [(x + gx * unit, y + gy * unit) for gx, gy in stroke]
            if len(pts) == 1:
                pts = pts * 2
            polyline(pts, col, thick)
        x += advance


def flour_puff(cx, cy, r, alpha=200):
    for _ in range(14):
        a = random.uniform(0, 6.28)
        dist = random.uniform(0, r)
        pr = random.uniform(r * 0.25, r * 0.55)
        x, y = cx + dist * math.cos(a), cy + dist * math.sin(a) * 0.7
        ellipse((x - pr, y - pr * 0.8, x + pr, y + pr * 0.8),
                (255, 252, 244), alpha)


def soft_shadow(box, alpha=110):
    # layered ellipses stand in for a gaussian blur
    x0, y0, x1, y1 = box
    for i in range(6, 0, -1):
        grow = i * 7
        ellipse((x0 - grow, y0 - grow * 0.4, x1 + grow, y1 + grow * 0.4),
                (60, 30, 10), alpha // 6)


def scene():
    gradient((255, 214, 150), (232, 145, 92))

    # warm kitchen: window glow, simple shelf, hanging pans
    ellipse((-260, -300, 520, 480), (255, 236, 180), 120)
    rounded_rect((688, 84, 952, 356), 26, (255, 243, 205),
                 outline=(146, 84, 48), width=10)
    polyline([(820, 84), (820, 356)], (146, 84, 48), 8)
    polyline([(688, 220), (952, 220)], (146, 84, 48), 8)
    ellipse((842, 118, 926, 202), (255, 196, 84))
    polygon([(700, 356), (820, 250), (940, 356)], (214, 132, 84))
    rounded_rect((56, 150, 330, 172), 8, (146, 84, 48))
    for i, (jx, jc) in enumerate([(86, (196, 84, 60)), (150, (232, 170, 72)),
                                  (214, (110, 160, 120)),
                                  (272, (240, 230, 210))]):
        rounded_rect((jx, 92 - (i % 2) * 14, jx + 44, 150), 10, jc)
        rounded_rect((jx + 4, 84 - (i % 2) * 14, jx + 40,
                      96 - (i % 2) * 14), 5, (120, 70, 40))
    for px_ in (120, 216):
        polyline([(px_, 196), (px_, 232)], (90, 60, 40), 7)
        ellipse((px_ - 42, 232, px_ + 42, 316), (96, 104, 116))
        ellipse((px_ - 30, 244, px_ + 30, 304), (140, 150, 164))

    # counter and floor
    polygon([(0, 790), (1024, 790), (1024, 1024), (0, 1024)], (168, 96, 58))
    rounded_rect((-10, 762, 1034, 806), 14, (196, 122, 72))
    for i in range(7):
        polyline([(i * 160, 806), (i * 160 - 60, 1024)], (146, 80, 46), 5)

    # flour sack knocked over, left: the scene of the crime
    polygon([(66, 790), (92, 656), (214, 640), (244, 790)], (238, 222, 190))
    polygon([(92, 656), (214, 640), (226, 686), (84, 700)], (222, 200, 160))
    text(112, 708, "FLOUR", 34, (150, 96, 54))
    flour_puff(250, 782, 66, 190)
    flour_puff(120, 640, 40, 150)

    soft_shadow((300, 884, 760, 968))

    # floury footprints trailing to Bip, one sliding sideways
    for fx, fy in [(300, 906), (368, 880), (640, 918)]:
        ellipse((fx - 34, fy - 14, fx + 34, fy + 14), (255, 250, 238), 170)
        for t in range(3):
            ellipse((fx + 26 + t * 4, fy - 22 + t * 16,
                     fx + 44 + t * 4, fy - 6 + t * 16), (255, 250, 238), 170)

    # ---- Bip-7: squat round robot, leaning back under the loaf ----
    polyline([(452, 800), (438, 884)], (70, 92, 110), 44)
    polyline([(578, 800), (626, 878)], (70, 92, 110), 44)
    ellipse((372, 876, 502, 932), (196, 84, 60))
    ellipse((574, 868, 716, 924), (196, 84, 60))
    rounded_rect((372, 912, 502, 934), 10, (120, 50, 36))
    rounded_rect((574, 904, 716, 926), 10, (120, 50, 36))
    flour_puff(660, 920, 46, 180)

    # body: teal enamel, belly panel, apron dusted white
    ellipse((348, 520, 682, 856), (64, 150, 152),
            outline=(38, 96, 100), width=8)
    ellipse((384, 548, 560, 700), (96, 182, 180), 160)
    polygon([(428, 592), (604, 592), (640, 826), (392, 826)],
            (250, 244, 226))
    polygon([(428, 592), (604, 592), (612, 648), (420, 648)],
            (238, 226, 200))
    polyline([(428, 592), (392, 826)], (206, 188, 152), 6)
    polyline([(604, 592), (640, 826)], (206, 188, 152), 6)
    # apron pocket with a wooden spoon and a recipe card: "47th try"
    rounded_rect((470, 724, 566, 800), 12, (250, 244, 226),
                 outline=(206, 188, 152), width=6)
    polyline([(578, 724), (604, 652)], (176, 118, 66), 13)
    ellipse((584, 618, 626, 666), (196, 140, 84))
    rounded_rect((442, 668, 574, 736), 6, (255, 253, 246),
                 outline=(200, 180, 150), width=4)
    text(456, 684, "try #47", 22, (150, 96, 54))
    # name tag
    rounded_rect((440, 610, 540, 652), 10, (255, 196, 84),
                 outline=(170, 116, 40), width=4)
    text(450, 620, "BIP-7", 22, (110, 66, 24))
    flour_puff(440, 800, 42, 150)
    flour_puff(612, 760, 34, 130)
    flour_puff(430, 660, 26, 110)

    # arms raised, straining: segments up to the board
    polyline([(386, 610), (300, 500), (318, 368)], (70, 92, 110), 40)
    polyline([(648, 610), (742, 492), (724, 360)], (70, 92, 110), 40)
    for hx, hy in [(318, 364), (724, 356)]:
        ellipse((hx - 34, hy - 30, hx + 34, hy + 30), (240, 170, 90))
        for f in (-20, 0, 20):
            polyline([(hx + f, hy - 18), (hx + f, hy - 46)],
                     (240, 170, 90), 13)

    # head: big dome, one eye squinting with pride, one wide with worry
    ellipse((356, 286, 676, 576), (240, 248, 246),
            outline=(70, 92, 110), width=9)
    ellipse((322, 420, 372, 490), (196, 84, 60))
    ellipse((660, 420, 710, 490), (196, 84, 60))
    polyline([(516, 292), (500, 226)], (70, 92, 110), 12)
    ellipse((472, 192, 532, 252), (255, 196, 84))
    flour_puff(502, 200, 30, 220)
    # face plate
    rounded_rect((398, 356, 634, 536), 70, (44, 62, 78))
    # left eye: proud squint, a happy arc; right eye: wide glowing
    arc((428, 404, 500, 464), 200, 340, (140, 240, 220), 15)
    ellipse((536, 402, 600, 478), (140, 240, 220))
    ellipse((556, 424, 584, 456), (30, 60, 60))
    ellipse((562, 414, 580, 432), (255, 255, 255))
    arc((530, 376, 606, 420), 200, 330, (140, 240, 220), 9)
    ellipse((414, 466, 466, 502), (255, 150, 130), 170)
    ellipse((574, 466, 626, 502), (255, 150, 130), 170)
    arc((478, 462, 552, 522), 20, 160, (255, 220, 170), 11)
    # flour dusted across face and dome
    flour_puff(430, 340, 52, 210)
    flour_puff(610, 330, 44, 190)
    flour_puff(516, 300, 40, 170)
    flour_puff(392, 500, 34, 150)
    for _ in range(90):
        x = random.uniform(360, 680)
        y = random.uniform(290, 850)
        r = random.uniform(2, 7)
        ellipse((x - r, y - r, x + r, y + r), (255, 252, 244), 200)

    # ---- the loaf: hilariously lopsided, sliding right off the board ----
    polygon([(238, 344), (806, 296), (818, 332), (250, 382)], (176, 118, 66))
    polygon([(238, 344), (806, 296), (810, 314), (242, 362)], (202, 146, 90))
    loaf = []
    for i in range(25):
        t = i / 24
        x = 330 + 470 * t
        top = 330 - 118 * math.sin(math.pi * (0.12 + 0.62 * t)) + 58 * t * t
        loaf.append((x, top))
    loaf += [(800, 330), (700, 344), (520, 354), (380, 352), (330, 344)]
    polygon(loaf, (214, 146, 72))
    ellipse((360, 222, 640, 330), (238, 178, 96), 120)
    polygon([(640, 252), (716, 286), (792, 322), (800, 330), (700, 344),
             (648, 312)], (192, 120, 56), 160)
    # scoring slashes, sliding downhill with the sag
    for sx, sy in [(420, 238), (500, 228), (578, 244), (650, 272)]:
        polyline([(sx - 34, sy + 16), (sx + 36, sy - 14)],
                 (250, 222, 170), 15)
        polyline([(sx - 34, sy + 22), (sx + 36, sy - 8)], (170, 104, 48), 5)
    # a drip of dough escaping over the board edge
    polygon([(748, 326), (792, 320), (786, 392), (762, 416), (744, 376)],
            (222, 160, 88))
    ellipse((752, 404, 782, 438), (222, 160, 88))
    flour_puff(430, 224, 34, 150)
    flour_puff(700, 306, 28, 130)
    # motion lines: the loaf is winning
    for mx, my in [(828, 252), (846, 300), (820, 348)]:
        polyline([(mx, my), (mx + 52, my - 12)], (255, 244, 220), 9)
    # steam curls of triumph
    for sx in (440, 540, 640):
        pts = [(sx + 26 * math.sin(t / 22), 196 - t) for t in range(0, 44, 8)]
        polyline(pts, (255, 250, 238), 10)

    # banner: the verdict, attempt 47
    rounded_rect((222, 36, 802, 118), 40, (196, 84, 60),
                 outline=(255, 236, 200), width=6)
    text(512, 77, "LOAF ACHIEVED!", 42, (255, 246, 226), center=True)
    text(512, 140, "attempt 47, still warm", 26, (146, 74, 40), center=True)

    # floating flour motes in the warm light
    for _ in range(70):
        x, y = random.uniform(0, 1024), random.uniform(0, 800)
        r = random.uniform(2, 6)
        ellipse((x - r, y - r, x + r, y + r), (255, 250, 236), 130)


def downsample():
    """2x2 box average from the supersampled canvas to 1024x1024 RGB rows."""
    rows = []
    stride = W * 3
    for y in range(1024):
        top = (2 * y) * stride
        bot = top + stride
        row = bytearray(1024 * 3)
        for x in range(1024):
            i = top + x * 6
            j = bot + x * 6
            o = x * 3
            row[o] = (BUF[i] + BUF[i + 3] + BUF[j] + BUF[j + 3]) >> 2
            row[o + 1] = (BUF[i + 1] + BUF[i + 4] + BUF[j + 1]
                          + BUF[j + 4]) >> 2
            row[o + 2] = (BUF[i + 2] + BUF[i + 5] + BUF[j + 2]
                          + BUF[j + 5]) >> 2
        rows.append(bytes(row))
    return rows


def png_bytes(rows):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    raw = b"".join(b"\x00" + row for row in rows)
    ihdr = struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def main():
    scene()
    data = png_bytes(downsample())
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(data)
    try:
        os.chmod(path, 0o644)
    except OSError:
        pass
    print(path, len(data))


if __name__ == "__main__":
    main()
