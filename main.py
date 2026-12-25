#!/usr/bin/env python3
"""SHH... THE BAKERY IS CLOSED (the cat is baking anyway).

One bold, thumbnail-readable scene drawn with nothing but the Python
standard library: a huge orange cat in a chef hat and apron stands
centre frame at midnight, one paw pressed to its lips, the other
holding out a tray of gingerbread. Behind it a glowing oven, a
night-blue window with a crescent moon, a hanging CLOSED sign,
Christmas garland overhead and a trail of flour pawprints across
the counter. Few large flat shapes, dark outlines, warm-versus-blue
contrast -- the secret reads at a glance.

Rendered at 2x with a tiny span-fill rasteriser, box-downsampled to
1024x1024 and written as a PNG with a hand-rolled encoder.
"""

import math
import os
import struct
import zlib

S = 2                      # supersampling factor
W = H = 1024
BW, BH = W * S, H * S

# palette -----------------------------------------------------------------
INK    = (38, 24, 32)      # near-black plum outline
NAVY   = (24, 34, 74)      # night wall
NAVY_D = (16, 22, 52)
PANE   = (38, 62, 128)     # window night blue
PANE_D = (26, 44, 96)
MOON   = (250, 232, 170)
CREAM  = (252, 240, 214)
PAPER  = (255, 248, 230)
WOOD   = (122, 72, 44)
WOOD_D = (92, 52, 32)
WOOD_L = (156, 98, 58)
CAT    = (240, 144, 52)    # orange tabby
CAT_D  = (204, 104, 36)
CAT_L  = (252, 196, 128)
PINK   = (244, 130, 140)
RED    = (196, 40, 48)
RED_D  = (150, 28, 38)
GREEN  = (34, 116, 66)
GREEN_D = (22, 88, 50)
GREEN_L = (62, 152, 88)
GOLD   = (246, 184, 64)
OVEN   = (104, 44, 40)
OVEN_D = (76, 30, 30)
FIRE   = (252, 150, 40)
FIRE_L = (255, 206, 92)
FIRE_D = (232, 96, 28)
GINGER = (168, 104, 52)
GINGER_D = (128, 76, 38)
WHITE  = (255, 255, 255)
APRON  = (250, 244, 226)
TEAL   = (28, 110, 112)

buf = bytearray(BW * BH * 3)


def hline(y, x1, x2, c):
    if y < 0 or y >= BH:
        return
    x1 = max(0, x1); x2 = min(BW - 1, x2)
    if x2 < x1:
        return
    row = bytes(c) * (x2 - x1 + 1)
    i = (y * BW + x1) * 3
    buf[i:i + len(row)] = row


def rect(x, y, w, h, c):
    """Axis-aligned rectangle in output coordinates."""
    x0, y0 = int(x * S), int(y * S)
    x1, y1 = int((x + w) * S) - 1, int((y + h) * S) - 1
    for yy in range(y0, y1 + 1):
        hline(yy, x0, x1, c)


def ellipse(cx, cy, rx, ry, c):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    for yy in range(int(cy - ry), int(cy + ry) + 1):
        t = (yy - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        hline(yy, int(cx - dx), int(cx + dx), c)


def circle(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)


def ring(cx, cy, rx, ry, thick, c):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    ix, iy = rx - thick * S, ry - thick * S
    for yy in range(int(cy - ry), int(cy + ry) + 1):
        t = (yy - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        ti = (yy - cy) / iy if iy > 0 else 2
        if abs(ti) < 1:
            di = ix * math.sqrt(1 - ti * ti)
            hline(yy, int(cx - dx), int(cx - di), c)
            hline(yy, int(cx + di), int(cx + dx), c)
        else:
            hline(yy, int(cx - dx), int(cx + dx), c)


def poly(pts, c):
    pts = [(x * S, y * S) for x, y in pts]
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= yy < y2) or (y2 <= yy < y1):
                xs.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            hline(yy, int(xs[i]), int(xs[i + 1]), c)


def line(x1, y1, x2, y2, thick, c):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * 2))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, thick / 2, c)


