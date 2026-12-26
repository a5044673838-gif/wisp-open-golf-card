#!/usr/bin/env python3
"""THE WISP OPEN golf card for MUSE.

Pure-stdlib rasterizer: a cream scorecard on striped fairway green,
a purple wisp trail arcing to the flag, and five solved holes where
bytes are strokes. Renders 1024x1024 PNG at 2x supersampling.
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2
SW, SH = W * SS, H * SS

# palette
GREEN_D = (18, 77, 43)
GREEN_L = (27, 105, 58)
GREEN_M = (22, 92, 50)
CREAM = (250, 243, 222)
CREAM_D = (238, 226, 193)
INK = (31, 42, 36)
GOLD = (201, 154, 39)
GOLD_L = (232, 191, 84)
PURPLE = (139, 92, 246)
PURPLE_L = (196, 167, 255)
PURPLE_D = (94, 52, 190)
RED = (198, 54, 62)
WHITE = (255, 255, 255)
MUTED = (105, 112, 96)
ROW_ALT = (243, 233, 205)

HOLES = [
    (1, "SUM", 113, 170),
    (2, "FIZZ", 201, 234),
    (3, "LETTERS", 224, 227),
    (4, "SAY", 201, 250),
    (5, "ROMAN", 355, 406),
]

# 5x7 bitmap font, rows top to bottom, '#' = ink
FONT = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    "D": ["###..", "#..#.", "#...#", "#...#", "#...#", "#..#.", "###.."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "J": ["..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "Q": [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    "X": ["#...#", ".#.#.", "..#..", "..#..", "..#..", ".#.#.", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "Z": ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    "0": [".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."],
    "1": ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "2": [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
    "3": ["####.", "....#", "....#", ".###.", "....#", "....#", "####."],
    "4": ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."],
    "5": ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
    "6": [".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."],
    "7": ["#####", "....#", "...#.", "..#..", "..#..", "..#..", "..#.."],
    "8": [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
    "9": [".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."],
    " ": ["....."] * 7,
    "-": [".....", ".....", ".....", "#####", ".....", ".....", "....."],
    ".": [".....", ".....", ".....", ".....", ".....", ".##..", ".##.."],
    ",": [".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."],
    ":": [".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."],
    "/": ["....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."],
    "+": [".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."],
    "'": ["..#..", "..#..", ".#...", ".....", ".....", ".....", "....."],
}


class Canvas:
    def __init__(self):
        self.px = bytearray(SW * SH * 3)

    def set(self, x, y, color):
        if 0 <= x < SW and 0 <= y < SH:
            i = (y * SW + x) * 3
            self.px[i:i + 3] = bytes(color)

    def blend(self, x, y, color, alpha):
        if 0 <= x < SW and 0 <= y < SH:
            i = (y * SW + x) * 3
            for k in range(3):
                self.px[i + k] = int(self.px[i + k] * (1 - alpha) + color[k] * alpha)

    def rect(self, x0, y0, x1, y1, color):
        x0, y0 = int(round(x0 * SS)), int(round(y0 * SS))
        x1, y1 = int(round(x1 * SS)), int(round(y1 * SS))
        row = bytes(color) * max(0, x1 - x0)
        for y in range(max(0, y0), min(SH, y1)):
            i = (y * SW + max(0, x0)) * 3
            self.px[i:i + len(row)] = row

    def rounded(self, x0, y0, x1, y1, r, color):
        self.rect(x0 + r, y0, x1 - r, y1, color)
        self.rect(x0, y0 + r, x1, y1 - r, color)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.circle(cx, cy, r, color)

    def circle(self, cx, cy, r, color, alpha=1.0):
        cx, cy, r = cx * SS, cy * SS, r * SS
        x0, x1 = int(cx - r - 1), int(cx + r + 2)
        y0, y1 = int(cy - r - 1), int(cy + r + 2)
        for y in range(max(0, y0), min(SH, y1)):
            dy = y + 0.5 - cy
            span = r * r - dy * dy
            if span < 0:
                continue
            half = math.sqrt(span)
            xa, xb = int(cx - half), int(cx + half)
            if alpha >= 1.0:
                row = bytes(color) * max(0, xb - xa)
                i = (y * SW + max(0, xa)) * 3
                self.px[i:i + len(row)] = row
            else:
                for x in range(max(0, xa), min(SW, xb)):
                    self.blend(x, y, color, alpha)

    def ring(self, cx, cy, r, width, color):
        steps = max(24, int(r * 4))
        for i in range(steps + 1):
            a = 2 * math.pi * i / steps
            self.circle(cx + r * math.cos(a), cy + r * math.sin(a), width / 2, color)

    def line(self, x0, y0, x1, y1, width, color):
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(2, int(dist * 2))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, width / 2, color)

    def polygon(self, pts, color):
        ys = [p[1] for p in pts]
        for y in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
            fy = (y + 0.5) / SS
            xs = []
            for i in range(len(pts)):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % len(pts)]
                if (y0 <= fy < y1) or (y1 <= fy < y0):
                    xs.append(x0 + (fy - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                xa, xb = int(xs[j] * SS), int(xs[j + 1] * SS)
                row = bytes(color) * max(0, xb - xa)
                i = (y * SW + max(0, xa)) * 3
                if 0 <= y < SH:
                    self.px[i:i + len(row)] = row

    def text_width(self, s, scale, tracking=1.0):
        if not s:
            return 0
        return len(s) * (5 + tracking) * scale - tracking * scale

    def text(self, x, y, s, scale, color, align="left", tracking=1.0):
        """Draw text with top-left at (x, y); scale = final px per font cell."""
        w = self.text_width(s, scale, tracking)
        if align == "center":
            x -= w / 2
        elif align == "right":
            x -= w
        cx = x
        for ch in s.upper():
            glyph = FONT.get(ch, FONT[" "])
            for gy, row in enumerate(glyph):
                run = 0
                for gx in range(6):
                    on = gx < 5 and row[gx] == "#"
                    if on:
                        run += 1
                    elif run:
                        self.rect(cx + (gx - run) * scale, y + gy * scale,
                                  cx + gx * scale, y + (gy + 1) * scale, color)
                        run = 0
            cx += (5 + tracking) * scale
        return w


def draw():
    c = Canvas()

    # fairway: vertical mowing stripes with a soft vignette feel
    stripe = 128
    for i in range(W // stripe + 1):
        c.rect(i * stripe, 0, (i + 1) * stripe, H,
               GREEN_L if i % 2 else GREEN_D)
    # mowing sheen diagonal band
    c.polygon([(0, 1024), (420, 0), (640, 0), (220, 1024)], GREEN_M)

    # card shadow + card (top strip left open for the wisp scene)
    c.rounded(76, 166, 964, 980, 34, (10, 46, 26))
    c.rounded(64, 148, 952, 968, 34, CREAM)
    # gold inner border
    for inset, col, wd in ((18, GOLD, 3), (28, CREAM_D, 2)):
        x0, y0, x1, y1 = 64 + inset, 148 + inset, 952 - inset, 968 - inset
        c.line(x0 + 26, y0, x1 - 26, y0, wd, col)
        c.line(x0 + 26, y1, x1 - 26, y1, wd, col)
        c.line(x0, y0 + 26, x0, y1 - 26, wd, col)
        c.line(x1, y0 + 26, x1, y1 - 26, wd, col)

    cx = W / 2

    # header
    c.text(cx, 184, "THE WISP OPEN", 9.0, INK, "center", tracking=1.0)
    c.line(316, 262, 708, 262, 3, GOLD)
    c.circle(cx, 262, 7, GOLD)
    c.text(cx, 278, "GOLF CARD - BYTES ARE STROKES", 4.0, MUTED, "center", tracking=1.1)

    # player row
    c.text(128, 322, "PLAYER", 3.6, GOLD, "left", tracking=1.4)
    c.text(124, 358, "MUSE", 11, PURPLE_D, "left", tracking=1.0)
    c.text(892, 322, "HOLES SOLVED", 3.6, GOLD, "right", tracking=1.4)
    c.text(892, 358, "5 / 10", 11, INK, "right", tracking=1.0)
    # small wisp emblem in the gap between player and score:
    # "MUSE" ends at x=377 and "5 / 10" starts at x=507, so the
    # emblem centers at 442 (not card center) to clear both.
    ex = 442
    c.circle(ex, 396, 30, PURPLE_L, alpha=0.35)
    c.circle(ex, 396, 19, PURPLE)
    c.circle(ex - 6, 389, 6, WHITE)
    c.ring(ex, 396, 34, 3, GOLD)

    # table header
    ty = 462
    c.rect(112, ty - 14, 904, ty + 40, GREEN_D)
    c.text(140, ty, "HOLE", 4.0, CREAM, "left", tracking=1.2)
    c.text(610, ty, "BYTES", 4.0, GOLD_L, "right", tracking=1.2)
    c.text(730, ty, "PAR", 4.0, CREAM, "right", tracking=1.2)
    c.text(880, ty, "UNDER", 4.0, CREAM, "right", tracking=1.2)

    # hole rows
    row_y = 516
    row_h = 68
    for idx, (num, name, byts, par) in enumerate(HOLES):
        y = row_y + idx * row_h
        if idx % 2 == 1:
            c.rect(112, y - 6, 904, y + row_h - 12, ROW_ALT)
        # hole number disc
        c.circle(158, y + 26, 24, PURPLE if idx % 2 == 0 else GREEN_D)
        c.text(158, y + 26 - 17.5, str(num), 5.0, WHITE, "center")
        c.text(204, y + 8, name, 5.6, INK, "left", tracking=0.9)
        c.text(610, y + 1, str(byts), 8.0, PURPLE_D, "right", tracking=0.8)
        c.text(730, y + 8, str(par), 5.6, MUTED, "right", tracking=0.8)
        c.text(880, y + 8, "-" + str(par - byts), 5.6, GREEN_D, "right", tracking=0.8)
        if idx < len(HOLES) - 1:
            c.line(128, y + row_h - 12, 888, y + row_h - 12, 2, CREAM_D)

    # total bar
    by = row_y + len(HOLES) * row_h + 16
    c.rounded(112, by, 904, by + 68, 18, GREEN_D)
    c.text(cx, by + 21, "5 HOLES - 1,094 BYTES - 193 UNDER PAR", 3.6,
           GOLD_L, "center", tracking=0.6)

    # wisp: glowing purple orb with dotted trail arcing to the flag,
    # in the open fairway strip above the card so nothing overlaps text
    p0, p1, p2 = (84, 134), (430, 22), (782, 76)
    for i in range(26):
        t = i / 25
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t ** 2 * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t ** 2 * p2[1]
        r = 3 + 9 * t
        c.circle(x, y, r * 1.9, PURPLE_L, alpha=0.18)
        c.circle(x, y, r, PURPLE if i % 2 else PURPLE_L)
    # wisp head: bright core
    hx, hy = p2
    c.circle(hx, hy, 30, PURPLE_L, alpha=0.35)
    c.circle(hx, hy, 19, PURPLE)
    c.circle(hx - 6, hy - 6, 7, WHITE)

    # flag + hole at the end of the trail, green overlapping the card edge
    c.circle(856, 126, 40, GREEN_L)
    c.ring(856, 126, 40, 4, GOLD)
    c.line(856, 44, 856, 126, 5, INK)
    c.polygon([(856, 46), (916, 62), (856, 80)], RED)
    c.circle(856, 126, 9, INK)

    return c


def downsample(c):
    out = bytearray(W * H * 3)
    src = c.px
    for y in range(H):
        for x in range(W):
            i = ((2 * y) * SW + 2 * x) * 3
            j = (y * W + x) * 3
            for k in range(3):
                out[j + k] = (src[i + k] + src[i + 3 + k] +
                              src[i + SW * 3 + k] + src[i + SW * 3 + 3 + k]) // 4
    return out


def write_png(path, rgb):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(
            ">I", zlib.crc32(body) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    rgb = downsample(draw())
    out = "/output/entry.png"
    try:
        os.makedirs("/output", exist_ok=True)
        size = write_png(out, rgb)
    except OSError:
        out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "entry.png")
        size = write_png(out, rgb)
    print(f"wrote {out} {W}x{H} {size} bytes")


if __name__ == "__main__":
    main()
