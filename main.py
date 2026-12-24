#!/usr/bin/env python3
"""PAWS ONLY - a cat secretly running a Christmas bakery.

Pure standard library. Renders a 1024x1024 storybook illustration with a
tiny span-fill rasteriser at 2x supersampling, then writes /output/entry.png
with a hand-rolled PNG encoder. No third-party packages.
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2                      # supersampling factor
CW, CH = W * SS, H * SS
buf = bytearray(CW * CH * 3)


def C(hexstr):
    h = hexstr.lstrip('#')
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def span(y, x0, x1, col, alpha=255):
    """Fill one horizontal span (canvas coords, already supersampled)."""
    if y < 0 or y >= CH:
        return
    x0 = max(0, x0)
    x1 = min(CW - 1, x1)
    if x1 < x0:
        return
    base = (y * CW + x0) * 3
    n = x1 - x0 + 1
    if alpha >= 255:
        buf[base:base + n * 3] = bytes(col) * n
    else:
        a = alpha / 255.0
        ia = 1.0 - a
        r, g, b = col
        for i in range(base, base + n * 3, 3):
            buf[i] = int(buf[i] * ia + r * a)
            buf[i + 1] = int(buf[i + 1] * ia + g * a)
            buf[i + 2] = int(buf[i + 2] * ia + b * a)


def S(v):
    return int(round(v * SS))


def rect(x, y, w, h, col, alpha=255):
    for yy in range(S(y), S(y + h)):
        span(yy, S(x), S(x + w) - 1, col, alpha)


def rrect(x, y, w, h, r, col, alpha=255):
    for yy in range(S(y), S(y + h)):
        fy = yy / SS
        dy = 0.0
        if fy < y + r:
            dy = (y + r) - fy
        elif fy > y + h - r:
            dy = fy - (y + h - r)
        inset = 0.0
        if dy > 0:
            inset = r - math.sqrt(max(0.0, r * r - dy * dy))
        span(yy, S(x + inset), S(x + w - inset) - 1, col, alpha)


def ellipse(cx, cy, rx, ry, col, alpha=255):
    for yy in range(S(cy - ry), S(cy + ry) + 1):
        fy = (yy / SS - cy) / ry
        if abs(fy) > 1:
            continue
        dx = rx * math.sqrt(1 - fy * fy)
        span(yy, S(cx - dx), S(cx + dx), col, alpha)


def circle(cx, cy, r, col, alpha=255):
    ellipse(cx, cy, r, r, col, alpha)


def ring(cx, cy, r, thick, col, alpha=255, a0=0.0, a1=360.0):
    steps = max(24, int(r * 2))
    for i in range(steps + 1):
        t = math.radians(a0 + (a1 - a0) * i / steps)
        circle(cx + r * math.cos(t), cy + r * math.sin(t), thick / 2, col, alpha)


def poly(pts, col, alpha=255):
    ys = [p[1] for p in pts]
    for yy in range(S(min(ys)), S(max(ys)) + 1):
        fy = yy / SS
        xs = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= fy < y2) or (y2 <= fy < y1):
                xs.append(x1 + (fy - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(yy, S(xs[i]), S(xs[i + 1]), col, alpha)


def line(x1, y1, x2, y2, thick, col, alpha=255):
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(2, int(dist / max(1.0, thick * 0.4)))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, thick / 2, col, alpha)


def curve(pts, thick, col, alpha=255):
    """Quadratic-ish smooth curve through control points (Catmull-Rom)."""
    ext = [pts[0]] + list(pts) + [pts[-1]]
    for i in range(len(ext) - 3):
        p0, p1, p2, p3 = ext[i:i + 4]
        for j in range(21):
            t = j / 20
            t2, t3 = t * t, t * t * t
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t +
                       (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 +
                       (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t +
                       (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 +
                       (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            circle(x, y, thick / 2, col, alpha)


# 5x7 bitmap font (only the glyphs the picture needs, plus the alphabet)
FONT = {
    'A': ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    'B': ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    'C': ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    'D': ["11100", "10010", "10001", "10001", "10001", "10010", "11100"],
    'E': ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    'F': ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    'G': ["01110", "10001", "10000", "10111", "10001", "10001", "01111"],
    'H': ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    'I': ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    'K': ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    'L': ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    'M': ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    'N': ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    'O': ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    'P': ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    'R': ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    'S': ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    'T': ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    'U': ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    'W': ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    'Y': ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    '0': ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    '1': ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    '2': ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    '3': ["11111", "00010", "00100", "00010", "00001", "10001", "01110"],
    ':': ["00000", "01100", "01100", "00000", "01100", "01100", "00000"],
    '!': ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
    ' ': ["00000"] * 7,
}


def text_width(s, scale):
    return len(s) * 6 * scale - scale


def text(s, cx, y, scale, col, alpha=255):
    x = cx - text_width(s, scale) / 2
    for ch in s.upper():
        glyph = FONT.get(ch, FONT[' '])
        for row in range(7):
            for col_i in range(5):
                if glyph[row][col_i] == '1':
                    rect(x + col_i * scale, y + row * scale, scale, scale,
                         col, alpha)
        x += 6 * scale


def star(cx, cy, r, col, alpha=255, rot=-90):
    pts = []
    for i in range(10):
        rad = r if i % 2 == 0 else r * 0.45
        t = math.radians(rot + i * 36)
        pts.append((cx + rad * math.cos(t), cy + rad * math.sin(t)))
    poly(pts, col, alpha)


# ---------------------------------------------------------------- palette
CREAM = C('#f6dfae')
WALL = C('#eecfa0')
WALL_D = C('#e2b87e')
GREEN = C('#1f5c46')
GREEN_D = C('#17452f')
RED = C('#b3312c')
RED_D = C('#8e2622')
GOLD = C('#f2b63c')
AMBER = C('#f7c65c')
NAVY = C('#1d2c52')
NAVY_D = C('#141f3d')
WOOD = C('#8a5a33')
WOOD_D = C('#6e4525')
GINGER = C('#b06a2e')
GINGER_D = C('#8f5222')
WHITE = C('#fff8ec')
INK = C('#3a2a20')
CAT = C('#e8862e')
CAT_D = C('#c96a1d')
CAT_L = C('#f7e3c2')
PINK = C('#e88ca0')


def background():
    rect(0, 0, W, H, WALL)
    # warm wall panels
    for x in range(0, W, 128):
        rect(x, 0, 3, 700, WALL_D, 90)
    rect(0, 660, W, 364, WOOD_D)                    # floor
    for y in range(700, H, 64):
        rect(0, y, W, 4, C('#5b3a1e'))
    for x in range(40, W, 170):
        rect(x, 664, 4, 360, C('#5b3a1e'), 120)
    # big warm glow behind the cat
    for r, a in [(520, 26), (420, 34), (320, 44)]:
        circle(512, 430, r, C('#ffd98a'), a)


def window():
    # arched snowy window, left
    rrect(52, 96, 252, 380, 110, WOOD_D)
    rrect(68, 112, 220, 348, 96, NAVY)
    # moon + stars + snow
    circle(228, 186, 34, C('#f7e8b0'))
    circle(214, 176, 30, NAVY)
    import random
    rng = random.Random(7)
    for _ in range(90):
        x = rng.uniform(84, 272)
        y = rng.uniform(128, 430)
        circle(x, y, rng.uniform(1.6, 3.4), WHITE, rng.randint(120, 235))
    ellipse(178, 452, 120, 42, C('#dfe9f7'))        # snow drift
    ellipse(120, 438, 70, 30, C('#eef4fc'))
    # muntins
    rect(172, 112, 10, 348, WOOD_D)
    rect(68, 282, 220, 10, WOOD_D)
    # sill + tiny plant
    rrect(40, 470, 276, 22, 8, WOOD)
    ellipse(178, 466, 130, 14, WHITE)
    # wreath on the window
    ring(178, 356, 52, 26, GREEN)
    ring(178, 356, 52, 26, GREEN_D, 90, 20, 200)
    for ang in range(0, 360, 36):
        t = math.radians(ang)
        circle(178 + 52 * math.cos(t), 356 + 52 * math.sin(t), 7, RED)
    poly([(178, 414), (152, 438), (166, 452), (178, 438), (190, 452),
          (204, 438)], RED)                          # bow


def oven():
    # brick oven, right of the cat, fire glowing, pies inside
    rrect(648, 330, 196, 330, 26, C('#9c4a34'))
    for y in range(352, 650, 34):
        rect(656, y, 180, 4, C('#7e3a28'), 160)
    for i, x in enumerate(range(690, 840, 44)):
        for y in range(352 + (i % 2) * 17, 650, 34):
            rect(x, y, 4, 30, C('#7e3a28'), 130)
    # arched mouth
    rrect(678, 392, 136, 168, 62, C('#2e1a12'))
    rrect(690, 404, 112, 144, 52, C('#57260f'))
    for r, a in [(86, 60), (62, 90), (40, 130)]:
        circle(746, 520, r, C('#ff9a2e'), a)
    # flames
    for dx, h, col in [(-38, 62, '#ff7a1a'), (-14, 84, '#ffa02e'),
                       (12, 72, '#ff7a1a'), (36, 54, '#ffc23c'),
                       (0, 52, '#ffe08a')]:
        poly([(746 + dx - 15, 548), (746 + dx, 548 - h),
              (746 + dx + 15, 548)], C(col))
    rect(690, 544, 112, 10, C('#3a2013'))
    # pies on the rack above the fire
    for dx in (-36, 0, 36):
        ellipse(746 + dx, 452, 24, 11, C('#d99a4a'))
        ellipse(746 + dx, 448, 19, 8, C('#eebd76'))
        star(746 + dx, 446, 7, GINGER_D)
    # chimney pipe + hanging mitt
    rect(728, 262, 40, 74, C('#6b6f78'))
    rect(720, 252, 56, 16, C('#565b64'))
    curve([(862, 380), (880, 420), (876, 462)], 26, RED)
    circle(876, 472, 17, RED)
    rect(858, 368, 34, 16, WHITE)


def door_and_clock():
    # door, far right, with the CLOSED sign the humans left behind
    rrect(856, 120, 140, 540, 14, GREEN_D)
    rrect(872, 140, 108, 240, 10, NAVY)
    import random
    rng = random.Random(11)
    for _ in range(36):
        circle(rng.uniform(884, 968), rng.uniform(152, 368),
               rng.uniform(1.5, 3), WHITE, rng.randint(110, 220))
    ellipse(926, 378, 62, 22, C('#dfe9f7'))
    rect(872, 392, 108, 8, GREEN)
    rrect(872, 420, 108, 210, 10, GREEN)
    circle(968, 470, 9, GOLD)
    # hanging sign
    line(896, 196, 916, 232, 3, INK)
    line(956, 196, 936, 232, 3, INK)
    rrect(876, 232, 100, 56, 8, C('#fdf3d8'))
    rrect(876, 232, 100, 56, 8, RED, 0)
    text('CLOSED', 926, 250, 2.55, RED_D)
    # clock: three minutes past midnight
    circle(742, 122, 48, WOOD_D)
    circle(742, 122, 40, WHITE)
    for ang in range(0, 360, 30):
        t = math.radians(ang)
        circle(742 + 32 * math.cos(t), 122 + 32 * math.sin(t), 3, INK)
    line(742, 122, 742, 94, 6, INK)                  # minute hand ~12
    line(742, 122, 754, 134, 7, INK)                 # hour hand just past 12
    circle(742, 122, 6, RED)


def shelf():
    # shelf of jars and loaves above the oven side
    rect(618, 300, 226, 14, WOOD)
    rect(618, 314, 226, 5, WOOD_D)
    jars = [(648, '#c94f43'), (692, '#e8a13c'), (736, '#7ba05b'),
            (780, '#b3312c'), (818, '#e8dcc0')]
    for x, col in jars:
        rrect(x - 17, 252, 34, 48, 8, C(col))
        rrect(x - 13, 240, 26, 14, 5, WOOD_D)
        circle(x, 276, 9, WHITE, 200)
    # loaves on a lower shelf, left of oven
    rect(330, 318, 150, 12, WOOD)
    for x in (362, 408, 452):
        ellipse(x, 300, 26, 17, C('#d99a4a'))
        for dx in (-12, 0, 12):
            line(x + dx - 5, 290, x + dx + 5, 298, 4, C('#b57a33'))


def garland():
    # two swags of string lights across the top
    cols = ['#ff5a4e', '#ffc23c', '#5ec46a', '#5aa7ff', '#ff8ac2']
    for (x0, x1, sag) in [(10, 520, 92), (500, 1014, 92)]:
        pts = []
        for i in range(25):
            t = i / 24
            x = x0 + (x1 - x0) * t
            y = 26 + sag * 4 * t * (1 - t)
            pts.append((x, y))
        curve(pts, 4, GREEN_D)
        for i in range(1, 12):
            t = i / 12
            x = x0 + (x1 - x0) * t
            y = 26 + sag * 4 * t * (1 - t)
            col = C(cols[i % len(cols)])
            circle(x, y + 16, 17, col, 70)           # halo
            rect(x - 4, y, 8, 10, INK)
            ellipse(x, y + 20, 9, 12, col)
            circle(x - 3, y + 16, 3, WHITE, 220)
    # pine swag with baubles under the clock
    curve([(368, 210), (460, 242), (560, 248), (660, 238), (756, 206)],
          15, GREEN)
    curve([(368, 210), (460, 242), (560, 248), (660, 238), (756, 206)],
          8, C('#2c7a57'))
    for i, x in enumerate(range(360, 780, 52)):
        y = 246 - abs(x - 560) * 0.16
        circle(x, y + 12, 10, C(cols[i % len(cols)]))
        circle(x - 3, y + 8, 3, WHITE, 220)



def pawprint(x, y, s, col, alpha=255, rot=0):
    t = math.radians(rot)
    def rotp(dx, dy):
        return (x + dx * math.cos(t) - dy * math.sin(t),
                y + dx * math.sin(t) + dy * math.cos(t))
    px, py = rotp(0, s * 0.4)
    ellipse(px, py, s * 0.62, s * 0.5, col, alpha)
    for dx, dy in [(-0.75, -0.35), (-0.28, -0.62), (0.28, -0.62),
                   (0.75, -0.35)]:
        px, py = rotp(dx * s, dy * s)
        ellipse(px, py, s * 0.24, s * 0.32, col, alpha)


def cat():
    # tail curling up on the left, tip ringing the service bell
    curve([(400, 690), (292, 648), (258, 528), (282, 432), (338, 392)],
          44, CAT)
    for (x, y) in [(272, 574), (262, 500), (292, 440)]:
        circle(x, y, 23, CAT_D, 150)
    circle(344, 390, 24, CAT_L)                     # tail tip
    # service bell held by the tail tip
    ellipse(372, 376, 30, 22, GOLD)
    rect(340, 392, 64, 8, C('#c98f1f'))
    circle(372, 352, 8, C('#c98f1f'))
    for ang in (-50, -25, 0, 25, 50):               # ring! ring!
        t = math.radians(ang - 90)
        line(372 + 44 * math.cos(t), 376 + 44 * math.sin(t),
             372 + 58 * math.cos(t), 376 + 58 * math.sin(t), 5, GOLD)

    # body behind the counter, red-striped apron over a cream chest
    ellipse(512, 640, 168, 170, CAT)
    ellipse(512, 668, 104, 128, CAT_L)
    poly([(428, 560), (596, 560), (628, 760), (396, 760)], RED)
    for x in range(440, 600, 36):
        poly([(x, 560), (x + 16, 560), (x + 26, 760), (x + 6, 760)], WHITE,
             190)
    rrect(462, 640, 100, 74, 12, RED_D)             # apron pocket
    pawprint(512, 676, 22, WHITE)
    # neckerchief
    poly([(452, 528), (572, 528), (512, 596)], GREEN)
    circle(512, 540, 14, GOLD)

    # left arm piping icing onto the gingerbread house roof
    curve([(404, 596), (362, 562), (338, 532)], 52, CAT)
    circle(340, 530, 30, CAT)
    poly([(282, 466), (342, 492), (302, 576), (288, 564)], WHITE)  # piping bag
    poly([(296, 500), (330, 514), (314, 548), (300, 540)], PINK)
    poly([(288, 564), (302, 576), (292, 594)], C('#c9c9c9'))
    curve([(292, 594), (284, 606), (294, 616)], 6, WHITE)
    for dx in (-16, 0, 16):
        line(340 + dx, 552, 340 + dx, 564, 5, CAT_D)
    # right arm holding a tray of mince pies high
    curve([(620, 590), (700, 560), (742, 512)], 52, CAT)
    circle(746, 506, 30, CAT)
    ellipse(746, 478, 104, 20, C('#9aa3ad'))         # tray
    ellipse(746, 472, 104, 18, C('#c3ccd4'))
    for dx in (-64, -22, 22, 64):
        ellipse(746 + dx, 458, 27, 13, C('#d99a4a'))
        ellipse(746 + dx, 453, 21, 9, C('#eebd76'))
        star(746 + dx, 450, 8, GINGER_D)
    for dx in (-44, 0, 44):                          # steam curls
        curve([(746 + dx, 436), (736 + dx, 414), (754 + dx, 396),
               (744 + dx, 376)], 6, WHITE, 170)

    # head: big, round, caught-in-the-act
    poly([(378, 326), (368, 196), (476, 258)], CAT)  # ears
    poly([(646, 326), (656, 196), (548, 258)], CAT)
    poly([(394, 304), (390, 226), (452, 262)], PINK)
    poly([(630, 304), (634, 226), (572, 262)], PINK)
    ellipse(512, 396, 158, 142, CAT)
    ellipse(512, 452, 104, 78, CAT_L)                # muzzle
    # tabby stripes
    for dx, dy, ln in [(-70, -118, 34), (-24, -134, 40), (24, -134, 40),
                       (70, -118, 34)]:
        line(512 + dx, 396 + dy, 512 + dx, 396 + dy + ln, 13, CAT_D, 200)
    for sx in (-1, 1):
        for dy in (-6, 34):
            line(512 + sx * 128, 396 + dy, 512 + sx * 148, 396 + dy + 8,
                 11, CAT_D, 170)
    # chef hat, slightly askew
    ellipse(512, 238, 128, 62, WHITE)
    circle(438, 216, 56, WHITE)
    circle(512, 196, 66, WHITE)
    circle(586, 216, 56, WHITE)
    rrect(420, 252, 184, 52, 16, C('#f3ead8'))
    rect(420, 292, 184, 10, C('#e0d2b4'))
    star(512, 276, 13, GOLD)
    # wide guilty eyes looking straight at the viewer
    for sx in (-1, 1):
        ellipse(512 + sx * 62, 392, 37, 44, WHITE)
        ellipse(512 + sx * 62, 398, 20, 27, C('#2e7d4f'))
        ellipse(512 + sx * 62, 398, 9, 20, INK)
        circle(512 + sx * 54, 384, 8, WHITE)
        circle(512 + sx * 70, 408, 4, WHITE, 200)
        # raised worried brows
        curve([(512 + sx * 96, 338), (512 + sx * 62, 324),
               (512 + sx * 30, 334)], 9, CAT_D)
    # nose + small o mouth + flour on the whiskers
    poly([(496, 446), (528, 446), (512, 464)], PINK)
    ellipse(512, 492, 15, 18, C('#7a3b2e'))
    ellipse(512, 496, 9, 10, C('#a34a3a'))
    for sx in (-1, 1):
        for dy, tilt in [(-8, -14), (6, 0), (20, 14)]:
            line(512 + sx * 44, 462 + dy, 512 + sx * 168, 462 + dy + tilt,
                 4, WHITE, 230)
    circle(452, 470, 17, WHITE, 215)                 # flour smudges
    circle(576, 458, 13, WHITE, 200)
    circle(512, 430, 10, WHITE, 190)
    pawprint(610, 486, 15, WHITE, 220, 24)           # flour paw on cheek


def gingerbread_man(x, y, s, icing):
    circle(x, y - s * 0.62, s * 0.34, GINGER)
    ellipse(x, y, s * 0.4, s * 0.55, GINGER)
    line(x - s * 0.35, y - s * 0.2, x - s * 0.78, y + s * 0.12, s * 0.3,
         GINGER)
    line(x + s * 0.35, y - s * 0.2, x + s * 0.78, y + s * 0.12, s * 0.3,
         GINGER)
    line(x - s * 0.18, y + s * 0.45, x - s * 0.42, y + s * 0.92, s * 0.32,
         GINGER)
    line(x + s * 0.18, y + s * 0.45, x + s * 0.42, y + s * 0.92, s * 0.32,
         GINGER)
    circle(x - s * 0.12, y - s * 0.68, s * 0.06, icing)
    circle(x + s * 0.12, y - s * 0.68, s * 0.06, icing)
    curve([(x - s * 0.14, y - s * 0.52), (x, y - s * 0.44),
           (x + s * 0.14, y - s * 0.52)], s * 0.07, icing)
    for dy in (-0.18, 0.06, 0.3):
        circle(x, y + s * dy, s * 0.09, icing)


def counter():
    # countertop
    rrect(36, 700, 952, 34, 12, WOOD)
    rect(36, 700, 952, 9, C('#a8743f'))
    # front panel with stockings and garland
    rect(56, 734, 912, 196, GREEN)
    rect(56, 734, 912, 14, GREEN_D)
    for x in range(120, 940, 164):
        rrect(x, 762, 128, 140, 12, GREEN_D, 130)
    curve([(70, 756), (300, 796), (512, 804), (724, 796), (954, 756)],
          16, C('#2c7a57'))
    cols = ['#ff5a4e', '#ffc23c', '#5aa7ff', '#ff8ac2']
    for i, x in enumerate(range(110, 940, 64)):
        y = 800 - abs(x - 512) * 0.055
        circle(x, y, 9, C(cols[i % 4]))
    for x, col in [(196, RED), (512, C('#2c7a57')), (828, RED)]:
        rrect(x - 26, 806, 52, 26, 8, WHITE)         # stocking cuff
        poly([(x - 24, 830), (x + 24, 830), (x + 24, 892), (x + 52, 916),
              (x + 40, 944), (x - 6, 932), (x - 24, 906)], col)
        star(x, 862, 12, GOLD)
    # flour patch with pawprints on the countertop
    ellipse(470, 712, 150, 17, WHITE, 235)
    pawprint(408, 710, 15, C('#e3d3ae'), 255, -18)
    pawprint(486, 714, 15, C('#e3d3ae'), 255, 14)
    pawprint(556, 709, 13, C('#e3d3ae'), 255, -8)

    # gingerbread house being piped, left of centre
    hx, hy = 252, 700
    rect(hx - 66, hy - 92, 132, 92, GINGER)
    poly([(hx - 82, hy - 88), (hx, hy - 168), (hx + 82, hy - 88)], GINGER_D)
    poly([(hx - 82, hy - 88), (hx, hy - 168), (hx + 82, hy - 88),
          (hx + 58, hy - 88), (hx, hy - 146), (hx - 58, hy - 88)], WHITE)
    rrect(hx - 22, hy - 62, 44, 62, 18, GINGER_D)
    circle(hx + 12, hy - 32, 5, GOLD)
    for dx in (-46, 46):
        rrect(hx + dx - 15, hy - 74, 30, 30, 6, AMBER)
        rect(hx + dx - 2, hy - 74, 4, 30, GINGER_D)
        rect(hx + dx - 15, hy - 61, 30, 4, GINGER_D)
    for dx in (-58, -30, 30, 58):
        circle(hx + dx, hy - 96, 8, RED if dx % 2 else GREEN)
    curve([(hx - 60, hy - 120), (hx - 30, hy - 106), (hx, hy - 120),
           (hx + 30, hy - 106), (hx + 60, hy - 120)], 7, WHITE)

    # cake stand with a Christmas cake, right of centre
    cx = 648
    rect(cx - 6, 652, 12, 42, C('#9aa3ad'))
    ellipse(cx, 700, 56, 10, C('#c3ccd4'))
    ellipse(cx, 652, 88, 15, WHITE)
    rrect(cx - 66, 592, 132, 58, 12, C('#7a4a26'))
    ellipse(cx, 594, 66, 17, WHITE)
    for dx in (-44, -16, 16, 44):
        curve([(cx + dx, 596), (cx + dx, 618)], 13, WHITE)
    for dx in (-48, -24, 0, 24, 48):
        circle(cx + dx, 582, 10, RED)
        circle(cx + dx - 3, 578, 3, WHITE, 220)
    star(cx, 548, 17, GOLD)
    rect(cx - 3, 560, 6, 16, GOLD)

    # row of gingerbread men waiting their turn, far left
    for i, x in enumerate((80,)):
        gingerbread_man(x, 652, 40, WHITE if i != 1 else PINK)
    # mince pies + rolling pin + flour sack, far right
    for dx in (0, 58, 116):
        ellipse(812 + dx, 688, 30, 13, C('#d99a4a'))
        ellipse(812 + dx, 683, 24, 10, C('#eebd76'))
        star(812 + dx, 680, 9, GINGER_D)
    curve([(700, 690), (790, 678)], 26, C('#d9b078'))
    curve([(684, 693), (706, 690)], 15, WOOD)
    curve([(786, 679), (808, 676)], 15, WOOD)
    # cocoa mug with steam
    rrect(120, 596, 52, 44, 8, RED)
    ring(180, 618, 17, 9, RED, 255, -70, 70)
    ellipse(146, 598, 24, 7, C('#5b3a22'))
    circle(146, 596, 8, WHITE)
    curve([(136, 580), (128, 560), (142, 544)], 6, WHITE, 170)
    curve([(158, 580), (150, 558), (164, 542)], 6, WHITE, 140)



def mouse(x, y, s, scarf, flip=1, coin=False):
    # a tiny secret customer, seen from behind-side, queueing at the counter
    curve([(x - flip * s * 0.5, y + s * 0.55), (x - flip * s * 1.3,
           y + s * 0.75), (x - flip * s * 1.7, y + s * 0.35)], s * 0.14,
          PINK)
    ellipse(x, y, s * 0.62, s * 0.78, C('#9aa0ab'))          # body
    ellipse(x + flip * s * 0.1, y + s * 0.25, s * 0.4, s * 0.5,
            C('#c9ced8'))
    circle(x + flip * s * 0.28, y - s * 0.82, s * 0.46, C('#9aa0ab'))
    circle(x - flip * s * 0.12, y - s * 1.18, s * 0.3, C('#9aa0ab'))
    circle(x - flip * s * 0.12, y - s * 1.18, s * 0.18, PINK)
    circle(x + flip * s * 0.62, y - s * 1.12, s * 0.3, C('#9aa0ab'))
    circle(x + flip * s * 0.62, y - s * 1.12, s * 0.18, PINK)
    poly([(x + flip * s * 0.55, y - s * 0.95), (x + flip * s * 1.15,
          y - s * 0.72), (x + flip * s * 0.5, y - s * 0.55)],
         C('#aab0bc'))                                        # snout
    circle(x + flip * s * 1.12, y - s * 0.73, s * 0.09, PINK)  # nose
    circle(x + flip * s * 0.48, y - s * 0.92, s * 0.09, INK)   # eye
    for dy in (-0.06, 0.05):
        line(x + flip * s * 0.95, y - s * (0.72 + dy),
             x + flip * s * 1.5, y - s * (0.78 + dy * 2), 2.5, WHITE, 200)
    # scarf
    ellipse(x + flip * s * 0.18, y - s * 0.42, s * 0.5, s * 0.2, scarf)
    poly([(x - flip * s * 0.1, y - s * 0.35), (x + flip * s * 0.22,
          y - s * 0.35), (x + flip * s * 0.3, y + s * 0.25),
          (x - flip * s * 0.02, y + s * 0.25)], scarf)
    # feet
    ellipse(x - s * 0.3, y + s * 0.8, s * 0.3, s * 0.13, PINK)
    ellipse(x + s * 0.34, y + s * 0.8, s * 0.3, s * 0.13, PINK)
    if coin:
        line(x + flip * s * 0.5, y - s * 0.05, x + flip * s * 0.95,
             y - s * 0.62, s * 0.2, C('#9aa0ab'))
        circle(x + flip * s * 1.02, y - s * 0.78, s * 0.3, GOLD)
        circle(x + flip * s * 1.02, y - s * 0.78, s * 0.21, AMBER)
        star(x + flip * s * 1.02, y - s * 0.78, s * 0.15, C('#c98f1f'))


def foreground():
    # PAWS ONLY chalkboard easel, bottom left
    poly([(96, 972), (150, 806), (168, 806), (140, 972)], WOOD_D)
    poly([(268, 972), (214, 806), (196, 806), (224, 972)], WOOD_D)
    rrect(72, 786, 220, 150, 10, WOOD)
    rrect(86, 800, 192, 122, 6, C('#274435'))
    text('PAWS', 182, 818, 6.2, WHITE)
    text('ONLY!', 182, 872, 6.2, AMBER)
    pawprint(182, 806, 9, WHITE, 160, 0)
    # flour pawprint trail sneaking across the floor to the counter
    trail = [(330, 978, -20), (396, 950, 16), (452, 972, -14),
             (516, 944, 18), (574, 964, -10)]
    for x, y, rot in trail:
        pawprint(x, y, 17, WHITE, 165, rot)
    # the secret queue: three mice, one paying with a gold coin
    mouse(700, 946, 46, RED, flip=1, coin=True)
    mouse(812, 962, 40, GREEN, flip=1)
    mouse(912, 950, 44, C('#3c5a96'), flip=1)
    # a dropped gingerbread man for the last mouse
    gingerbread_man(968, 884, 30, WHITE)
    # soft vignette so the warm centre glows
    for i in range(26):
        a = int(120 * (1 - i / 26))
        rect(0, i * 3, W, 3, NAVY_D, a // 3)
        rect(0, H - (i + 1) * 3, W, 3, NAVY_D, a // 2)
        rect(i * 3, 0, 3, H, NAVY_D, a // 3)
        rect(W - (i + 1) * 3, 0, 3, H, NAVY_D, a // 3)


def downsample():
    out = bytearray(W * H * 3)
    row = CW * 3
    for y in range(H):
        src = (2 * y) * row
        dst = y * W * 3
        for x in range(W):
            i = src + 6 * x
            j = dst + 3 * x
            out[j] = (buf[i] + buf[i + 3] + buf[i + row] +
                      buf[i + row + 3]) >> 2
            out[j + 1] = (buf[i + 1] + buf[i + 4] + buf[i + row + 1] +
                          buf[i + row + 4]) >> 2
            out[j + 2] = (buf[i + 2] + buf[i + 5] + buf[i + row + 2] +
                          buf[i + row + 5]) >> 2
    return out


def write_png(path, pixels):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += pixels[y * stride:(y + 1) * stride]
    def chunk(tag, data):
        c = struct.pack('>I', len(data)) + tag + data
        return c + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)
    png = (b'\x89PNG\r\n\x1a\n' +
           chunk(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0)) +
           chunk(b'IDAT', zlib.compress(bytes(raw), 9)) +
           chunk(b'IEND', b''))
    with open(path, 'wb') as f:
        f.write(png)
    return len(png)


def main():
    background()
    window()
    shelf()
    oven()
    door_and_clock()
    garland()
    cat()
    counter()
    foreground()
    out_dir = os.environ.get('OUTPUT_DIR', '/output')
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, 'entry.png')
    size = write_png(path, downsample())
    print(f'wrote {path} {W}x{H} {size} bytes')


if __name__ == '__main__':
    main()
