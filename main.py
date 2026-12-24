#!/usr/bin/env python3
"""Signed in Flour - a cat secretly running a Christmas bakery.

Pure Python standard library. A tiny span-fill rasteriser draws the scene
at 2x supersampling, box-downsamples to 1024x1024 and writes entry.png
with a hand-rolled PNG encoder (zlib + struct). No Pillow, no packages.

The moment: past midnight, humans gone, the cat is signing off the
Christmas order ledger with a flour-dusted paw. The pawprint is the
signature - proof of who really runs the bakery.
"""
import math
import os
import struct
import zlib

S = 2                      # supersampling factor
W = H = 1024 * S
buf = bytearray(W * H * 3)


def C(hexstr):
    return tuple(int(hexstr[i:i + 2], 16) for i in (1, 3, 5))


def blend(x, y, col, a):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i] = int(buf[i] * (1 - a) + col[0] * a)
        buf[i + 1] = int(buf[i + 1] * (1 - a) + col[1] * a)
        buf[i + 2] = int(buf[i + 2] * (1 - a) + col[2] * a)


def span(y, x0, x1, col, a=1.0):
    y = int(round(y * S))
    if y < 0 or y >= H:
        return
    x0 = max(0, int(round(x0 * S)))
    x1 = min(W - 1, int(round(x1 * S)))
    if x1 < x0:
        return
    if a >= 1.0:
        row = bytes(col) * (x1 - x0 + 1)
        i = (y * W + x0) * 3
        buf[i:i + len(row)] = row
    else:
        for x in range(x0, x1 + 1):
            blend(x, y, col, a)


def rect(x, y, w, h, col, a=1.0):
    for yy in range(int(y * S), int((y + h) * S)):
        span(yy / S, x, x + w, col, a)


def ellipse(cx, cy, rx, ry, col, a=1.0):
    for yy in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
        t = (yy / S - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        span(yy / S, cx - dx, cx + dx, col, a)


def circle(cx, cy, r, col, a=1.0):
    ellipse(cx, cy, r, r, col, a)


def poly(pts, col, a=1.0):
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys) * S), int(max(ys) * S) + 1):
        y = yy / S
        xs = []
        n = len(pts)
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(y, xs[i], xs[i + 1], col, a)


def line(x0, y0, x1, y1, w, col, a=1.0):
    steps = max(2, int(math.hypot(x1 - x0, y1 - y0) * S))
    for i in range(steps + 1):
        t = i / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, w / 2, col, a)


def curve(pts, w, col, a=1.0):
    """Catmull-Rom spline through pts."""
    p = [pts[0]] + list(pts) + [pts[-1]]
    for i in range(len(p) - 3):
        for j in range(41):
            t = j / 40
            x = 0.5 * ((2 * p[i + 1][0]) + (-p[i][0] + p[i + 2][0]) * t +
                       (2 * p[i][0] - 5 * p[i + 1][0] + 4 * p[i + 2][0] - p[i + 3][0]) * t * t +
                       (-p[i][0] + 3 * p[i + 1][0] - 3 * p[i + 2][0] + p[i + 3][0]) * t ** 3)
            y = 0.5 * ((2 * p[i + 1][1]) + (-p[i][1] + p[i + 2][1]) * t +
                       (2 * p[i][1] - 5 * p[i + 1][1] + 4 * p[i + 2][1] - p[i + 3][1]) * t * t +
                       (-p[i][1] + 3 * p[i + 1][1] - 3 * p[i + 2][1] + p[i + 3][1]) * t ** 3)
            circle(x, y, w / 2, col, a)


def rrect(x, y, w, h, r, col, a=1.0):
    rect(x + r, y, w - 2 * r, h, col, a)
    rect(x, y + r, w, h - 2 * r, col, a)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        circle(cx, cy, r, col, a)


