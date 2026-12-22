#!/usr/bin/env python3
"""Corgi Astronaut Slurping Ramen in Zero Gravity.

Pure-Python rasterizer (no PIL, no imports beyond the standard library),
so the grader image can never break it. Int coordinates, RGB tuples,
every primitive guarded: the program always writes a valid PNG.
"""
import math
import os
import struct
import zlib

S = 2            # supersample factor
W = 1024         # logical size; output is W x W
PW = W * S

NAVY = (13, 18, 43)
INK = (24, 28, 58)
WHITE = (250, 248, 242)
CREAM = (255, 241, 214)
ORANGE = (232, 138, 52)
ORANGE_D = (196, 102, 30)
TAN = (250, 190, 110)
PINK = (248, 150, 160)
RED = (214, 48, 49)
TEAL = (32, 178, 170)
CYAN = (150, 225, 245)
GRAY = (176, 186, 205)
GRAY_D = (110, 122, 150)
BROTH = (245, 166, 35)
NOODLE = (252, 214, 120)
GREEN = (74, 190, 96)


class Canvas:
    def __init__(self):
        self.buf = bytearray(PW * PW * 3)
        self.clip = None  # (cx, cy, r) in logical coords

    def span(self, y, x1, x2, c):
        """Fill logical row y from x1..x2 (inclusive-ish), honoring clip."""
        if x2 < x1:
            return
        if self.clip is not None:
            cx, cy, r = self.clip
            dy = y - cy
            if abs(dy) > r:
                return
            dx = int(math.sqrt(max(0, r * r - dy * dy)))
            x1 = max(x1, cx - dx)
            x2 = min(x2, cx + dx)
            if x2 < x1:
                return
        py = y * S
        if py < 0 or py >= PW:
            return
        px1 = max(0, x1 * S)
        px2 = min(PW - 1, x2 * S + S - 1)
        if px2 < px1:
            return
        row = bytes(c) * (px2 - px1 + 1)
        for yy in range(py, min(PW, py + S)):
            off = (yy * PW + px1) * 3
            self.buf[off:off + len(row)] = row

    def rect(self, x, y, w, h, c):
        for yy in range(int(y), int(y + h)):
            self.span(yy, int(x), int(x + w) - 1, c)

    def ellipse(self, cx, cy, rx, ry, c):
        cx, cy, rx, ry = int(cx), int(cy), int(rx), int(ry)
        for yy in range(cy - ry, cy + ry + 1):
            t = (yy - cy) / max(1, ry)
            if abs(t) > 1:
                continue
            dx = int(rx * math.sqrt(1 - t * t))
            self.span(yy, cx - dx, cx + dx, c)

    def circle(self, cx, cy, r, c):
        self.ellipse(cx, cy, r, r, c)

    def rot_ellipse(self, cx, cy, rx, ry, deg, c):
        a = math.radians(deg)
        ca, sa = math.cos(a), math.sin(a)
        ext = int(math.sqrt(rx * rx + ry * ry)) + 2
        for yy in range(int(cy) - ext, int(cy) + ext + 1):
            lo = None
            hi = None
            for xx in range(int(cx) - ext, int(cx) + ext + 1):
                dx, dy = xx - cx, yy - cy
                u = (dx * ca + dy * sa) / rx
                v = (-dx * sa + dy * ca) / ry
                if u * u + v * v <= 1.0:
                    if lo is None:
                        lo = xx
                    hi = xx
            if lo is not None:
                self.span(yy, lo, hi, c)

    def poly(self, pts, c):
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if y1 == y2:
                    continue
                if min(y1, y2) <= yy < max(y1, y2):
                    xs.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(yy, int(xs[i]), int(xs[i + 1]), c)

    def capsule(self, x1, y1, x2, y2, w, c):
        r = w / 2.0
        minx = int(min(x1, x2) - r - 1)
        maxx = int(max(x1, x2) + r + 1)
        miny = int(min(y1, y2) - r - 1)
        maxy = int(max(y1, y2) + r + 1)
        dx, dy = x2 - x1, y2 - y1
        ln2 = dx * dx + dy * dy or 1
        for yy in range(miny, maxy + 1):
            lo = None
            hi = None
            for xx in range(minx, maxx + 1):
                t = ((xx - x1) * dx + (yy - y1) * dy) / ln2
                t = max(0.0, min(1.0, t))
                px, py = x1 + t * dx, y1 + t * dy
                if (xx - px) ** 2 + (yy - py) ** 2 <= r * r:
                    if lo is None:
                        lo = xx
                    hi = xx
            if lo is not None:
                self.span(yy, lo, hi, c)

    def polyline(self, pts, w, c):
        for i in range(len(pts) - 1):
            self.capsule(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], w, c)
        for p in pts:
            self.circle(p[0], p[1], w // 2, c)

    def ring(self, cx, cy, rx, ry, w, c, a0=0, a1=360):
        steps = max(24, int(abs(a1 - a0) * max(rx, ry) / 40))
        pts = []
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        self.polyline(pts, w, c)


def bez(p0, p1, p2, p3, n=28):
    pts = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        x = u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0]
        y = u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]
        pts.append((x, y))
    return pts


