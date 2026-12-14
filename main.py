#!/usr/bin/env python3
"""Bip-7, attempt 47: a flour-dusted robot presents its first sourdough.

The reversal is in the posture: Bip is not holding the loaf up so much as
being slowly defeated by it, leaning back while the loaf leans the other
way, one floury footprint already sliding. Drawn procedurally with PIL at
2x and downscaled, so /output/entry.png is a clean 1024x1024 PNG.
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter, ImageFont

S = 2  # supersample factor
W = H = 1024 * S
random.seed(47)


def font(size, bold=True):
    names = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold
        else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ]
    for n in names:
        if os.path.exists(n):
            return ImageFont.truetype(n, size * S)
    return ImageFont.load_default()


def rr(d, box, r, **kw):
    d.rounded_rectangle([c * S for c in box], radius=r * S, **kw)


def el(d, box, **kw):
    d.ellipse([c * S for c in box], **kw)


def poly(d, pts, **kw):
    d.polygon([(x * S, y * S) for x, y in pts], **kw)


def line(d, pts, fill, width):
    d.line([(x * S, y * S) for x, y in pts], fill=fill, width=width * S,
           joint="curve")


def arc(d, box, a0, a1, fill, width):
    d.arc([c * S for c in box], a0, a1, fill=fill, width=width * S)


def gradient(top, bottom):
    img = Image.new("RGB", (W, H), top)
    px = img.load()
    for y in range(H):
        t = y / H
        c = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        for x in range(0, W, 4):
            for dx in range(4):
                px[x + dx, y] = c
    return img


def soft_shadow(img, box, blur=18, alpha=90):
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    el(ImageDraw.Draw(sh), box, fill=(60, 30, 10, alpha))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(blur * S)))


def flour_puff(d, cx, cy, r, alpha=200):
    for _ in range(14):
        a = random.uniform(0, 6.28)
        dist = random.uniform(0, r)
        pr = random.uniform(r * 0.25, r * 0.55)
        x, y = cx + dist * math.cos(a), cy + dist * math.sin(a) * 0.7
        el(d, (x - pr, y - pr * 0.8, x + pr, y + pr * 0.8),
           fill=(255, 252, 244, alpha))


def main():
    img = gradient((255, 214, 150), (232, 145, 92)).convert("RGBA")
    d = ImageDraw.Draw(img, "RGBA")

    # warm kitchen: window glow, simple shelf, hanging pans, tiled band
    el(d, (-260, -300, 520, 480), fill=(255, 236, 180, 120))
    rr(d, (688, 84, 952, 356), 26, fill=(255, 243, 205), outline=(146, 84, 48), width=10 * S)
    line(d, [(820, 84), (820, 356)], (146, 84, 48), 8)
    line(d, [(688, 220), (952, 220)], (146, 84, 48), 8)
    el(d, (842, 118, 926, 202), fill=(255, 196, 84))
    poly(d, [(700, 356), (820, 250), (940, 356)], fill=(214, 132, 84))
    rr(d, (56, 150, 330, 172), 8, fill=(146, 84, 48))
    for i, (jx, jc) in enumerate([(86, (196, 84, 60)), (150, (232, 170, 72)),
                                  (214, (110, 160, 120)), (272, (240, 230, 210))]):
        rr(d, (jx, 92 - (i % 2) * 14, jx + 44, 150), 10, fill=jc)
        rr(d, (jx + 4, 84 - (i % 2) * 14, jx + 40, 96 - (i % 2) * 14), 5, fill=(120, 70, 40))
    for px_ in (120, 216):
        line(d, [(px_, 196), (px_, 232)], (90, 60, 40), 7)
        el(d, (px_ - 42, 232, px_ + 42, 316), fill=(96, 104, 116))
        el(d, (px_ - 30, 244, px_ + 30, 304), fill=(140, 150, 164))

    # counter and floor
    poly(d, [(0, 790), (1024, 790), (1024, 1024), (0, 1024)], fill=(168, 96, 58))
    rr(d, (-10, 762, 1034, 806), 14, fill=(196, 122, 72))
    for i in range(7):
        line(d, [(i * 160, 806), (i * 160 - 60, 1024)], (146, 80, 46), 5)

    # flour sack knocked over, left: the scene of the crime
    poly(d, [(66, 790), (92, 656), (214, 640), (244, 790)], fill=(238, 222, 190))
    poly(d, [(92, 656), (214, 640), (226, 686), (84, 700)], fill=(222, 200, 160))
    d.text((128 * S, 712 * S), "FLOUR", font=font(30), fill=(150, 96, 54))
    flour_puff(d, 250, 782, 66, 190)
    flour_puff(d, 120, 640, 40, 150)

    soft_shadow(img, (300, 884, 760, 968), 16, 110)
    d = ImageDraw.Draw(img, "RGBA")

    # floury footprints trailing to Bip, one sliding sideways
    for fx, fy, ang in [(300, 906, 0), (368, 880, 0), (640, 918, 1)]:
        el(d, (fx - 34, fy - 14, fx + 34, fy + 14), fill=(255, 250, 238, 170))
        for t in range(3):
            el(d, (fx + 26 + t * 4, fy - 22 + t * 16, fx + 44 + t * 4, fy - 6 + t * 16),
               fill=(255, 250, 238, 170))

    # ---- Bip-7: squat round robot, leaning back under the loaf ----
    # legs and big shoes, knees bent, right foot skidding in flour
    line(d, [(452, 800), (438, 884)], (70, 92, 110), 44)
    line(d, [(578, 800), (626, 878)], (70, 92, 110), 44)
    el(d, (372, 876, 502, 932), fill=(196, 84, 60))
    el(d, (574, 868, 716, 924), fill=(196, 84, 60))
    rr(d, (372, 912, 502, 934), 10, fill=(120, 50, 36))
    rr(d, (574, 904, 716, 926), 10, fill=(120, 50, 36))
    flour_puff(d, 660, 920, 46, 180)

    # body: teal enamel, belly panel, apron dusted white
    el(d, (348, 520, 682, 856), fill=(64, 150, 152))
    el(d, (348, 520, 682, 856), outline=(38, 96, 100), width=8 * S)
    el(d, (384, 548, 560, 700), fill=(96, 182, 180, 160))
    poly(d, [(428, 592), (604, 592), (640, 826), (392, 826)], fill=(250, 244, 226))
    poly(d, [(428, 592), (604, 592), (612, 648), (420, 648)], fill=(238, 226, 200))
    line(d, [(428, 592), (392, 826)], (206, 188, 152), 6)
    line(d, [(604, 592), (640, 826)], (206, 188, 152), 6)
    # apron pocket with a wooden spoon and a recipe card: "47th try"
    rr(d, (470, 724, 566, 800), 12, outline=(206, 188, 152), width=6 * S)
    line(d, [(548, 724), (578, 652)], (176, 118, 66), 13)
    el(d, (558, 618, 600, 666), fill=(196, 140, 84))
    rr(d, (446, 668, 528, 736), 6, fill=(255, 253, 246), outline=(200, 180, 150), width=4 * S)
    d.text((456 * S, 680 * S), "try #47", font=font(24), fill=(150, 96, 54))
    # name tag
    rr(d, (440, 610, 540, 652), 10, fill=(255, 196, 84), outline=(170, 116, 40), width=4 * S)
    d.text((462 * S, 618 * S), "BIP-7", font=font(26), fill=(110, 66, 24))
    flour_puff(d, 440, 800, 42, 150)
    flour_puff(d, 612, 760, 34, 130)
    flour_puff(d, 430, 660, 26, 110)

    # arms raised, straining: segments up to the board
    line(d, [(386, 610), (300, 500), (318, 368)], (70, 92, 110), 40)
    line(d, [(648, 610), (742, 492), (724, 360)], (70, 92, 110), 40)
    for hx, hy in [(318, 364), (724, 356)]:
        el(d, (hx - 34, hy - 30, hx + 34, hy + 30), fill=(240, 170, 90))
        for f in (-20, 0, 20):
            line(d, [(hx + f, hy - 18), (hx + f, hy - 46)], (240, 170, 90), 13)

    # head: big dome, one eye squinting with pride, one wide with worry
    el(d, (356, 286, 676, 576), fill=(240, 248, 246))
    el(d, (356, 286, 676, 576), outline=(70, 92, 110), width=9 * S)
    # ears / side dials and antenna with a flour blob on top
    el(d, (322, 420, 372, 490), fill=(196, 84, 60))
    el(d, (660, 420, 710, 490), fill=(196, 84, 60))
    line(d, [(516, 292), (500, 226)], (70, 92, 110), 12)
    el(d, (472, 192, 532, 252), fill=(255, 196, 84))
    flour_puff(d, 502, 200, 30, 220)
    # face plate
    rr(d, (398, 356, 634, 536), 70, fill=(44, 62, 78))
    # left eye: proud squint, a happy arc; right eye: wide glowing
    arc(d, (428, 404, 500, 464), 200, 340, (140, 240, 220), 15)
    el(d, (536, 402, 600, 478), fill=(140, 240, 220))
    el(d, (556, 424, 584, 456), fill=(30, 60, 60))
    el(d, (562, 414, 580, 432), fill=(255, 255, 255))
    # raised brow over the wide eye, cheeks, small determined mouth
    arc(d, (530, 376, 606, 420), 200, 330, (140, 240, 220), 9)
    el(d, (414, 466, 466, 502), fill=(255, 150, 130, 170))
    el(d, (574, 466, 626, 502), fill=(255, 150, 130, 170))
    arc(d, (478, 462, 552, 522), 20, 160, (255, 220, 170), 11)
    # flour dusted across face and dome
    flour_puff(d, 430, 340, 52, 210)
    flour_puff(d, 610, 330, 44, 190)
    flour_puff(d, 516, 300, 40, 170)
    flour_puff(d, 392, 500, 34, 150)
    for _ in range(90):
        x = random.uniform(360, 680)
        y = random.uniform(290, 850)
        r = random.uniform(2, 7)
        el(d, (x - r, y - r, x + r, y + r), fill=(255, 252, 244, 200))

    # ---- the loaf: hilariously lopsided, sliding right off the board ----
    # board, tilted, held clear above the face so both eyes read
    poly(d, [(238, 344), (806, 296), (818, 332), (250, 382)], fill=(176, 118, 66))
    poly(d, [(238, 344), (806, 296), (810, 314), (242, 362)], fill=(202, 146, 90))
    # loaf body: tall left shoulder sagging to a low right tail, smooth curve
    loaf = []
    for i in range(25):
        t = i / 24
        x = 330 + 470 * t
        top = 330 - 118 * math.sin(math.pi * (0.12 + 0.62 * t)) + 58 * t * t
        loaf.append((x, top))
    loaf += [(800, 330), (700, 344), (520, 354), (380, 352), (330, 344)]
    poly(d, loaf, fill=(214, 146, 72))
    el(d, (360, 222, 640, 330), fill=(238, 178, 96, 120))
    poly(d, [(640, 252), (716, 286), (792, 322), (800, 330), (700, 344),
             (648, 312)], fill=(192, 120, 56, 160))
    # scoring slashes, sliding downhill with the sag
    for sx, sy in [(420, 238), (500, 228), (578, 244), (650, 272)]:
        line(d, [(sx - 34, sy + 16), (sx + 36, sy - 14)], (250, 222, 170), 15)
        line(d, [(sx - 34, sy + 22), (sx + 36, sy - 8)], (170, 104, 48), 5)
    # a drip of dough escaping over the board edge
    poly(d, [(748, 326), (792, 320), (786, 392), (762, 416), (744, 376)],
         fill=(222, 160, 88))
    el(d, (752, 404, 782, 438), fill=(222, 160, 88))
    flour_puff(d, 430, 224, 34, 150)
    flour_puff(d, 700, 306, 28, 130)
    # motion lines: the loaf is winning
    for mx, my in [(828, 252), (846, 300), (820, 348)]:
        line(d, [(mx, my), (mx + 52, my - 12)], (255, 244, 220), 9)
    # steam curls of triumph
    for sx in (440, 540, 640):
        pts = [(sx + 26 * math.sin(t / 22), 176 - t) for t in range(0, 70, 8)]
        line(d, pts, (255, 250, 238), 10)

    # banner: the verdict, attempt 47
    rr(d, (262, 36, 762, 118), 40, fill=(196, 84, 60), outline=(255, 236, 200), width=6 * S)
    d.text((512 * S, 77 * S), "LOAF ACHIEVED!", font=font(46),
           fill=(255, 246, 226), anchor="mm")
    d.text((512 * S, 140 * S), "attempt 47, still warm", font=font(26),
           fill=(146, 74, 40), anchor="mm")

    # floating flour motes in the warm light
    for _ in range(70):
        x, y = random.uniform(0, 1024), random.uniform(0, 800)
        r = random.uniform(2, 6)
        el(d, (x - r, y - r, x + r, y + r), fill=(255, 250, 236, 130))

    out = img.convert("RGB").resize((1024, 1024), Image.LANCZOS)
    os.makedirs("/output", exist_ok=True)
    try:
        os.chmod("/output", 0o755)
    except OSError:
        pass
    path = "/output/entry.png"
    out.save(path, "PNG", optimize=True)
    os.chmod(path, 0o644)
    print(path, os.path.getsize(path))


if __name__ == "__main__":
    main()
