#!/usr/bin/env python3
"""Deny Everything: The Cat on the Keyboard.

Pure standard library only. A small hand-written rasterizer draws one
1024x1024 picture: a huge orange tabby caught sitting on a keyboard,
one paw planted on a glowing ENTER key, the other raised in a shrug,
wide innocent eyes, while the monitor behind shows the gibberish it
just sent to everyone. Rendered at 2x and box-downsampled; the PNG is
hand-encoded with zlib + struct. No external assets or fonts.
"""
import math
import os
import struct
import sys
import zlib

SS = 2            # supersample factor
W = H = 1024      # final size
SW = W * SS       # working size
BUF = bytearray(SW * SW * 3)


# ---------------------------------------------------------------- raster
def _span(y, x0, x1, c):
    """Fill scaled row y from x0 to x1 (exclusive) with colour c."""
    if y < 0 or y >= SW:
        return
    if x0 < 0:
        x0 = 0
    if x1 > SW:
        x1 = SW
    if x1 <= x0:
        return
    i = (y * SW + x0) * 3
    BUF[i:i + (x1 - x0) * 3] = bytes(c) * (x1 - x0)


def rect(x, y, w, h, c):
    x0, y0 = int(round(x * SS)), int(round(y * SS))
    x1, y1 = int(round((x + w) * SS)), int(round((y + h) * SS))
    for yy in range(y0, y1):
        _span(yy, x0, x1, c)


def ellipse(cx, cy, rx, ry, c):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    y0, y1 = int(math.floor(cy - ry)), int(math.ceil(cy + ry))
    for yy in range(y0, y1):
        t = (yy + 0.5 - cy) / ry
        if -1.0 < t < 1.0:
            dx = rx * math.sqrt(1.0 - t * t)
            _span(yy, int(round(cx - dx)), int(round(cx + dx)), c)


def ellipse_ring(cx, cy, rx, ry, thick, c):
    """Outline of an ellipse: outer span minus inner span, per row."""
    cx, cy = cx * SS, cy * SS
    rx, ry, th = rx * SS, ry * SS, thick * SS
    irx, iry = max(rx - th, 1.0), max(ry - th, 1.0)
    y0, y1 = int(math.floor(cy - ry)), int(math.ceil(cy + ry))
    for yy in range(y0, y1):
        t = (yy + 0.5 - cy) / ry
        if not -1.0 < t < 1.0:
            continue
        dx = rx * math.sqrt(1.0 - t * t)
        ti = (yy + 0.5 - cy) / iry
        if -1.0 < ti < 1.0:
            di = irx * math.sqrt(1.0 - ti * ti)
            _span(yy, int(round(cx - dx)), int(round(cx - di)), c)
            _span(yy, int(round(cx + di)), int(round(cx + dx)), c)
        else:
            _span(yy, int(round(cx - dx)), int(round(cx + dx)), c)


def polygon(points, c):
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    y0, y1 = int(math.floor(min(ys))), int(math.ceil(max(ys)))
    n = len(pts)
    for yy in range(y0, y1):
        yc = yy + 0.5
        hits = []
        for i in range(n):
            x1, yy1 = pts[i]
            x2, yy2 = pts[(i + 1) % n]
            if (yy1 <= yc < yy2) or (yy2 <= yc < yy1):
                hits.append(x1 + (yc - yy1) * (x2 - x1) / (yy2 - yy1))
        hits.sort()
        for i in range(0, len(hits) - 1, 2):
            _span(yy, int(round(hits[i])), int(round(hits[i + 1])), c)


def rrect(x, y, w, h, r, c):
    rect(x + r, y, w - 2 * r, h, c)
    rect(x, y + r, w, h - 2 * r, c)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        ellipse(cx, cy, r, r, c)


def line(p1, p2, width, c):
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    ln = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / ln * width / 2.0, dx / ln * width / 2.0
    polygon([(p1[0] + nx, p1[1] + ny), (p2[0] + nx, p2[1] + ny),
             (p2[0] - nx, p2[1] - ny), (p1[0] - nx, p1[1] - ny)], c)
    ellipse(p1[0], p1[1], width / 2.0, width / 2.0, c)
    ellipse(p2[0], p2[1], width / 2.0, width / 2.0, c)


def polyline(points, width, c):
    for a, b in zip(points, points[1:]):
        line(a, b, width, c)


def arc(cx, cy, rx, ry, a0, a1, width, c):
    steps = max(8, int(abs(a1 - a0) / 6))
    pts = []
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    polyline(pts, width, c)