def arc(cx, cy, r, a1, a2, thick, c):
    steps = max(8, int(abs(a2 - a1) * r / 4))
    prev = None
    for i in range(steps + 1):
        a = math.radians(a1 + (a2 - a1) * i / steps)
        p = (cx + r * math.cos(a), cy + r * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], thick, c)
        prev = p


def rrect(x, y, w, h, r, c):
    rect(x + r, y, w - 2 * r, h, c)
    rect(x, y + r, w, h - 2 * r, c)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        circle(cx, cy, r, c)


def outlined_ellipse(cx, cy, rx, ry, c, ow=7):
    ellipse(cx, cy, rx + ow, ry + ow, INK)
    ellipse(cx, cy, rx, ry, c)


# 5x7 bitmap font (only the letters the sign needs) ------------------------
FONT = {
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "!": ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
}


def text(s, cx, cy, scale, c):
    w = len(s) * 6 * scale - scale
    x = cx - w / 2
    y = cy - 7 * scale / 2
    for ch in s:
        glyph = FONT[ch]
        for row in range(7):
            for col in range(5):
                if glyph[row][col] == "1":
                    rect(x + col * scale, y + row * scale, scale, scale, c)
        x += 6 * scale


def star(cx, cy, r, c):
    poly([(cx, cy - r), (cx + r * 0.28, cy - r * 0.28),
          (cx + r, cy - r * 0.28), (cx + r * 0.45, cy + r * 0.12),
          (cx + r * 0.62, cy + r), (cx, cy + r * 0.42),
          (cx - r * 0.62, cy + r), (cx - r * 0.45, cy + r * 0.12),
          (cx - r, cy - r * 0.28), (cx - r * 0.28, cy - r * 0.28)], c)


def gingerbread(cx, cy, s):
    """A little gingerbread man, s = half-height."""
    circle(cx, cy - s * 0.72, s * 0.34, GINGER)                    # head
    line(cx - s * 0.62, cy - s * 0.25, cx + s * 0.62, cy - s * 0.25,
         s * 0.42, GINGER)                                         # arms
    line(cx, cy - s * 0.45, cx, cy + s * 0.35, s * 0.62, GINGER)   # body
    line(cx, cy + s * 0.3, cx - s * 0.45, cy + s * 0.95, s * 0.42, GINGER)
    line(cx, cy + s * 0.3, cx + s * 0.45, cy + s * 0.95, s * 0.42, GINGER)
    circle(cx - s * 0.13, cy - s * 0.78, s * 0.06, PAPER)
    circle(cx + s * 0.13, cy - s * 0.78, s * 0.06, PAPER)
    arc(cx, cy - s * 0.68, s * 0.16, 20, 160, s * 0.07, PAPER)
    for i, cc in enumerate((RED, GREEN_L, GOLD)):
        circle(cx, cy - s * 0.18 + i * s * 0.3, s * 0.09, cc)


def pawprint(cx, cy, s, c, flip=1):
    ellipse(cx, cy + s * 0.25, s * 0.55, s * 0.42, c)
    for dx, dy in ((-0.62, -0.28), (-0.22, -0.52), (0.22, -0.52), (0.62, -0.28)):
        ellipse(cx + dx * s * flip, cy + dy * s, s * 0.2, s * 0.27, c)