FONT = {
    'A': [0x3F, 0x48, 0x48, 0x48, 0x3F], 'B': [0x7F, 0x49, 0x49, 0x49, 0x36],
    'C': [0x3E, 0x41, 0x41, 0x41, 0x22], 'D': [0x7F, 0x41, 0x41, 0x22, 0x1C],
    'E': [0x7F, 0x49, 0x49, 0x49, 0x41], 'F': [0x7F, 0x48, 0x48, 0x48, 0x40],
    'G': [0x3E, 0x41, 0x49, 0x49, 0x2E], 'H': [0x7F, 0x08, 0x08, 0x08, 0x7F],
    'I': [0x00, 0x41, 0x7F, 0x41, 0x00], 'J': [0x02, 0x01, 0x41, 0x7E, 0x40],
    'K': [0x7F, 0x08, 0x14, 0x22, 0x41], 'L': [0x7F, 0x01, 0x01, 0x01, 0x01],
    'M': [0x7F, 0x20, 0x10, 0x20, 0x7F], 'N': [0x7F, 0x10, 0x08, 0x04, 0x7F],
    'O': [0x3E, 0x41, 0x41, 0x41, 0x3E], 'P': [0x7F, 0x48, 0x48, 0x48, 0x30],
    'Q': [0x3E, 0x41, 0x51, 0x21, 0x5E], 'R': [0x7F, 0x48, 0x4C, 0x4A, 0x31],
    'S': [0x30, 0x49, 0x49, 0x49, 0x06], 'T': [0x40, 0x40, 0x7F, 0x40, 0x40],
    'U': [0x7E, 0x01, 0x01, 0x01, 0x7E], 'V': [0x7C, 0x02, 0x01, 0x02, 0x7C],
    'W': [0x7E, 0x01, 0x0E, 0x01, 0x7E], 'X': [0x63, 0x14, 0x08, 0x14, 0x63],
    'Y': [0x70, 0x08, 0x07, 0x08, 0x70], 'Z': [0x61, 0x51, 0x49, 0x45, 0x43],
    '0': [0x3E, 0x51, 0x49, 0x45, 0x3E], '1': [0x00, 0x42, 0x7F, 0x40, 0x00],
    '2': [0x42, 0x61, 0x51, 0x49, 0x46], '3': [0x22, 0x41, 0x49, 0x49, 0x36],
    '4': [0x18, 0x14, 0x12, 0x7F, 0x10], '5': [0x7F, 0x45, 0x45, 0x45, 0x39],
    '6': [0x3C, 0x4A, 0x49, 0x49, 0x30], '7': [0x01, 0x71, 0x09, 0x05, 0x03],
    '8': [0x36, 0x49, 0x49, 0x49, 0x36], '9': [0x06, 0x49, 0x49, 0x29, 0x1E],
    ':': [0x00, 0x36, 0x36, 0x00, 0x00], '-': [0x08, 0x08, 0x08, 0x08, 0x08],
    '.': [0x00, 0x60, 0x60, 0x00, 0x00], '!': [0x00, 0x00, 0x5F, 0x00, 0x00],
    ' ': [0, 0, 0, 0, 0],
}


def text(x, y, s, px, col, align='left'):
    """5x7 bitmap text; px = size of one font pixel."""
    w = len(s) * 6 * px - px
    if align == 'center':
        x -= w / 2
    elif align == 'right':
        x -= w
    for ch in s.upper():
        glyph = FONT.get(ch, FONT[' '])
        for cx, bits in enumerate(glyph):
            for cy in range(7):
                if bits & (1 << cy):
                    rect(x + cx * px, y + (6 - cy) * px, px + 0.6, px + 0.6, col)
        x += 6 * px
    return w


def pawprint(cx, cy, r, col, a=1.0):
    ellipse(cx, cy + r * 0.35, r * 0.72, r * 0.58, col, a)
    for dx, dy, rr in ((-0.95, -0.55, 0.34), (-0.34, -0.92, 0.38),
                       (0.34, -0.92, 0.38), (0.95, -0.55, 0.34)):
        ellipse(cx + dx * r, cy + dy * r, rr * r, rr * r * 1.25, col, a)


def check(x, y, s, col):
    line(x, y + s * 0.55, x + s * 0.38, y + s, s * 0.22, col)
    line(x + s * 0.38, y + s, x + s, y, s * 0.22, col)


def star(cx, cy, r, col, a=1.0):
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    poly(pts, col, a)


