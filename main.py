#!/usr/bin/env python3
"""Deny Everything: The Cat on the Keyboard.

Pure Python + PIL. Draws one 1024x1024 picture: a huge orange tabby
caught sitting on a keyboard, one paw planted on a glowing ENTER key,
the other raised in a shrug, wide innocent eyes, while the monitor
behind shows the gibberish it just sent to everyone.
"""
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

S = 2  # supersample factor, downscaled at the end for smooth edges
W = H = 1024

FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
]
MONO_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansMono-Bold.ttf",
]


def font(size, mono=False):
    for path in (MONO_CANDIDATES if mono else FONT_CANDIDATES):
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size * S)
            except Exception:
                pass
    try:
        return ImageFont.load_default(size=size * S)
    except Exception:
        return ImageFont.load_default()


def sc(box):
    return [v * S for v in box]


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def main():
    img = Image.new("RGB", (W * S, H * S), (16, 18, 38))
    d = ImageDraw.Draw(img, "RGBA")

    # ---- dark room: vertical gradient + screen-glow pool ----
    top, bot = (13, 16, 40), (38, 26, 54)
    for y in range(0, H, 4):
        d.rectangle(sc([0, y, W, y + 4]), fill=lerp(top, bot, y / H))
    glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse(sc([-180, -260, 1204, 560]), fill=(90, 170, 255, 90))
    gd.ellipse(sc([60, 560, 964, 1120]), fill=(255, 150, 60, 34))
    img.paste(Image.alpha_composite(img.convert("RGBA"),
                                    glow.filter(ImageFilter.GaussianBlur(90 * S))).convert("RGB"), (0, 0))
    d = ImageDraw.Draw(img, "RGBA")

    # dust / stars in the dark
    import random
    rng = random.Random(7)
    for _ in range(70):
        x, y, r = rng.uniform(0, W), rng.uniform(0, 640), rng.uniform(1, 3)
        d.ellipse(sc([x - r, y - r, x + r, y + r]), fill=(200, 220, 255, rng.randint(40, 130)))

    # ---- monitor (behind the cat, top of frame) ----
    d.rounded_rectangle(sc([58, 30, 966, 348]), 26 * S, fill=(24, 27, 44), outline=(70, 82, 120), width=4 * S)
    # screen: pale gradient
    for i in range(44):
        y0 = 52 + i * 6
        d.rectangle(sc([82, y0, 942, y0 + 6]), fill=lerp((232, 246, 255), (176, 216, 248), i / 44))
    d.rounded_rectangle(sc([82, 52, 942, 316]), 14 * S, outline=(120, 170, 220), width=3 * S)
    # mail header bar
    d.rounded_rectangle(sc([82, 52, 942, 118]), 14 * S, fill=(255, 92, 84))
    d.rectangle(sc([82, 92, 942, 118]), fill=(255, 92, 84))
    d.ellipse(sc([104, 68, 140, 104]), fill=(255, 255, 255))
    d.text((122 * S, 86 * S), "!", font=font(30), fill=(220, 40, 40), anchor="mm")
    d.text((512 * S, 87 * S), "SENT TO: EVERYONE", font=font(56), fill=(255, 255, 255), anchor="mm")
    # the gibberish it typed
    d.text((512 * S, 176 * S), "asdfghjkl;!!!", font=font(78, mono=True), fill=(28, 44, 92), anchor="mm")
    # green sent tick, right of gibberish
    d.ellipse(sc([836, 196, 920, 280]), fill=(38, 190, 96), outline=(255, 255, 255), width=5 * S)
    d.line(sc([856, 240, 874, 258]), fill=(255, 255, 255), width=11 * S)
    d.line(sc([874, 258, 902, 218]), fill=(255, 255, 255), width=11 * S)
    # monitor stand peeking behind cat
    d.rectangle(sc([470, 348, 554, 392]), fill=(24, 27, 44))

    # ---- desk ----
    d.polygon(sc([0, 742, 1024, 742, 1024, 1024, 0, 1024]), fill=(52, 34, 58))
    d.rectangle(sc([0, 742, 1024, 756]), fill=(86, 58, 92))

    # ---- keyboard: big trapezoid occupying the bottom third ----
    kb = [(96, 716), (928, 716), (1006, 1024), (18, 1024)]
    d.polygon(sc([v for p in kb for v in p]), fill=(30, 32, 54), outline=(96, 108, 150))
    d.line(sc([96, 716, 928, 716]), fill=(150, 170, 220), width=5 * S)

    def key(x, y, w, h, label, fill=(58, 64, 98), fg=(225, 235, 255), fsize=34, glowc=None):
        if glowc:
            gl = Image.new("RGBA", img.size, (0, 0, 0, 0))
            ImageDraw.Draw(gl).rounded_rectangle(sc([x - 16, y - 16, x + w + 16, y + h + 16]),
                                                 22 * S, fill=glowc + (150,))
            img.paste(Image.alpha_composite(img.convert("RGBA"),
                                            gl.filter(ImageFilter.GaussianBlur(22 * S))).convert("RGB"), (0, 0))
        dd = ImageDraw.Draw(img, "RGBA")
        dd.rounded_rectangle(sc([x, y + 7, x + w, y + h + 7]), 13 * S, fill=(18, 20, 36))
        dd.rounded_rectangle(sc([x, y, x + w, y + h]), 13 * S, fill=fill, outline=(130, 145, 190), width=3 * S)
        dd.rounded_rectangle(sc([x + 6, y + 5, x + w - 6, y + h * 0.42]), 10 * S, fill=(255, 255, 255, 36))
        if label:
            dd.text(((x + w / 2) * S, (y + h / 2) * S), label, font=font(fsize), fill=fg, anchor="mm")
        return dd

    # three legible rows, widening toward the viewer (perspective-ish)
    rows = [
        (730, 52, 108, 76, "QWERTYUIOP"),
        (792, 60, 96, 86, "ASDFGHJKL"),
        (862, 68, 84, 98, "ZXCVBNM"),
    ]
    for (y, h, x0, kw, letters) in rows:
        gap = 10
        total = len(letters) * kw + (len(letters) - 1) * gap
        x = 512 - total / 2 - (60 if y == 862 else 0)
        for ch in letters:
            # home-row keys the cat mashed glow faintly
            mashed = ch in "ASDFGHJKL" and y == 792
            key(x, y, kw, h, ch,
                fill=(96, 84, 60) if mashed else (58, 64, 98),
                fg=(255, 224, 150) if mashed else (225, 235, 255),
                fsize=30 if y == 730 else 34)
            x += kw + gap
    # spacebar, bottom centre-left; ENTER bottom-right, huge and glowing
    key(196, 942, 430, 66, "", fill=(50, 56, 88))
    d = ImageDraw.Draw(img, "RGBA")
    d.text((411 * S, 975 * S), "SPACE", font=font(26), fill=(160, 175, 215), anchor="mm")
    # ENTER label sits low on the key so the paw (planted above it) never hides the word
    d = key(692, 850, 268, 162, "", fill=(214, 44, 52), glowc=(255, 70, 60))
    d.text((826 * S, 982 * S), "ENTER", font=font(46), fill=(255, 255, 255), anchor="mm")

    # ---- cat shadow on the keyboard ----
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse(sc([210, 700, 830, 900]), fill=(0, 0, 0, 130))
    img.paste(Image.alpha_composite(img.convert("RGBA"),
                                    sh.filter(ImageFilter.GaussianBlur(26 * S))).convert("RGB"), (0, 0))
    d = ImageDraw.Draw(img, "RGBA")

    ORANGE = (245, 150, 52)
    ORANGE_D = (214, 108, 30)
    ORANGE_L = (255, 186, 96)
    CREAM = (255, 236, 204)
    INK = (52, 30, 22)

    # tail curling round the left side onto the keys, striped tip up
    d.line(sc([300, 800, 168, 856, 128, 930, 196, 978]), fill=ORANGE, width=64 * S, joint="curve")
    for (x, y) in [(176, 878), (150, 922), (172, 958)]:
        d.ellipse(sc([x - 30, y - 16, x + 30, y + 16]), fill=ORANGE_D)
    d.ellipse(sc([168, 946, 232, 1006]), fill=CREAM)

    # haunches / sitting body
    d.ellipse(sc([252, 560, 772, 920]), fill=ORANGE)
    d.ellipse(sc([252, 560, 772, 920]), outline=ORANGE_D, width=5 * S)
    # side shading
    d.arc(sc([252, 560, 772, 920]), 100, 255, fill=ORANGE_L, width=16 * S)
    d.arc(sc([262, 570, 762, 910]), -60, 80, fill=ORANGE_D, width=14 * S)
    # cream belly
    d.ellipse(sc([386, 640, 646, 918]), fill=CREAM)
    # body stripes
    for (x0, y0, x1, y1) in [(282, 668, 356, 692), (276, 734, 352, 756),
                             (742, 668, 668, 692), (748, 734, 672, 756)]:
        d.line(sc([x0, y0, x1, y1]), fill=ORANGE_D, width=14 * S)
    # hind feet splayed on the keys, toes
    for cx in (330,):
        d.ellipse(sc([cx - 88, 846, cx + 88, 936]), fill=ORANGE_L, outline=ORANGE_D, width=4 * S)
        for dx in (-46, 0, 46):
            d.line(sc([cx + dx, 866, cx + dx, 902]), fill=ORANGE_D, width=6 * S)
            d.ellipse(sc([cx + dx - 15, 892, cx + dx + 15, 922]), fill=(255, 170, 178))

    # raised shrug paw (viewer left): arm up beside the head, pad showing
    d.line(sc([356, 660, 214, 520, 168, 420]), fill=ORANGE, width=92 * S, joint="curve")
    d.line(sc([356, 660, 214, 520, 168, 420]), fill=ORANGE_L, width=34 * S, joint="curve")
    # paw pad + toe beans facing viewer
    d.ellipse(sc([88, 318, 248, 472]), fill=ORANGE_L, outline=ORANGE_D, width=5 * S)
    d.ellipse(sc([132, 396, 206, 452]), fill=(255, 150, 165))
    for (x, y) in [(114, 366), (150, 342), (190, 342), (222, 368)]:
        d.ellipse(sc([x - 19, y - 24, x + 19, y + 24]), fill=(255, 150, 165))
    # shrug motion arcs
    for r in (104, 138):
        d.arc(sc([168 - r, 397 - r, 168 + r, 397 + r]), 150, 235, fill=(255, 230, 150), width=8 * S)

    # ---- HEAD: huge, centre, tilted innocence ----
    hx, hy, hrx, hry = 512, 452, 292, 256
    # ears (slightly back), inner pink
    d.polygon(sc([268, 356, 300, 168, 452, 268]), fill=ORANGE, outline=ORANGE_D)
    d.polygon(sc([756, 356, 724, 168, 572, 268]), fill=ORANGE, outline=ORANGE_D)
    d.polygon(sc([302, 330, 322, 216, 414, 272]), fill=(255, 168, 178))
    d.polygon(sc([722, 330, 702, 216, 610, 272]), fill=(255, 168, 178))
    # ear tufts
    for (x, y, dx) in [(300, 172, -26), (724, 172, 26)]:
        d.line(sc([x, y, x + dx, y - 26]), fill=ORANGE_D, width=8 * S)
        d.line(sc([x, y, x + dx // 2, y - 32]), fill=ORANGE_D, width=8 * S)
    # face
    d.ellipse(sc([hx - hrx, hy - hry, hx + hrx, hy + hry]), fill=ORANGE)
    d.ellipse(sc([hx - hrx, hy - hry, hx + hrx, hy + hry]), outline=ORANGE_D, width=5 * S)
    # screen-glow rim light on top of head
    d.arc(sc([hx - hrx + 14, hy - hry + 14, hx + hrx - 14, hy + hry - 14]), 215, 325,
          fill=(170, 220, 255, 150), width=7 * S)
    # cream muzzle / chin
    d.ellipse(sc([392, 512, 632, 700]), fill=CREAM)
    d.ellipse(sc([330, 470, 470, 640]), fill=(255, 222, 182))
    d.ellipse(sc([554, 470, 694, 640]), fill=(255, 222, 182))
    d.ellipse(sc([392, 512, 632, 700]), fill=CREAM)
    # forehead tabby stripes (M)
    for (x0, x1) in [(430, 446), (482, 490), (534, 526), (578, 594)]:
        d.line(sc([x0, 232, x1, 316]), fill=ORANGE_D, width=17 * S)
    # cheek stripes
    for sgn in (-1, 1):
        for i, y in enumerate((486, 536, 586)):
            x = hx + sgn * (hrx - 18)
            d.line(sc([x, y, x - sgn * 74, y + 16]), fill=ORANGE_D, width=13 * S)

    # raised innocent brows
    d.arc(sc([338, 330, 486, 430]), 195, 330, fill=INK, width=13 * S)
    d.arc(sc([538, 330, 686, 430]), 210, 345, fill=INK, width=13 * S)
    # WIDE innocent eyes, staring straight at viewer
    for cx in (412, 612):
        d.ellipse(sc([cx - 72, 368, cx + 72, 516]), fill=(255, 255, 255), outline=INK, width=7 * S)
        d.ellipse(sc([cx - 46, 396, cx + 46, 500]), fill=(64, 168, 92))       # green iris
        d.ellipse(sc([cx - 27, 414, cx + 27, 488]), fill=(18, 16, 24))        # pupil
        d.ellipse(sc([cx - 20, 404, cx + 12, 440]), fill=(255, 255, 255))     # highlight
        d.ellipse(sc([cx + 12, 462, cx + 30, 482]), fill=(255, 255, 255, 220))
    # upper lids: half-mast guilty blink line
    d.arc(sc([340, 356, 484, 500]), 200, 340, fill=INK, width=10 * S)
    d.arc(sc([540, 356, 684, 500]), 200, 340, fill=INK, width=10 * S)

    # pink nose + tiny "o" mouth of denial
    d.polygon(sc([478, 556, 546, 556, 512, 592]), fill=(244, 110, 140), outline=(196, 70, 100))
    d.ellipse(sc([488, 604, 536, 656]), fill=(120, 44, 48), outline=INK, width=6 * S)
    d.ellipse(sc([498, 632, 526, 652]), fill=(244, 130, 150))
    # whiskers
    for sgn in (-1, 1):
        for (dy, tilt) in [(-26, -34), (0, 0), (26, 36)]:
            x0 = hx + sgn * 92
            d.line(sc([x0, 584 + dy, x0 + sgn * 236, 584 + dy + tilt]),
                   fill=(255, 250, 238), width=6 * S)
    # blush
    for cx in (330, 694):
        d.ellipse(sc([cx - 46, 556, cx + 46, 600]), fill=(255, 140, 140, 110))
    # sweat drop flying off (caught!)
    d.polygon(sc([806, 300, 770, 368, 842, 368]), fill=(120, 205, 255), outline=(70, 150, 225))
    d.ellipse(sc([768, 344, 844, 404]), fill=(120, 205, 255), outline=(70, 150, 225))
    d.ellipse(sc([786, 356, 806, 386]), fill=(225, 245, 255))
    d.polygon(sc([872, 392, 846, 440, 898, 440]), fill=(120, 205, 255))
    d.ellipse(sc([844, 422, 900, 466]), fill=(120, 205, 255))

    # ---- front leg down to ENTER, paw planted, key pressed ----
    d.line(sc([668, 656, 756, 776, 814, 862]), fill=ORANGE, width=104 * S, joint="curve")
    d.line(sc([668, 656, 756, 776, 814, 862]), fill=ORANGE_L, width=40 * S, joint="curve")
    for (x, y) in [(716, 726), (758, 790)]:
        d.line(sc([x - 40, y - 12, x + 40, y + 18]), fill=ORANGE_D, width=13 * S)
    # paw flattened on ENTER, toes splayed over the word
    d.ellipse(sc([712, 812, 928, 936]), fill=ORANGE_L, outline=ORANGE_D, width=5 * S)
    for dx in (-62, -21, 21, 62):
        cx = 820 + dx
        d.ellipse(sc([cx - 27, 848, cx + 27, 912]), fill=ORANGE_L, outline=ORANGE_D, width=4 * S)
        d.line(sc([cx, 862, cx, 896]), fill=ORANGE_D, width=6 * S)
    # press rings / impact ticks around ENTER
    for (x0, y0, x1, y1) in [(964, 820, 1000, 784),
                             (676, 976, 640, 1010), (964, 976, 998, 1010)]:
        d.line(sc([x0, y0, x1, y1]), fill=(255, 214, 90), width=11 * S)

    # vignette
    vg = Image.new("RGBA", img.size, (0, 0, 0, 0))
    vd = ImageDraw.Draw(vg)
    vd.ellipse(sc([-260, -260, 1284, 1284]), outline=(0, 0, 0, 170), width=180 * S)
    img.paste(Image.alpha_composite(img.convert("RGBA"),
                                    vg.filter(ImageFilter.GaussianBlur(90 * S))).convert("RGB"), (0, 0))

    img = img.resize((W, H), Image.LANCZOS)
    try:
        os.makedirs("/output", exist_ok=True)
        img.save("/output/entry.png", optimize=True)
    except Exception:
        img.save(os.path.join(os.getcwd(), "entry.png"), optimize=True)


if __name__ == "__main__":
    main()
