#!/usr/bin/env python3
"""Zero-G Ramen: one original picture drawn entirely in code.

A cheerful corgi in a tiny white spacesuit and glass helmet floats
beside a round window over Earth, slurping instant ramen whose
noodles drift away in zero gravity. Standard library only,
deterministic, writes a 1024x1024 PNG to /output/entry.png
(or $MAKEFUN_OUTPUT_DIR/entry.png when that is set).
"""
import math
import os
import random
import struct
import zlib

S = 2                      # supersample factor
W = H = 1024 * S


def C(hexs, a=255):
    return (int(hexs[1:3], 16), int(hexs[3:5], 16), int(hexs[5:7], 16), a)


# palette
SPACE_TOP = C("#0a1030")
SPACE_BOT = C("#1b2a5e")
STAR = C("#fff3c4")
EARTH = C("#2e7cd6")
EARTH_D = C("#1d5aa8")
LAND = C("#3fae5a")
CLOUD = C("#ffffff")
RIM = C("#8d99b5")
RIM_D = C("#5d6a8a")
SUIT = C("#f4f6fb")
SUIT_SH = C("#cfd8ea")
ACCENT = C("#e23b3b")
FUR = C("#e08a3c")
FUR_D = C("#c46f26")
CREAM = C("#fff1d6")
PINK = C("#f6a8b8")
INK = C("#26304a")
NOODLE = C("#ffd34d")
NOODLE_D = C("#f0a832")
BOWL = C("#d63a2f")
BOWL_D = C("#a8231c")
BROTH = C("#f7b733")
WOOD = C("#8a5a2b")
GLASS = C("#bfe3ff", 70)
GLASS_EDGE = C("#cfe6ff", 220)


class Canvas:
    def __init__(self):
        self.px = bytearray(W * H * 4)

    def set(self, x, y, col):
        if 0 <= x < W and 0 <= y < H:
            i = (y * W + x) * 4
            a = col[3]
            if a == 255:
                self.px[i:i + 4] = bytes(col)
            elif a:
                ia = 255 - a
                self.px[i] = (col[0] * a + self.px[i] * ia) // 255
                self.px[i + 1] = (col[1] * a + self.px[i + 1] * ia) // 255
                self.px[i + 2] = (col[2] * a + self.px[i + 2] * ia) // 255
                self.px[i + 3] = 255

    def span(self, y, x1, x2, col):
        # fast opaque scanline fill, the workhorse of every shape
        if y < 0 or y >= H:
            return
        x1 = max(0, x1)
        x2 = min(W - 1, x2)
        if x2 < x1:
            return
        i = (y * W + x1) * 4
        self.px[i:i + (x2 - x1 + 1) * 4] = bytes(col) * (x2 - x1 + 1)

    def gradient(self, top, bot):
        for y in range(H):
            t = y / (H - 1)
            row = bytes((int(top[0] + (bot[0] - top[0]) * t),
                         int(top[1] + (bot[1] - top[1]) * t),
                         int(top[2] + (bot[2] - top[2]) * t), 255))
            self.px[y * W * 4:(y + 1) * W * 4] = row * W

    def ellipse(self, cx, cy, rx, ry, col, clip=None):
        cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            x1, x2 = int(cx - dx), int(cx + dx)
            if clip is not None:
                # clip is a circle (cx, cy, r) in picture coordinates:
                # intersect this row's span with the circle analytically
                ccx, ccy, cr = clip[0] * S, clip[1] * S, clip[2] * S
                if abs(y - ccy) > cr:
                    continue
                cdx = math.sqrt(cr * cr - (y - ccy) ** 2)
                x1 = max(x1, int(ccx - cdx))
                x2 = min(x2, int(ccx + cdx))
            if col[3] == 255:
                self.span(y, x1, x2, col)
            else:
                for x in range(x1, x2 + 1):
                    self.set(x, y, col)

    def circle(self, cx, cy, r, col, clip=None):
        self.ellipse(cx, cy, r, r, col, clip)

    def ring(self, cx, cy, r, width, col, a0=0.0, a1=360.0):
        # stamp spacing a third of the stroke width keeps edges smooth
        steps = max(48, int(2 * math.pi * r * abs(a1 - a0) / 360
                            / max(1.5, width / 3)))
        for i in range(steps + 1):
            ang = math.radians(a0 + (a1 - a0) * i / steps)
            self.circle(cx + r * math.cos(ang), cy + r * math.sin(ang),
                        width / 2, col)

    def polygon(self, pts, col, clip=None):
        pts = [(x * S, y * S) for x, y in pts]
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                if clip is None and col[3] == 255:
                    self.span(y, int(xs[j]), int(xs[j + 1]), col)
                else:
                    for x in range(int(xs[j]), int(xs[j + 1]) + 1):
                        if clip is None or clip(x / S, y / S):
                            self.set(x, y, col)

    def line(self, x1, y1, x2, y2, width, col):
        n = max(2, int(math.hypot(x2 - x1, y2 - y1)
                       / max(1.0, width / 4)))
        for i in range(n + 1):
            t = i / n
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                        width / 2, col)

    def polyline(self, pts, width, col):
        for i in range(len(pts) - 1):
            self.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
                      width, col)

    def wave(self, x1, y1, x2, y2, amp, waves, width, col, phase=0.0):
        pts = []
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy) or 1
        nx, ny = -dy / length, dx / length
        for i in range(161):
            t = i / 160
            off = amp * math.sin(phase + t * waves * 2 * math.pi) * (0.35 + 0.65 * t)
            pts.append((x1 + dx * t + nx * off, y1 + dy * t + ny * off))
        self.polyline(pts, width, col)

    def rect(self, x, y, w, h, col):
        self.polygon([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], col)

    def rrect(self, x, y, w, h, r, col):
        self.polygon([(x + r, y), (x + w - r, y), (x + w, y + r),
                      (x + w, y + h - r), (x + w - r, y + h),
                      (x + r, y + h), (x, y + h - r), (x, y + r)], col)
        for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                        (x + r, y + h - r), (x + w - r, y + h - r)):
            self.circle(cx, cy, r, col)