def write_png(path):
    out = bytearray()
    for y in range(1024):
        out.append(0)
        for x in range(1024):
            r = g = b = 0
            for dy in range(S):
                base = ((y * S + dy) * W + x * S) * 3
                for dx in range(S):
                    i = base + dx * 3
                    r += buf[i]
                    g += buf[i + 1]
                    b += buf[i + 2]
            n = S * S
            out += bytes((r // n, g // n, b // n))

    def chunk(tag, data):
        c = struct.pack('>I', len(data)) + tag + data
        return c + struct.pack('>I', zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b'\x89PNG\r\n\x1a\n' +
           chunk(b'IHDR', struct.pack('>IIBBBBB', 1024, 1024, 8, 2, 0, 0, 0)) +
           chunk(b'IDAT', zlib.compress(bytes(out), 9)) +
           chunk(b'IEND', b''))
    with open(path, 'wb') as f:
        f.write(png)
    return len(png)

def pie(cx, cy, r):
    ellipse(cx, cy, r, r * 0.62, C('#c97e35'))
    ellipse(cx, cy - r * 0.14, r * 0.88, r * 0.5, C('#e5a44e'))
    star(cx, cy - r * 0.16, r * 0.34, C('#a85f24'))


def gingerbread_man(cx, cy, s):
    col = C('#9c5a2a')
    circle(cx, cy - s * 0.72, s * 0.34, col)
    ellipse(cx, cy, s * 0.42, s * 0.62, col)
    line(cx - s * 0.35, cy - s * 0.3, cx - s * 0.85, cy + s * 0.05, s * 0.34, col)
    line(cx + s * 0.35, cy - s * 0.3, cx + s * 0.85, cy + s * 0.05, s * 0.34, col)
    line(cx - s * 0.2, cy + s * 0.5, cx - s * 0.45, cy + s * 1.05, s * 0.36, col)
    line(cx + s * 0.2, cy + s * 0.5, cx + s * 0.45, cy + s * 1.05, s * 0.36, col)
    circle(cx - s * 0.12, cy - s * 0.78, s * 0.06, C('#fff6e8'))
    circle(cx + s * 0.12, cy - s * 0.78, s * 0.06, C('#fff6e8'))
    for i, dy in enumerate((-0.25, 0.05, 0.35)):
        circle(cx, cy + dy * s, s * 0.09,
               [C('#c93b32'), C('#2e7d5b'), C('#e9b44c')][i])


def scene():
    # ---- room: warm cream wall, teal wainscot ----
    rect(0, 0, 1024, 1024, C('#f3ddba'))
    for i in range(26):                       # soft warm glow bands
        rect(0, i * 24, 1024, 24, C('#f7e7c8'), 0.35)
    rect(0, 470, 1024, 554, C('#1f5f5b'))
    rect(0, 462, 1024, 12, C('#174a47'))

    # ---- arched snowy night window, left ----
    rrect(52, 96, 248, 356, 90, C('#7a4a28'))
    rrect(68, 112, 216, 324, 78, C('#20365e'))
    circle(228, 178, 34, C('#f6ead0'))        # moon
    circle(212, 168, 30, C('#20365e'))
    for x, y, r in [(96, 160, 4), (140, 210, 5), (110, 280, 4), (180, 250, 5),
                    (250, 300, 4), (150, 330, 5), (96, 380, 4), (210, 380, 5),
                    (262, 220, 4), (120, 130, 3), (240, 140, 3)]:
        circle(x, y, r, C('#ffffff'), 0.9)
    poly([(68, 436), (68, 392), (140, 356), (216, 392), (284, 368),
          (284, 436)], C('#dfeaf2'))          # snowy rooftops
    rect(68, 404, 216, 32, C('#eef5fa'))
    rect(168, 112, 10, 324, C('#7a4a28'))
    rect(68, 268, 216, 10, C('#7a4a28'))
    # wreath on the window
    circle(173, 196, 46, C('#2e6b45'))
    circle(173, 196, 29, C('#20365e'))
    for ang in range(0, 360, 36):
        x = 173 + 38 * math.cos(math.radians(ang))
        y = 196 + 38 * math.sin(math.radians(ang))
        circle(x, y, 6, C('#c93b32'))
    poly([(173, 240), (150, 268), (196, 268)], C('#c93b32'))

    # ---- string lights across the top ----
    for swag in range(3):
        x0 = swag * 350 - 20
        pts = [(x0 + i * 44, 26 + 52 * math.sin(math.pi * i / 8))
               for i in range(9)]
        curve(pts, 4, C('#5b4632'))
        cols = ['#e9b44c', '#c93b32', '#2e9d6b', '#e9b44c', '#e07b39']
        for i, (x, y) in enumerate(pts[1:-1]):
            circle(x, y + 14, 17, C(cols[i % 5]), 0.28)
            circle(x, y + 14, 9, C(cols[i % 5]))

    # ---- wall clock: just past midnight ----
    circle(618, 140, 52, C('#7a4a28'))
    circle(618, 140, 44, C('#fff6e8'))
    for ang in range(0, 360, 30):
        x = 618 + 36 * math.cos(math.radians(ang))
        y = 140 + 36 * math.sin(math.radians(ang))
        circle(x, y, 3.5, C('#5b4632'))
    line(618, 140, 618, 106, 7, C('#3a2e35'))
    line(618, 140, 632, 112, 5, C('#c93b32'))
    circle(618, 140, 6, C('#3a2e35'))

    # ---- shelf with jars, top right ----
    rect(700, 196, 284, 14, C('#7a4a28'))
    for x, col, h in [(724, '#c93b32', 62), (786, '#e9b44c', 78),
                      (852, '#2e7d5b', 58), (912, '#e07b39', 70)]:
        rrect(x, 196 - h, 46, h, 9, C('#e8f0ee'), 0.85)
        rrect(x + 4, 196 - h + 16, 38, h - 20, 7, C(col))
        rect(x + 2, 196 - h - 10, 42, 12, C('#7a4a28'))

    # ---- glowing oven, right ----
    rrect(716, 252, 264, 356, 26, C('#4a3540'))
    rrect(716, 252, 264, 60, 26, C('#5d4350'))
    for x in (756, 848, 940):
        circle(x, 282, 13, C('#2e2129'))
        circle(x, 282, 6, C('#c9a86a'))
    rrect(744, 330, 208, 196, 88, C('#2e2129'))
    rrect(758, 344, 180, 168, 76, C('#e07b39'))
    rrect(772, 360, 152, 136, 62, C('#f2a541'))
    ellipse(848, 478, 86, 34, C('#ffd98a'), 0.8)      # fire glow
    rect(776, 452, 144, 12, C('#6b4a2f'))             # rack
    pie(812, 444, 30)
    pie(884, 444, 30)
    for x in (800, 848, 896):                          # heat shimmer
        curve([(x, 420), (x - 8, 396), (x + 8, 374), (x, 352)],
              6, C('#ffe9bb'), 0.75)
    rect(744, 540, 208, 16, C('#2e2129'))
    line(762, 548, 934, 548, 9, C('#c9a86a'))          # oven handle

    # ---- the cat: body behind the counter ----
    ellipse(424, 668, 196, 224, C('#e8913a'))          # body
    ellipse(424, 700, 150, 180, C('#f2a54e'))
    poly([(322, 524), (526, 524), (556, 800), (292, 800)],
         C('#b83a32'))                                  # apron
    poly([(322, 524), (526, 524), (538, 612), (310, 612)], C('#c9453c'))
    line(348, 524, 392, 482, 20, C('#b83a32'))          # apron straps
    line(500, 524, 456, 482, 20, C('#b83a32'))
    rrect(384, 552, 80, 48, 10, C('#a3322b'))           # apron pocket
    pawprint(424, 576, 14, C('#f7e7c8'), 0.9)

    # tail curling up beside the body, striped tip held high
    curve([(600, 700), (688, 580), (680, 442), (618, 382)], 40, C('#e8913a'))
    curve([(646, 402), (618, 382), (596, 376)], 40, C('#c96f24'))
    curve([(686, 506), (680, 442), (654, 410)], 12, C('#c96f24'), 0.8)
    line(664, 540, 700, 528, 13, C('#c96f24'), 0.85)    # tail stripes
    line(652, 616, 690, 606, 13, C('#c96f24'), 0.85)

    # ---- head ----
    poly([(308, 300), (292, 158), (408, 232)], C('#e8913a'))   # ears
    poly([(540, 300), (556, 158), (440, 232)], C('#e8913a'))
    poly([(320, 272), (312, 196), (376, 238)], C('#f2b8a0'))
    poly([(528, 272), (536, 196), (472, 238)], C('#f2b8a0'))
    ellipse(424, 386, 168, 152, C('#f09a3e'))
    ellipse(424, 412, 150, 128, C('#f5a94c'))
    for dx in (-52, 0, 52):                             # forehead stripes
        line(424 + dx, 252, 424 + dx * 0.8, 292, 13, C('#c96f24'))
    for sx, sy in ((282, 400), (566, 400)):             # cheek stripes
        line(sx, sy, sx + (34 if sx < 424 else -34), sy + 8, 11, C('#c96f24'))
        line(sx, sy + 34, sx + (30 if sx < 424 else -30), sy + 40, 11,
             C('#c96f24'))
    ellipse(424, 462, 92, 62, C('#fdf0d8'))             # muzzle
    ellipse(356, 452, 34, 22, C('#f2a65a'), 0.55)       # cheeks
    ellipse(492, 452, 34, 22, C('#f2a65a'), 0.55)
    # eyes: proud sideways glance at the viewer
    for ex in (362, 486):
        ellipse(ex, 386, 30, 36, C('#ffffff'))
        ellipse(ex - 9, 390, 17, 24, C('#2e5b45'))
        ellipse(ex - 9, 390, 8, 17, C('#1d2a24'))
        circle(ex - 15, 378, 6, C('#ffffff'))
    curve([(326, 332), (362, 320), (398, 332)], 10, C('#a85a1e'))  # brows
    curve([(450, 332), (486, 320), (522, 332)], 10, C('#a85a1e'))
    poly([(404, 438), (444, 438), (424, 460)], C('#d96a72'))       # nose
    curve([(424, 460), (424, 476), (398, 488), (376, 478)], 7, C('#8a4a2a'))
    curve([(424, 460), (424, 476), (450, 488), (472, 478)], 7, C('#8a4a2a'))
    for sx, sy, ex, ey in ((318, 440, 218, 424), (318, 462, 222, 466),
                           (530, 440, 630, 424), (530, 462, 626, 466)):
        line(sx, sy, ex, ey, 4, C('#fff6e8'), 0.85)     # whiskers
    for x, y, r in ((470, 430, 9), (492, 448, 6), (352, 300, 7),
                    (500, 300, 5)):                     # flour dust on fur
        circle(x, y, r, C('#ffffff'), 0.75)

    # chef hat, slightly too big, tilted by one ear
    ellipse(424, 196, 118, 74, C('#fffaf0'))
    circle(342, 216, 52, C('#fffaf0'))
    circle(506, 216, 52, C('#fffaf0'))
    circle(424, 160, 66, C('#ffffff'))
    rrect(322, 224, 204, 52, 16, C('#f3e9d8'))
    rect(322, 262, 204, 8, C('#e2d2b8'))
    star(424, 248, 15, C('#c93b32'))

    # ---- counter ----
    rect(0, 608, 1024, 54, C('#a06a38'))                # countertop
    rect(0, 608, 1024, 12, C('#bd8549'))
    rect(0, 662, 1024, 362, C('#7c5228'))               # counter front
    for x in (70, 330, 590):
        rrect(x, 706, 220, 250, 14, C('#6e4823'))
        rrect(x + 16, 722, 188, 218, 10, C('#7c5228'))
    # garland along the counter front
    pts = [(i * 64, 690 + 26 * math.sin(math.pi * (i % 4) / 4))
           for i in range(17)]
    curve(pts, 13, C('#2e6b45'))
    for i, (x, y) in enumerate(pts):
        if i % 2 == 0:
            circle(x, y + 8, 9, C('#c93b32'))
        else:
            star(x, y + 8, 11, C('#e9b44c'))
    # flour dust + a small pawprint trail on the countertop
    for x, y, rx in ((180, 636, 90), (470, 642, 70), (640, 632, 46)):
        ellipse(x, y, rx, 13, C('#ffffff'), 0.5)
    pawprint(452, 636, 12, C('#ffffff'), 0.8)
    pawprint(498, 646, 10, C('#ffffff'), 0.65)

    # ---- tray of mince pies, left of the counter ----
    for x in (232,):
        curve([(x, 514), (x - 7, 494), (x + 7, 476), (x, 458)],
              5, C('#ffffff'), 0.3)                     # steam
    rrect(140, 584, 268, 30, 12, C('#8a8f96'))
    rrect(140, 584, 268, 12, 6, C('#b9bec6'))
    for cx in (192, 274, 356):
        pie(cx, 578, 42)
    for cx in (232, 316):
        pie(cx, 552, 38)
    gingerbread_man(168, 556, 28)                       # one gingerbread man
    # stacked pastry boxes ready for morning delivery
    for i, col in enumerate(('#c93b32', '#2e7d5b', '#e9b44c')):
        y = 600 - i * 42
        rrect(34, y - 40, 94, 42, 8, C(col))
        rect(74, y - 40, 13, 42, C('#fff6e8'), 0.85)

    # ---- left paw raised, holding the pencil ----
    curve([(322, 586), (252, 562), (222, 516)], 54, C('#e8913a'))
    circle(214, 508, 40, C('#f09a3e'))
    for dx in (-22, 0, 22):
        circle(214 + dx, 478, 15, C('#f09a3e'))
    line(196, 540, 246, 428, 15, C('#e9b44c'))          # pencil
    poly([(246, 428), (258, 402), (232, 420)], C('#f3ddba'))
    poly([(252, 414), (258, 402), (244, 410)], C('#3a2e35'))
    rect(188, 532, 17, 14, C('#d96a72'))

    # ---- the Christmas order ledger, propped on the counter ----
    rrect(620, 616, 396, 316, 18, C('#7a2e2a'))         # cover
    rrect(636, 632, 174, 284, 10, C('#fdf6e3'))         # left page
    rrect(822, 632, 178, 284, 10, C('#fdf6e3'))         # right page
    rect(812, 632, 8, 284, C('#e2d2b8'))                # spine
    text(723, 650, 'CHRISTMAS', 3.2, C('#7a2e2a'), 'center')
    text(723, 686, 'ORDERS', 4.4, C('#7a2e2a'), 'center')
    line(660, 730, 786, 730, 5, C('#c9a86a'))
    items = ['MINCE PIES', 'YULE LOG', 'STOLLEN', 'BISCUITS']
    for i, name in enumerate(items):
        y = 748 + i * 36
        check(656, y - 2, 18, C('#2e7d5b'))
        text(684, y, name, 2.0, C('#5b4632'))
    text(911, 650, 'SIGNED:', 4.0, C('#7a2e2a'), 'center')
    pawprint(911, 768, 56, C('#b83a32'), 0.92)          # the signature
    pawprint(911, 768, 56, C('#8f2b25'), 0.35)
    text(911, 862, 'THE BAKER', 3.2, C('#5b4632'), 'center')

    # ---- right paw still on the page it just signed, flour on the pads ----
    curve([(556, 636), (632, 762), (700, 860)], 56, C('#e8913a'))
    ellipse(714, 878, 50, 42, C('#f09a3e'))
    for dx, dy in ((-36, -28), (-12, -40), (12, -40), (36, -28)):
        circle(714 + dx, 878 + dy, 16, C('#f09a3e'))
    ellipse(714, 890, 28, 20, C('#f7c8b8'))             # paw pad
    for dx, dy in ((-36, -28), (-12, -40), (12, -40), (36, -28)):
        ellipse(714 + dx, 878 + dy, 8, 10, C('#f7c8b8'))
    for x, y, r in ((672, 906, 9), (756, 910, 7), (714, 922, 6),
                    (658, 872, 6)):
        circle(x, y, r, C('#ffffff'), 0.8)              # flour burst


def main():
    scene()
    out_dir = os.environ.get('OUTPUT_DIR', '/output')
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, 'entry.png')
    size = write_png(path)
    print('wrote %s (%d bytes, 1024x1024)' % (path, size))


if __name__ == '__main__':
    main()