def vgrad(x, y, w, h, top, bot):
    steps = max(1, int(h // 2))
    for i in range(steps):
        t = i / max(steps - 1, 1)
        c = tuple(int(top[k] + (bot[k] - top[k]) * t) for k in range(3))
        rect(x, y + h * i / steps, w, h / steps + 1, c)


def teardrop(cx, cy, s, c):
    polygon([(cx, cy - s), (cx + s * 0.72, cy + s * 0.35),
             (cx - s * 0.72, cy + s * 0.35)], c)
    ellipse(cx, cy + s * 0.35, s * 0.72, s * 0.68, c)


# ------------------------------------------------------------------- font
# Hand-drawn bold 5x7 bitmap glyphs, only what the picture needs.
GLYPHS = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "C": (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "J": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "N": ("#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", ".#.#.", "..#..", "..#..", "..#..", ".#.#.", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "I": (".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    ";": (".....", "..#..", "..#..", ".....", "..#..", "..#..", ".#..."),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    ":": (".....", "..#..", "..#..", ".....", "..#..", "..#..", "....."),
    " ": (".....",) * 7,
}


def text(s, x, y, u, c):
    """Draw s with cell size u (glyph 5u wide, 7u tall, advance 6u)."""
    bw = u * 1.22  # block a touch wider than the pitch = bold strokes
    for ch in s:
        glyph = GLYPHS.get(ch.upper(), GLYPHS[" "])
        for row_i, row in enumerate(glyph):
            col = 0
            while col < 5:
                if row[col] == "#":
                    start = col
                    while col < 5 and row[col] == "#":
                        col += 1
                    rect(x + start * u, y + row_i * u,
                         (col - start - 1) * u + bw, bw, c)
                else:
                    col += 1
        x += 6 * u


def text_w(s, u):
    return len(s) * 6 * u - u


def text_c(s, cx, y, u, c):
    text(s, cx - text_w(s, u) / 2.0, y, u, c)


# ---------------------------------------------------------------- palette
NAVY_T, NAVY_B = (13, 17, 42), (42, 27, 58)
FRAME = (10, 13, 32)
SCREEN_T, SCREEN_B = (196, 224, 248), (158, 196, 238)
RED_T, RED_B = (238, 84, 72), (206, 44, 48)
WHITE = (255, 255, 255)
INK = (27, 42, 92)
GREEN = (28, 178, 92)
ORANGE = (246, 144, 32)
ORANGE_L = (252, 170, 66)
ORANGE_D = (204, 104, 18)
OUTLINE = (146, 74, 18)
CREAM = (255, 236, 204)
PINK = (248, 130, 160)
PINK_D = (232, 84, 128)
BROWN = (52, 32, 20)
KEY = (44, 54, 92)
KEY_L = (66, 78, 120)
BLUE_DROP = (96, 190, 248)
YELLOW = (252, 214, 96)


def draw():
    # ---- dark room ----------------------------------------------------
    vgrad(0, 0, W, H, NAVY_T, NAVY_B)
    for i in range(90):  # deterministic dust/stars
        sx = (i * 173 + 41) % 1024
        sy = (i * 269 + 17) % 720
        ellipse(sx, sy, 2, 2, (92, 104, 150))
    # screen-glow pool behind monitor and cat (layered solid halos)
    ellipse(512, 330, 545, 335, (20, 27, 60))
    ellipse(512, 330, 488, 290, (24, 35, 74))
    ellipse(512, 330, 432, 244, (31, 46, 92))
    rect(0, 728, W, 5, (86, 52, 92))          # desk line
    vgrad(0, 733, W, H - 733, (34, 24, 52), (20, 14, 36))

    # ---- monitor ------------------------------------------------------
    rrect(52, 34, 920, 312, 26, FRAME)
    vgrad(76, 56, 872, 266, SCREEN_T, SCREEN_B)
    vgrad(76, 56, 872, 74, RED_T, RED_B)      # red banner
    ellipse(120, 93, 25, 25, WHITE)           # alert badge
    text_c("!", 120, 79, 4.0, (214, 48, 52))
    text_c("SENT TO: EVERYONE", 548, 67, 7.4, WHITE)
    text("ASDFGHJKL;!!!", 90, 142, 7.9, INK)  # the gibberish
    ellipse(884, 248, 44, 44, WHITE)          # sent check
    ellipse(884, 248, 39, 39, GREEN)
    polyline([(864, 248), (878, 264), (906, 230)], 11, WHITE)

    # ---- keyboard (cat sits on it, so it goes down before the cat) ----
    polygon([(92, 730), (932, 730), (982, 1012), (42, 1012)], (22, 26, 52))
    line((92, 730), (932, 730), 5, (92, 106, 160))

    def key(x, y, w, h, label, fill=KEY, tc=(226, 234, 252), u=4.4):
        rrect(x, y, w, h, 10, KEY_L)
        rrect(x + 3, y + 3, w - 6, h - 6, 8, fill)
        if label:
            text_c(label, x + w / 2.0, y + h / 2.0 - 3.5 * u, u, tc)

    for i, ch in enumerate("QWERTYUIOP"):
        key(80 + i * 84, 744, 78, 58, ch)
    for i, ch in enumerate("ASDFGHJKL"):
        key(104 + i * 86, 812, 78, 58, ch)
    for i, ch in enumerate("ZXCVBNM"):
        key(118 + i * 86, 880, 78, 52, ch)
    key(196, 942, 452, 52, "SPACE", u=4.6)
    # the big red ENTER key, bottom right
    rrect(692, 840, 262, 158, 16, (140, 24, 34))
    vgrad(698, 846, 250, 146, (226, 52, 60), (178, 30, 44))
    text_c("ENTER", 823, 930, 7.0, WHITE)

    # ---- tail curled on the keys, left --------------------------------
    tail = [(300, 812), (196, 856), (128, 918), (140, 966), (198, 978)]
    polyline(tail, 56, ORANGE)
    for p1, p2 in (((196, 830), (216, 882)), ((128, 892), (176, 908)),
                   ((132, 940), (182, 940))):
        line(p1, p2, 15, ORANGE_D)
    ellipse(202, 974, 34, 30, CREAM)          # cream tail tip

    # ---- raised shrug arm + paw (behind the head) ---------------------
    arc(150, 400, 118, 118, 140, 215, 7, YELLOW)   # motion arcs
    arc(150, 400, 88, 88, 140, 215, 7, YELLOW)
    line((318, 640), (188, 448), 104, ORANGE)
    line((252, 540), (300, 512), 20, ORANGE_D)     # arm stripes
    line((222, 486), (268, 462), 20, ORANGE_D)
    ellipse(168, 398, 84, 80, ORANGE_L)
    ellipse_ring(168, 398, 84, 80, 5, OUTLINE)
    for tx, ty in ((112, 348), (150, 332), (190, 332), (226, 352)):
        ellipse(tx, ty, 19, 24, PINK)              # toe beans
    ellipse(168, 414, 34, 27, PINK)                # main pad

    # ---- ears ----------------------------------------------------------
    polygon([(282, 318), (318, 122), (452, 238)], ORANGE)
    polygon([(572, 238), (706, 122), (742, 318)], ORANGE)
    polygon([(312, 282), (334, 176), (408, 240)], PINK)
    polygon([(616, 240), (690, 176), (712, 282)], PINK)
    line((318, 122), (304, 104), 7, ORANGE_D)       # ear tufts
    line((318, 122), (332, 102), 7, ORANGE_D)
    line((706, 122), (692, 102), 7, ORANGE_D)
    line((706, 122), (720, 104), 7, ORANGE_D)

    # ---- body ----------------------------------------------------------
    ellipse(512, 742, 288, 212, ORANGE)
    ellipse_ring(512, 742, 288, 212, 5, OUTLINE)
    ellipse(512, 788, 146, 126, CREAM)             # belly
    for p1, p2 in (((268, 700), (330, 724)), ((282, 768), (344, 788)),
                   ((756, 700), (694, 724)), ((742, 768), (680, 788))):
        line(p1, p2, 18, ORANGE_D)                 # body stripes

    # ---- head ----------------------------------------------------------
    ellipse(512, 458, 308, 268, ORANGE)
    ellipse_ring(512, 458, 308, 268, 5, OUTLINE)
    arc(512, 470, 292, 252, 205, 335, 7, (255, 196, 120))  # rim light
    for fx in (438, 488, 538, 588):                # forehead stripes
        line((fx, 216), (fx + 6, 292), 21, ORANGE_D)
    for p1, p2 in (((238, 500), (316, 516)), ((246, 586), (322, 592)),
                   ((786, 500), (708, 516)), ((778, 586), (702, 592))):
        line(p1, p2, 17, ORANGE_D)                 # cheek stripes
    ellipse(512, 592, 156, 110, CREAM)             # muzzle
    ellipse(348, 578, 50, 21, (250, 158, 128))     # blush
    ellipse(676, 578, 50, 21, (250, 158, 128))

    # brows, raised in innocence
    arc(402, 444, 90, 112, 216, 324, 14, BROWN)
    arc(622, 444, 90, 112, 216, 324, 14, BROWN)

    # huge green eyes, staring at the viewer
    for ex in (402, 622):
        ellipse(ex, 452, 80, 90, WHITE)
        ellipse_ring(ex, 452, 80, 90, 7, BROWN)
        ellipse(ex, 458, 54, 64, (36, 176, 84))
        ellipse_ring(ex, 458, 54, 64, 5, (18, 120, 58))
        ellipse(ex, 466, 31, 43, (16, 20, 18))
        ellipse(ex - 18, 428, 17, 17, WHITE)
        ellipse(ex + 16, 486, 9, 9, WHITE)

    # nose + tiny "o" mouth
    polygon([(476, 554), (548, 554), (512, 590)], PINK_D)
    ellipse(512, 634, 25, 31, (96, 34, 44))
    ellipse_ring(512, 634, 25, 31, 5, BROWN)
    ellipse(512, 650, 15, 12, PINK)                # tongue

    # whiskers
    for p1, p2 in (((420, 566), (184, 524)), ((420, 592), (178, 592)),
                   ((420, 618), (188, 652)), ((604, 566), (840, 524)),
                   ((604, 592), (846, 592)), ((604, 618), (836, 652))):
        line(p1, p2, 6, WHITE)

    # sweat drops flying off the right cheek
    teardrop(830, 362, 46, BLUE_DROP)
    ellipse(816, 380, 11, 15, (220, 244, 255))
    teardrop(890, 448, 34, BLUE_DROP)
    ellipse(880, 462, 8, 11, (220, 244, 255))

    # ---- front-left paw planted on the keys ---------------------------
    ellipse(362, 908, 94, 50, ORANGE_L)
    ellipse_ring(362, 908, 94, 50, 5, OUTLINE)
    for tx in (314, 362, 410):
        line((tx, 874), (tx, 902), 7, ORANGE_D)
        ellipse(tx, 926, 17, 15, PINK)

    # ---- right arm + paw planted on ENTER -----------------------------
    line((690, 690), (812, 852), 112, ORANGE)
    line((716, 742), (772, 716), 19, ORANGE_D)
    line((756, 800), (812, 776), 19, ORANGE_D)
    ellipse(826, 876, 118, 60, ORANGE_L)
    ellipse_ring(826, 876, 118, 60, 5, OUTLINE)
    for tx in (752, 802, 852, 902):                # toe beans, outlined
        ellipse_ring(tx, 880, 23, 30, 6, ORANGE_D)
        line((tx, 862), (tx, 898), 6, ORANGE_D)

    # sparkles by the ENTER key
    for p1, p2 in (((962, 800), (990, 772)), ((652, 986), (680, 958)),
                   ((966, 982), (992, 1006))):
        line(p1, p2, 10, YELLOW)


# ------------------------------------------------------------------- PNG
def downsample():
    """Box-average the 2x buffer down to 1024x1024 RGB bytes."""
    src = BUF
    out = bytearray(W * H * 3)
    stride = SW * 3
    j = 0
    for oy in range(H):
        i0 = oy * 2 * stride
        i1 = i0 + stride
        for _ in range(W):
            out[j] = (src[i0] + src[i0 + 3] + src[i1] + src[i1 + 3]) >> 2
            out[j + 1] = (src[i0 + 1] + src[i0 + 4] +
                          src[i1 + 1] + src[i1 + 4]) >> 2
            out[j + 2] = (src[i0 + 2] + src[i0 + 5] +
                          src[i1 + 2] + src[i1 + 5]) >> 2
            i0 += 6
            i1 += 6
            j += 3
    return bytes(out)


def png_bytes(rgb):
    raw = bytearray()
    row = W * 3
    for y in range(H):
        raw.append(0)
        raw += rgb[y * row:(y + 1) * row]

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data +
                struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 6)) +
            chunk(b"IEND", b""))


def main():
    draw()
    data = png_bytes(downsample())
    out = None
    if len(sys.argv) > 1:
        out = sys.argv[1]
    elif os.environ.get("ENTRY_OUT"):
        out = os.environ["ENTRY_OUT"]
    if out:
        with open(out, "wb") as fh:
            fh.write(data)
    else:
        try:
            os.makedirs("/output", exist_ok=True)
            with open("/output/entry.png", "wb") as fh:
                fh.write(data)
            out = "/output/entry.png"
        except OSError:
            out = "./entry.png"
            with open(out, "wb") as fh:
                fh.write(data)
    try:
        os.chmod(out, 0o644)
    except OSError:
        pass


if __name__ == "__main__":
    main()