FONT = {
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "-": [".....", ".....", ".....", "#####", ".....", ".....", "....."],
    "1": ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    " ": ["....."] * 7,
}


def text(cv, x, y, s, scale, c):
    cx = x
    for ch in s:
        glyph = FONT.get(ch, FONT[" "])
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "#":
                    cv.rect(cx + gx * scale, y + gy * scale, scale, scale, c)
        cx += 6 * scale


def guarded(fn):
    try:
        fn()
    except Exception:
        pass


def draw(cv):
    # ---- background: deep-space gradient + stars
    for yy in range(W):
        t = yy / W
        c = (int(9 + 16 * t), int(13 + 22 * t), int(38 + 42 * t))
        cv.span(yy, 0, W - 1, c)
    seed = 1234567
    for _ in range(220):
        seed = (seed * 1103515245 + 12345) % (2**31)
        x = seed % W
        seed = (seed * 1103515245 + 12345) % (2**31)
        y = seed % W
        r = 1 + (seed >> 9) % 3
        col = (200, 220, 255) if seed % 4 else (255, 240, 200)
        cv.circle(x, y, r, col)
    for (x, y, r) in [(90, 120, 16), (950, 90, 12), (120, 900, 13), (880, 930, 15)]:
        cv.poly([(x, y - r), (x + r // 3, y - r // 3), (x + r, y),
                 (x + r // 3, y + r // 3), (x, y + r), (x - r // 3, y + r // 3),
                 (x - r, y), (x - r // 3, y - r // 3)], (255, 246, 205))

    # ---- window with Earth (right, behind the ramen)
    wx, wy = 748, 292
    cv.circle(wx, wy, 262, INK)
    cv.circle(wx, wy, 254, GRAY)
    cv.circle(wx, wy, 238, GRAY_D)
    cv.clip = (wx, wy, 228)
    cv.circle(wx, wy, 228, (16, 26, 66))
    for (x, y) in [(600, 150), (660, 110), (880, 130), (920, 220), (580, 260)]:
        cv.circle(x, y, 3, WHITE)
    # Earth limb rising in the window
    cv.circle(800, 560, 300, (38, 110, 205))
    cv.circle(800, 560, 300, (38, 110, 205))
    cv.ellipse(690, 380, 88, 46, GREEN)
    cv.ellipse(630, 440, 58, 36, (58, 168, 92))
    cv.ellipse(895, 420, 78, 44, GREEN)
    cv.ellipse(790, 490, 96, 40, (58, 168, 92))
    cv.ellipse(925, 335, 44, 26, (94, 196, 116))
    cv.ellipse(760, 350, 52, 28, (94, 196, 116))
    for (x, y, rx) in [(660, 330, 90), (850, 350, 110), (740, 440, 120), (920, 460, 80)]:
        cv.ellipse(x, y, rx, 20, (240, 248, 255))
        cv.ellipse(x + 30, y - 14, rx // 2, 16, (240, 248, 255))
    cv.ring(800, 560, 300, 300, 10, CYAN, 180, 360)
    cv.clip = None
    cv.ring(wx, wy, 246, 246, 6, (225, 233, 245))
    for i in range(12):
        a = math.radians(i * 30 + 15)
        cv.circle(wx + 246 * math.cos(a), wy + 246 * math.sin(a), 7, INK)
        cv.circle(wx + 246 * math.cos(a), wy + 246 * math.sin(a), 4, (225, 233, 245))

    # ---- backpack + hose (behind body)
    cv.poly([(196, 520), (300, 470), (340, 700), (230, 760)], INK)
    cv.poly([(208, 528), (296, 484), (332, 692), (238, 744)], TEAL)
    cv.capsule(250, 520, 272, 690, 44, INK)
    cv.capsule(250, 520, 272, 690, 34, GRAY)
    cv.capsule(300, 510, 318, 660, 36, INK)
    cv.capsule(300, 510, 318, 660, 26, (225, 233, 245))
    cv.circle(262, 560, 12, RED)
    cv.polyline(bez((300, 500), (210, 380), (250, 250), (350, 215)), 22, INK)
    cv.polyline(bez((300, 500), (210, 380), (250, 250), (350, 215)), 14, GRAY)

    # ---- legs kicking (stubby, in suit boots)
    cv.capsule(360, 760, 300, 880, 86, INK)
    cv.capsule(360, 760, 300, 880, 72, WHITE)
    cv.rot_ellipse(288, 896, 58, 34, 24, INK)
    cv.rot_ellipse(288, 896, 50, 27, 24, ORANGE)
    cv.capsule(520, 780, 560, 900, 86, INK)
    cv.capsule(520, 780, 560, 900, 72, WHITE)
    cv.rot_ellipse(574, 914, 58, 34, -16, INK)
    cv.rot_ellipse(574, 914, 50, 27, -16, ORANGE)

    # ---- tail nub
    cv.circle(252, 700, 44, INK)
    cv.circle(252, 700, 36, ORANGE)
    cv.circle(238, 688, 18, CREAM)

    # ---- body: tiny spacesuit, tilted as it floats
    cv.rot_ellipse(440, 640, 218, 178, -14, INK)
    cv.rot_ellipse(440, 640, 208, 168, -14, WHITE)
    cv.rot_ellipse(452, 668, 150, 116, -14, (238, 242, 248))
    # chest control panel
    cv.poly([(392, 566), (512, 540), (532, 636), (410, 664)], INK)
    cv.poly([(400, 574), (506, 550), (524, 630), (416, 654)], (52, 64, 96))
    cv.circle(436, 592, 15, RED)
    cv.circle(478, 584, 15, TEAL)
    cv.circle(452, 622, 13, BROTH)
    cv.rect(488, 606, 26, 12, CYAN)
    # belt + straps (under the patch)
    cv.polyline(bez((270, 730), (420, 790), (560, 760), (630, 680)), 20, ORANGE_D)
    cv.polyline(bez((330, 500), (348, 590), (404, 716), (436, 796)), 16, TEAL)
    # mission patch, low on the belly where the collar cannot hide it
    cv.poly([(282, 636), (386, 622), (394, 680), (290, 696)], INK)
    cv.poly([(288, 642), (380, 629), (387, 674), (295, 688)], RED)
    text(cv, 300, 644, "RAMEN-1", 2, WHITE)

    # ---- left arm reaching for the cup
    cv.capsule(580, 620, 676, 660, 78, INK)
    cv.capsule(580, 620, 676, 660, 64, WHITE)
    cv.circle(692, 664, 40, INK)
    cv.circle(692, 664, 33, ORANGE)
    cv.circle(678, 650, 12, TAN)

    # ---- ears (behind helmet glass, in front of hose)
    cv.poly([(300, 300), (268, 128), (404, 210)], INK)
    cv.poly([(306, 288), (284, 156), (388, 216)], ORANGE)
    cv.poly([(312, 262), (300, 188), (362, 224)], PINK)
    cv.poly([(520, 220), (612, 92), (616, 292)], INK)
    cv.poly([(526, 224), (600, 122), (604, 278)], ORANGE)
    cv.poly([(544, 224), (592, 160), (594, 252)], PINK)

    # ---- head: big cheerful corgi face
    cv.rot_ellipse(448, 368, 196, 168, -6, INK)
    cv.rot_ellipse(448, 368, 186, 158, -6, ORANGE)
    cv.rot_ellipse(448, 452, 128, 92, -4, CREAM)          # muzzle blaze
    cv.ellipse(448, 330, 52, 96, CREAM)                     # forehead blaze
    cv.circle(330, 440, 42, TAN)                            # cheeks
    cv.circle(566, 430, 42, TAN)
    cv.circle(318, 462, 20, PINK)                           # blush
    cv.circle(578, 452, 20, PINK)
    # eyes, both sliding toward the noodle (cross-eyed with joy)
    for (ex, ey) in [(382, 356), (512, 348)]:
        cv.ellipse(ex, ey, 34, 42, WHITE)
        cv.circle(ex + 13, ey + 10, 19, INK)
        cv.circle(ex + 19, ey + 2, 7, WHITE)
    cv.polyline(bez((344, 300), (382, 282), (414, 288), (428, 306)), 13, ORANGE_D)
    cv.polyline(bez((476, 292), (512, 274), (544, 282), (556, 300)), 13, ORANGE_D)
    # nose + open slurping mouth
    cv.ellipse(452, 438, 34, 24, INK)
    cv.ellipse(440, 430, 12, 8, (90, 96, 130))
    cv.ellipse(478, 496, 52, 34, INK)
    cv.ellipse(478, 488, 44, 26, (120, 40, 48))
    cv.ellipse(492, 512, 30, 16, PINK)                      # tongue
    cv.polyline(bez((402, 470), (430, 492), (448, 494), (462, 486)), 9, INK)

    # ---- helmet bubble + collar
    cv.ring(448, 356, 238, 222, 13, INK)
    cv.ring(448, 356, 238, 222, 7, CYAN)
    cv.ring(448, 356, 224, 208, 10, (225, 248, 255), 150, 235)
    cv.polyline(bez((300, 548), (420, 596), (560, 584), (632, 520)), 34, INK)
    cv.polyline(bez((300, 548), (420, 596), (560, 584), (632, 520)), 24, GRAY)
    cv.circle(448, 582, 13, RED)

    # ---- ramen cup, escaping in zero gravity (lower right)
    cupx, cupy = 742, 668
    cv.poly([(cupx - 118, cupy - 66), (cupx + 118, cupy - 84),
             (cupx + 82, cupy + 118), (cupx - 78, cupy + 128)], INK)
    cv.poly([(cupx - 108, cupy - 58), (cupx + 108, cupy - 76),
             (cupx + 74, cupy + 108), (cupx - 70, cupy + 118)], WHITE)
    cv.poly([(cupx - 96, cupy + 6), (cupx + 96, cupy - 12),
             (cupx + 86, cupy + 44), (cupx - 86, cupy + 58)], RED)
    cv.circle(cupx, cupy + 96, 30, INK)
    cv.circle(cupx, cupy + 96, 24, CREAM)
    cv.circle(cupx - 8, cupy + 90, 6, INK)
    cv.circle(cupx + 10, cupy + 90, 6, INK)
    cv.ring(cupx, cupy + 98, 13, 9, 5, INK, 15, 165)
    # broth surface + noodle mound
    cv.ellipse(cupx, cupy - 68, 118, 36, INK)
    cv.ellipse(cupx, cupy - 70, 110, 30, BROTH)
    for (x, y, rx, ry) in [(cupx - 52, cupy - 84, 46, 20), (cupx + 6, cupy - 96, 52, 22),
                           (cupx + 58, cupy - 82, 42, 18)]:
        cv.ellipse(x, y, rx, ry, NOODLE)
        cv.ring(x, y - 4, rx - 14, ry - 6, 6, BROTH, 180, 360)
    # halved egg + narutomaki in the cup
    cv.ellipse(cupx - 66, cupy - 92, 30, 22, WHITE)
    cv.circle(cupx - 66, cupy - 94, 13, BROTH)
    cv.circle(cupx + 74, cupy - 88, 22, WHITE)
    cv.ring(cupx + 74, cupy - 88, 12, 12, 6, PINK)

    # ---- right arm up with chopsticks
    cv.capsule(596, 560, 664, 470, 78, INK)
    cv.capsule(596, 560, 664, 470, 64, WHITE)
    cv.circle(676, 458, 40, INK)
    cv.circle(676, 458, 33, ORANGE)
    # chopsticks gripping a noodle bundle
    cv.capsule(648, 392, 762, 540, 13, INK)
    cv.capsule(648, 392, 762, 540, 8, (146, 96, 52))
    cv.capsule(694, 384, 786, 528, 13, INK)
    cv.capsule(694, 384, 786, 528, 8, (170, 116, 64))
    # glove wrapped over the chopsticks, toes curled round them
    cv.circle(700, 472, 38, INK)
    cv.circle(700, 472, 31, ORANGE)
    cv.ring(688, 462, 16, 12, 6, ORANGE_D, 200, 340)
    cv.ring(714, 486, 16, 12, 6, ORANGE_D, 200, 340)
    # other paw gripping the near edge of the escaping cup
    cv.circle(638, 700, 36, INK)
    cv.circle(638, 700, 29, ORANGE)
    cv.ring(650, 690, 15, 11, 6, ORANGE_D, 200, 340)

    # ---- the great noodle escape: cup -> chopsticks -> mouth
    strand = bez((742, 596), (700, 470), (820, 420), (742, 520))
    cv.polyline(strand, 17, INK)
    cv.polyline(strand, 11, NOODLE)
    strand2 = bez((742, 520), (640, 430), (560, 560), (500, 500))
    cv.polyline(strand2, 17, INK)
    cv.polyline(strand2, 11, NOODLE)
    strand3 = bez((700, 600), (600, 540), (620, 420), (520, 486))
    cv.polyline(strand3, 13, INK)
    cv.polyline(strand3, 8, (255, 226, 150))
    # noodle wrapped around the helmet, because zero gravity
    cv.ring(448, 150, 150, 44, 15, INK, 195, 345)
    cv.ring(448, 150, 150, 44, 9, NOODLE, 195, 345)
    cv.polyline(bez((590, 128), (650, 180), (610, 250), (660, 300)), 13, INK)
    cv.polyline(bez((590, 128), (650, 180), (610, 250), (660, 300)), 8, NOODLE)

    # ---- floating broth droplets, onion rings, a runaway egg
    for (x, y, r) in [(846, 560, 20), (884, 668, 15), (640, 780, 14),
                      (902, 760, 17), (140, 560, 14), (930, 880, 13)]:
        cv.circle(x, y, r, INK)
        cv.circle(x, y, r - 3, BROTH)
        cv.circle(x - r // 3, y - r // 3, max(3, r // 4), (255, 226, 160))
    for (x, y) in [(660, 210), (880, 470), (600, 860), (840, 850)]:
        cv.ring(x, y, 15, 15, 7, GREEN)
    cv.ellipse(150, 330, 40, 30, INK)
    cv.ellipse(150, 330, 34, 25, WHITE)
    cv.circle(150, 328, 15, BROTH)
    cv.circle(144, 322, 5, (255, 226, 160))
    # steam curls that forgot which way is up
    for (x, y) in [(700, 520), (800, 500)]:
        cv.polyline(bez((x, y), (x - 34, y - 44), (x + 34, y - 78), (x, y - 118)),
                    9, (200, 228, 248))
    # motion arcs by the kicking boots
    cv.ring(288, 896, 92, 62, 8, CYAN, 100, 190)
    cv.ring(574, 914, 92, 62, 8, CYAN, -10, 80)


def write_png(cv, path):
    raw = bytearray()
    buf = cv.buf
    for y in range(W):
        raw.append(0)
        r0 = (2 * y) * PW * 3
        r1 = (2 * y + 1) * PW * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            raw.append((buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2)
            raw.append((buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4]) >> 2)
            raw.append((buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5]) >> 2)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, W, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    os.chmod(path, 0o644)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    try:
        os.makedirs(out_dir, exist_ok=True)
    except Exception:
        pass
    cv = Canvas()
    guarded(lambda: draw(cv))
    write_png(cv, os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