def scene():
    # ---- room: night wall, warm glow, wooden counter -------------------
    rect(0, 0, W, H, NAVY)
    for i in range(9):                       # faint wall planks
        rect(0, 96 + i * 96, W, 4, NAVY_D)
    ellipse(560, 560, 560, 470, (52, 44, 84))     # halo of oven warmth
    ellipse(560, 580, 440, 380, (84, 56, 74))
    ellipse(580, 610, 330, 290, (122, 72, 62))
    rect(0, 842, W, 182, WOOD)               # counter / floor band
    rect(0, 842, W, 16, WOOD_L)
    rect(0, 858, W, 6, WOOD_D)
    for x in range(40, W, 128):
        rect(x, 880, 5, 144, WOOD_D)

    # ---- window (left): night blue, moon, stars, wreath -----------------
    rrect(52, 128, 300, 400, 26, INK)
    rrect(64, 140, 276, 376, 20, WOOD_D)
    rrect(82, 158, 240, 340, 14, PANE)
    rect(82, 158, 240, 170, PANE_D)
    circle(150, 232, 44, MOON)               # crescent moon
    circle(176, 218, 40, PANE_D)
    for sx, sy, sr in ((262, 200, 13), (292, 268, 10), (120, 340, 11),
                       (250, 386, 12), (150, 440, 9), (300, 448, 9)):
        star(sx, sy, sr, MOON)
    for sx, sy in ((110, 300), (210, 250), (280, 330), (180, 400),
                   (120, 470), (240, 460), (300, 190)):
        circle(sx, sy, 5, WHITE)             # snow
    rect(194, 158, 16, 340, WOOD_D)          # mullions
    rect(82, 318, 240, 16, WOOD_D)
    rect(40, 516, 324, 26, WOOD)             # sill
    rect(40, 516, 324, 8, WOOD_L)
    # wreath on the lower-left window pane, clear of the tray
    ring(140, 424, 46, 46, 24, GREEN_D)
    ring(140, 424, 46, 46, 15, GREEN)
    for a in range(0, 360, 45):
        circle(140 + 39 * math.cos(math.radians(a)),
               424 + 39 * math.sin(math.radians(a)), 8,
               RED if a % 90 == 0 else GOLD)
    poly([(140, 464), (118, 496), (140, 487), (162, 496)], RED)   # bow
    circle(140, 468, 9, RED_D)

    # ---- clock at midnight, clear of the hat -----------------------------
    circle(606, 204, 52, INK)
    circle(606, 204, 45, CREAM)
    for a in range(0, 360, 30):
        circle(606 + 36 * math.cos(math.radians(a)),
               204 + 36 * math.sin(math.radians(a)), 4, INK)
    line(606, 204, 606, 172, 8, INK)         # both hands straight up
    line(606, 204, 619, 179, 6, RED)
    circle(606, 204, 6, RED)

    # ---- CLOSED sign, hanging crooked -----------------------------------
    line(742, 84, 726, 150, 5, CREAM)
    line(938, 84, 922, 150, 5, CREAM)
    poly([(700, 158), (956, 138), (966, 262), (710, 284)], INK)
    poly([(710, 166), (948, 147), (957, 254), (719, 274)], PAPER)
    poly([(722, 176), (936, 158), (943, 244), (730, 263)], RED)
    text("CLOSED", 833, 212, 6, PAPER)

    # ---- oven (right): big, glowing --------------------------------------
    rect(806, 300, 54, 120, OVEN_D)          # chimney pipe
    rect(796, 288, 74, 24, INK)
    rrect(668, 402, 330, 452, 30, INK)
    rrect(680, 414, 306, 428, 24, OVEN)
    rect(680, 414, 306, 74, OVEN_D)          # control band
    for dx in (736, 833, 930):               # dials
        circle(dx, 451, 27, INK)
        circle(dx, 451, 21, CREAM)
        line(dx, 451, dx + 13, 438, 6, RED)
        circle(dx, 451, 5, INK)
    rrect(712, 516, 242, 252, 90, INK)       # arched fire window
    rrect(724, 528, 218, 228, 82, FIRE_D)
    ellipse(833, 680, 96, 86, FIRE)
    ellipse(833, 706, 66, 56, FIRE_L)
    for fx, fh in ((772, 120), (833, 160), (894, 116)):   # flames
        poly([(fx - 30, 742), (fx, 742 - fh), (fx + 30, 742)], FIRE)
        poly([(fx - 16, 742), (fx, 742 - fh * 0.62), (fx + 16, 742)], FIRE_L)
    rect(724, 726, 218, 30, GINGER_D)        # baking shelf inside
    gingerbread(786, 682, 34)
    gingerbread(880, 682, 34)
    rect(712, 788, 242, 18, INK)             # oven handle bar
    for lx in (716, 922):
        rect(lx, 842, 26, 34, INK)           # feet

    # ---- garland across the top ------------------------------------------
    for i in range(13):
        gx = 20 + i * 82
        gy = 34 + (26 if i % 2 else 0)
        circle(gx, gy, 44, GREEN_D)
        circle(gx - 8, gy - 8, 34, GREEN)
    for i in range(12):
        gx = 60 + i * 82
        gy = 66 + (22 if i % 2 else 0)
        circle(gx, gy, 15, (RED, GOLD, TEAL, PINK)[i % 4])
        circle(gx - 5, gy - 5, 5, WHITE)
    for i in range(25):                      # fairy lights
        lx = 30 + i * 41
        ly = 92 + (16 if i % 2 else 0)
        circle(lx, ly, 7, FIRE_L)
        circle(lx, ly, 3, WHITE)

    # ---- THE CAT: huge, centre frame -------------------------------------
    # tail curling out to the right, striped
    arc(596, 742, 118, -64, 128, 52, INK)
    arc(596, 742, 118, -64, 128, 38, CAT)
    for a in (-30, 18, 66, 112):
        tx = 596 + 118 * math.cos(math.radians(a))
        ty = 742 + 118 * math.sin(math.radians(a))
        circle(tx, ty, 17, CAT_D)
    circle(596 + 118 * math.cos(math.radians(-64)),
           742 + 118 * math.sin(math.radians(-64)), 24, CAT_L)

    # body + apron
    outlined_ellipse(452, 716, 196, 178, CAT)
    poly([(356, 606), (548, 606), (584, 868), (320, 868)], INK)   # apron
    poly([(366, 614), (538, 614), (572, 858), (332, 858)], APRON)
    rect(366, 614, 172, 20, RED)             # apron bib trim
    rrect(404, 742, 96, 78, 12, TEAL)        # pocket
    star(452, 780, 26, GOLD)
    line(366, 640, 332, 700, 12, RED)        # apron straps
    line(538, 640, 572, 700, 12, RED)
    ellipse(368, 872, 62, 26, INK)           # feet
    ellipse(536, 872, 62, 26, INK)
    ellipse(368, 866, 56, 22, CAT)
    ellipse(536, 866, 56, 22, CAT)
    for fx in (340, 368, 396, 508, 536, 564):
        line(fx, 852, fx, 874, 5, CAT_D)

    # left arm out holding the tray
    line(330, 668, 196, 618, 66, INK)
    line(330, 668, 196, 618, 50, CAT)
    for t in (0.35, 0.62):
        circle(330 - 134 * t, 668 - 50 * t, 15, CAT_D)
    # tray of gingerbread
    ellipse(196, 596, 148, 30, INK)
    ellipse(196, 590, 140, 26, (196, 204, 214))
    ellipse(196, 586, 122, 20, (226, 232, 240))
    gingerbread(118, 528, 52)
    gingerbread(206, 512, 58)
    gingerbread(288, 532, 48)
    circle(196, 624, 34, INK)                # paw under tray
    circle(196, 620, 28, CAT_L)
    for dx in (-16, 0, 16):
        line(196 + dx, 600, 196 + dx, 622, 5, CAT_D)
    # (steam wisps tried and removed: they read as bones at thumbnail size)

    # head
    poly([(298, 408), (296, 262), (438, 352)], INK)     # ears peek past hat
    poly([(606, 408), (608, 262), (466, 352)], INK)
    poly([(312, 394), (312, 288), (424, 360)], CAT)
    poly([(592, 394), (592, 288), (480, 360)], CAT)
    poly([(324, 378), (326, 314), (398, 362)], PINK)
    poly([(580, 378), (578, 314), (506, 362)], PINK)
    outlined_ellipse(452, 472, 168, 148, CAT)
    ellipse(452, 540, 104, 72, CAT_L)        # muzzle patch
    for dx in (-56, 0, 56):                  # forehead stripes
        line(452 + dx, 338, 452 + dx, 386, 15, CAT_D)
    for sx, sy in ((308, 470), (312, 522), (596, 470), (592, 522)):
        line(sx, sy, sx + (34 if sx < 452 else -34), sy + 6, 13, CAT_D)
    # wide eyes, looking straight at the viewer: caught!
    for ex in (384, 520):
        ellipse(ex, 462, 42, 50, INK)
        ellipse(ex, 462, 36, 44, WHITE)
        ellipse(ex, 468, 24, 32, GREEN)
        ellipse(ex, 468, 13, 24, INK)
        circle(ex - 9, 450, 8, WHITE)
    arc(384, 402, 44, 205, 335, 11, INK)     # raised brows
    arc(520, 402, 44, 205, 335, 11, INK)
    poly([(428, 522), (476, 522), (452, 550)], PINK)    # nose
    arc(428, 552, 26, 15, 165, 8, INK)       # mouth
    arc(478, 552, 26, 15, 165, 8, INK)
    for wy, tilt in ((512, -16), (540, 0), (568, 16)):   # whiskers
        line(356, wy, 238, wy + tilt, 6, WHITE)
        line(548, wy, 666, wy + tilt, 6, WHITE)
    circle(336, 540, 26, (248, 170, 120))    # blush
    circle(568, 540, 26, (248, 170, 120))

    # chef hat, tall and puffy
    for hx, hy, hr in ((372, 300, 62), (452, 262, 76), (532, 300, 62),
                       (412, 322, 56), (492, 322, 56)):
        circle(hx, hy, hr + 7, INK)
    for hx, hy, hr in ((372, 300, 62), (452, 262, 76), (532, 300, 62),
                       (412, 322, 56), (492, 322, 56)):
        circle(hx, hy, hr, WHITE)
    rrect(344, 322, 216, 58, 18, INK)
    rrect(352, 330, 200, 44, 14, PAPER)
    rect(352, 362, 200, 12, RED)             # hat band stripe
    star(452, 262, 24, GOLD)                 # star on the hat

    # right arm up: paw pressed to lips -- SHH
    line(566, 680, 540, 566, 66, INK)
    line(566, 680, 540, 566, 50, CAT)
    circle(558, 626, 15, CAT_D)
    ellipse(520, 548, 40, 48, INK)           # the shushing paw
    ellipse(520, 548, 34, 42, CAT_L)
    for dx in (-18, 0, 18):
        line(520 + dx, 514, 520 + dx, 544, 6, CAT_D)
    ellipse(520, 566, 17, 12, PINK)          # paw pad

    # ---- flour pawprints trailing across the counter ---------------------
    pawprint(120, 946, 34, (252, 246, 232))
    pawprint(238, 982, 30, (246, 238, 222), flip=-1)
    pawprint(668, 962, 32, (252, 246, 232))
    pawprint(792, 996, 28, (246, 238, 222), flip=-1)
    pawprint(930, 950, 30, (252, 246, 232))
    ellipse(400, 926, 130, 18, (240, 228, 204))   # spilt flour under cat
    ellipse(520, 934, 110, 15, (246, 238, 220))
    ellipse(452, 920, 96, 13, (252, 246, 232))


def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        for x in range(W):
            i = (y * W + x) * 3
            for ch in range(3):
                total = 0
                for dy in range(S):
                    base = ((y * S + dy) * BW + x * S) * 3 + ch
                    for dx in range(S):
                        total += buf[base + dx * 3]
                out[i + ch] = total // (S * S)
    return bytes(out)


def write_png(path, pixels):
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    raw = b"".join(b"\x00" + pixels[y * W * 3:(y + 1) * W * 3]
                   for y in range(H))
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    scene()
    out_dir = os.environ.get("OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path, downsample())
    print(f"wrote {path}: {W}x{H} PNG, {size} bytes")


if __name__ == "__main__":
    main()