FONT = {
    "Z": ["11111", "00010", "00100", "01000", "10000", "10000", "11111"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01111"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    " ": ["00000"] * 7,
}


def draw_text(cv, text, cx, y, cell, col, shadow):
    width = len(text) * 6 * cell - cell
    x = cx - width / 2
    for ch in text:
        glyph = FONT[ch]
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "1":
                    cv.rect(x + gx * cell + 3, y + gy * cell + 4,
                            cell - 1, cell - 1, shadow)
                    cv.rect(x + gx * cell, y + gy * cell,
                            cell - 1, cell - 1, col)
        x += 6 * cell


def stars(cv):
    rng = random.Random(20261223)
    for _ in range(340):
        x, y = rng.uniform(0, 1024), rng.uniform(0, 1024)
        r = rng.choice([1.2, 1.6, 2.2, 3.0])
        cv.circle(x, y, r, C(rng.choice(["#8f9bbd", "#c9c39a", "#fff3c4"])))
    for x, y in [(120, 150), (880, 110), (70, 760), (950, 860), (520, 80)]:
        cv.line(x - 13, y, x + 13, y, 3.5, STAR)
        cv.line(x, y - 13, x, y + 13, 3.5, STAR)
        cv.circle(x, y, 4, STAR)


def window(cv):
    cx, cy, r = 735, 285, 232
    inside = (cx, cy, r - 16)
    cv.circle(cx, cy, r, RIM_D)
    cv.circle(cx, cy, r - 14, C("#0d1c4a"))
    # Earth filling the lower half of the porthole
    cv.ellipse(cx + 10, cy + 235, 300, 215, EARTH, clip=inside)
    cv.ellipse(cx - 60, cy + 190, 300, 200, EARTH_D, clip=inside)
    cv.ellipse(cx + 30, cy + 225, 290, 205, EARTH, clip=inside)
    for ex, ey, erx, ery in [(650, 360, 85, 34), (800, 330, 95, 38),
                             (735, 420, 110, 40), (610, 445, 60, 26)]:
        cv.ellipse(ex, ey, erx, ery, LAND, clip=inside)
    for ex, ey, erx in [(665, 345, 52), (815, 315, 58), (745, 402, 66),
                        (620, 430, 38), (880, 400, 42)]:
        cv.ellipse(ex, ey, erx, 13, CLOUD, clip=inside)
        cv.ellipse(ex + erx * 0.45, ey + 9, erx * 0.55, 10, CLOUD, clip=inside)
    # atmosphere glow along the top curve of the planet
    cv.ring(cx + 30, cy + 225, 252, 10, C("#9fd0ff"), 238, 302)
    cv.ring(cx, cy, r - 7, 15, RIM)
    for i in range(12):
        ang = math.radians(i * 30 + 12)
        cv.circle(cx + (r - 7) * math.cos(ang), cy + (r - 7) * math.sin(ang),
                  7, RIM_D)
    cv.ring(cx, cy, r - 30, 9, C("#7fa8d8"), 195, 285)


def corgi(cv):
    # backpack and tail peeking out
    cv.rrect(238, 520, 92, 235, 26, SUIT_SH)
    cv.rrect(258, 560, 52, 44, 8, ACCENT)
    cv.ellipse(272, 800, 58, 46, FUR)
    cv.ellipse(252, 786, 34, 28, CREAM)
    # legs and red boots
    cv.line(420, 810, 392, 895, 74, SUIT)
    cv.line(590, 810, 632, 895, 74, SUIT)
    cv.ellipse(385, 912, 62, 34, ACCENT)
    cv.ellipse(645, 912, 62, 34, ACCENT)
    # round suit body
    cv.ellipse(505, 685, 215, 195, SUIT)
    cv.ellipse(505, 705, 168, 150, C("#ffffff"))
    cv.ring(505, 685, 196, 10, SUIT_SH, 25, 155)
    # chest control panel, low enough to clear the helmet collar
    cv.rrect(455, 648, 104, 84, 12, C("#39466b"))
    cv.circle(482, 675, 14, ACCENT)
    cv.circle(522, 675, 14, C("#37c978"))
    cv.circle(482, 709, 13, NOODLE)
    cv.rrect(508, 699, 38, 18, 5, C("#a8d8ff"))
    # a mission patch on the belly: tiny Earth with a noodle orbit
    cv.circle(392, 742, 30, EARTH)
    cv.ellipse(382, 734, 16, 9, LAND)
    cv.ring(392, 742, 42, 6, NOODLE, 160, 380)
    # arms: left waves, right reaches for the chopsticks
    cv.line(345, 640, 245, 545, 72, SUIT)
    cv.circle(238, 538, 42, SUIT)
    cv.line(655, 640, 775, 560, 72, SUIT)
    cv.circle(782, 555, 42, SUIT)
    # ears
    cv.polygon([(368, 330), (352, 205), (448, 262)], FUR)
    cv.polygon([(642, 330), (658, 205), (562, 262)], FUR)
    cv.polygon([(380, 300), (372, 238), (424, 272)], PINK)
    cv.polygon([(630, 300), (638, 238), (586, 272)], PINK)
    # head
    cv.ellipse(505, 405, 172, 158, FUR)
    cv.ellipse(505, 330, 52, 92, CREAM)          # forehead blaze
    cv.ellipse(505, 462, 128, 96, CREAM)         # muzzle
    cv.circle(392, 468, 34, C("#f2b3a7"))   # blush
    cv.circle(618, 468, 34, C("#f2b3a7"))
    # happy closed eyes and brows
    cv.ring(428, 408, 34, 11, INK, 195, 345)
    cv.ring(582, 408, 34, 11, INK, 195, 345)
    cv.ring(428, 372, 30, 8, FUR_D, 205, 330)
    cv.ring(582, 372, 30, 8, FUR_D, 205, 330)
    # nose and open slurping mouth
    cv.ellipse(505, 450, 30, 22, INK)
    cv.ellipse(494, 442, 10, 6, C("#ffffff"))
    cv.ellipse(505, 512, 44, 38, C("#7a2e35"))
    cv.ellipse(505, 532, 30, 17, PINK)
    # glass helmet over everything
    # glass is suggested by its rim and highlight, face stays clear
    cv.ring(505, 408, 218, 13, GLASS_EDGE)
    cv.ring(505, 408, 196, 12, C("#ffffff"), 150, 235)
    cv.ellipse(505, 612, 150, 30, RIM)
    cv.ellipse(505, 602, 150, 28, C("#aebbd2"))


def ramen(cv):
    # chopsticks from the raised paw down into the bowl
    cv.line(800, 545, 712, 700, 11, WOOD)
    cv.line(838, 560, 758, 702, 11, WOOD)
    # paw gripping the sticks, drawn over their tops
    cv.circle(790, 560, 40, SUIT)
    cv.ring(790, 560, 40, 7, SUIT_SH, 20, 200)
    cv.circle(772, 548, 13, CREAM)
    cv.circle(800, 540, 13, CREAM)
    # bowl
    cv.polygon([(612, 712), (918, 712), (862, 848), (668, 848)], BOWL)
    cv.polygon([(612, 712), (918, 712), (900, 758), (630, 758)], BOWL_D)
    cv.ellipse(765, 852, 98, 20, BOWL_D)
    cv.ellipse(765, 712, 158, 42, BROTH)
    # noodle swirls on the surface
    for cx, cy, r in [(688, 706, 34), (762, 718, 40), (836, 704, 32)]:
        cv.ring(cx, cy, r, 9, NOODLE)
        cv.ring(cx, cy, r * 0.58, 8, NOODLE_D)
    # egg, greens, narutomaki
    cv.ellipse(668, 720, 34, 20, C("#ffffff"))
    cv.circle(668, 718, 13, C("#ff9f1c"))
    cv.ellipse(828, 724, 20, 12, LAND)
    cv.ellipse(800, 700, 17, 10, LAND)
    cv.circle(872, 716, 22, C("#ffffff"))
    cv.ring(872, 716, 12, 7, PINK)
    # the great slurp: one long wavy strand from bowl to mouth
    cv.wave(690, 700, 528, 512, 26, 4.2, 13, NOODLE_D)
    cv.wave(690, 700, 528, 512, 26, 4.2, 13, NOODLE, phase=0.5)
    cv.wave(716, 706, 540, 520, 20, 3.6, 9, NOODLE, phase=2.1)
    # escaped noodles and broth droplets drifting free
    cv.wave(120, 470, 252, 540, 24, 2.6, 10, NOODLE)
    cv.wave(150, 300, 300, 252, 26, 2.8, 10, NOODLE)
    cv.wave(880, 560, 978, 520, 20, 2.4, 9, NOODLE)
    for x, y, r in [(330, 250, 10), (905, 655, 9), (180, 625, 9),
                    (700, 830, 8), (960, 640, 7)]:
        cv.circle(x, y, r, C("#ffb703"))
        cv.circle(x - r * 0.3, y - r * 0.3, r * 0.35, C("#fff3c4"))


def render():
    cv = Canvas()
    cv.gradient(SPACE_TOP, SPACE_BOT)
    stars(cv)
    window(cv)
    corgi(cv)
    ramen(cv)
    draw_text(cv, "ZERO-G RAMEN", 512, 952, 9, C("#ffe9a8"), C("#101a3d"))
    # downsample 2x with a box filter, byte-parallel via big ints:
    # floor((a+b)/2) per byte is (a & b) + ((a ^ b) >> 1) masked
    def avg_bytes(a, b):
        n = len(a)
        x = int.from_bytes(a, "big")
        y = int.from_bytes(b, "big")
        mask = int.from_bytes(b"\x7f" * n, "big")
        return ((x & y) + (((x ^ y) >> 1) & mask)).to_bytes(n, "big")

    out = bytearray(1024 * 1024 * 4)
    for y in range(1024):
        rows = [bytes(cv.px[(y * S + dy) * W * 4:(y * S + dy + 1) * W * 4])
                for dy in range(S)]
        for ch in range(4):
            planes = [row[ch::4] for row in rows]
            horiz = [avg_bytes(p[0::2], p[1::2]) for p in planes]
            out[y * 4096 + ch:(y + 1) * 4096:4] = avg_bytes(horiz[0], horiz[1])
    return bytes(out)


def write_png(path, rgba):
    def chunk(tag, data):
        body = tag + data
        return (struct.pack(">I", len(data)) + body +
                struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    raw = b"".join(b"\x00" + rgba[y * 4096:(y + 1) * 4096]
                   for y in range(1024))
    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 6, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(raw, 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"), render())


if __name__ == "__main__":
    main()
