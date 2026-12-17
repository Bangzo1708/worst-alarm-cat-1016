#!/usr/bin/env python3
"""World's Worst Alarm Clock: Wake the Cat.

One caption-free picture, drawn from scratch with a tiny supersampling
rasteriser (stdlib only): a tiny alarm clock leaps, rings, shouts through
a megaphone and tickles with a feather, while the enormous orange cat,
eyes still shut, calmly reaches over and presses its snooze button.
"""
import math
import os
import struct
import sys
import zlib

S = 2                      # supersample factor
W = H = 1024 * S
INK = (38, 34, 64)         # deep indigo outline


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


class Canvas:
    def __init__(self):
        self.px = bytearray(W * H * 3)

    def span(self, y, x0, x1, col):
        if y < 0 or y >= H:
            return
        x0 = max(0, int(x0)); x1 = min(W - 1, int(x1))
        if x1 < x0:
            return
        i = (y * W + x0) * 3
        self.px[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)

    def vgrad(self, y0, y1, top, bot):
        for y in range(int(y0 * S), int(y1 * S)):
            t = (y / S - y0) / max(1.0, y1 - y0)
            self.span(y, 0, W - 1, mix(top, bot, t))

    def poly(self, pts, col):
        p = [(x * S, y * S) for x, y in pts]
        ys = [q[1] for q in p]
        for y in range(max(0, int(min(ys))), min(H - 1, int(max(ys)))):
            xs = []
            for i in range(len(p)):
                x1, y1 = p[i]; x2, y2 = p[(i + 1) % len(p)]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.span(y, xs[i], xs[i + 1], col)

    def ellipse(self, cx, cy, rx, ry, col, rot=0.0):
        cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
        c, s = math.cos(rot), math.sin(rot)
        ext = math.sqrt((rx * c) ** 2 + (ry * s) ** 2)
        exty = math.sqrt((rx * s) ** 2 + (ry * c) ** 2)
        for y in range(max(0, int(cy - exty)), min(H - 1, int(cy + exty))):
            dy = y - cy
            # solve ((dx c + dy s)/rx)^2 + ((-dx s + dy c)/ry)^2 = 1 for dx
            A = (c / rx) ** 2 + (s / ry) ** 2
            B = 2 * dy * (c * s / rx ** 2 - s * c / ry ** 2)
            C = (dy * s / rx) ** 2 + (dy * c / ry) ** 2 - 1
            disc = B * B - 4 * A * C
            if disc < 0:
                continue
            r = math.sqrt(disc)
            self.span(y, cx + (-B - r) / (2 * A), cx + (-B + r) / (2 * A), col)

    def circle(self, cx, cy, r, col):
        self.ellipse(cx, cy, r, r, col)

    def line(self, p1, p2, w, col):
        dx, dy = p2[0] - p1[0], p2[1] - p1[1]
        n = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / n * w / 2, dx / n * w / 2
        self.poly([(p1[0] + nx, p1[1] + ny), (p2[0] + nx, p2[1] + ny),
                   (p2[0] - nx, p2[1] - ny), (p1[0] - nx, p1[1] - ny)], col)
        self.circle(p1[0], p1[1], w / 2, col)
        self.circle(p2[0], p2[1], w / 2, col)

    def curve(self, pts, w, col):
        # Catmull-Rom through pts, stroked as short capsules.
        p = [pts[0]] + list(pts) + [pts[-1]]
        prev = None
        for i in range(len(p) - 3):
            for t in [j / 14 for j in range(15)]:
                q = []
                for k in range(2):
                    a, b, cc, d = p[i][k], p[i + 1][k], p[i + 2][k], p[i + 3][k]
                    q.append(0.5 * ((2 * b) + (-a + cc) * t +
                                    (2 * a - 5 * b + 4 * cc - d) * t * t +
                                    (-a + 3 * b - 3 * cc + d) * t ** 3))
                if prev is not None:
                    self.line(prev, q, w, col)
                prev = q

    def arc(self, cx, cy, r, a0, a1, w, col, ry=None):
        steps = max(8, int(abs(a1 - a0) * r / 6))
        prev = None
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            q = (cx + r * math.cos(a), cy + (ry or r) * math.sin(a))
            if prev is not None:
                self.line(prev, q, w, col)
            prev = q

    def blob(self, cx, cy, rx, ry, col, rot=0.0, ow=7):
        self.ellipse(cx, cy, rx + ow, ry + ow, INK, rot)
        self.ellipse(cx, cy, rx, ry, col, rot)


def draw():
    c = Canvas()
    # ---- room: dawn wall, arched window, floor -------------------------
    c.vgrad(0, 1024, (43, 92, 110), (94, 150, 148))
    c.poly([(70, 760), (70, 300), (150, 130), (330, 70), (510, 130),
            (590, 300), (590, 760)], (255, 214, 150))          # window glow
    c.poly([(95, 760), (95, 310), (165, 155), (330, 98), (495, 155),
            (565, 310), (565, 760)], (255, 233, 184))
    c.circle(330, 330, 120, (255, 196, 92))                     # low sun
    c.circle(330, 330, 96, (255, 214, 120))
    c.line((330, 98), (330, 760), 14, (43, 92, 110))            # window bars
    c.line((95, 430), (565, 430), 14, (43, 92, 110))
    c.vgrad(760, 1024, (146, 96, 66), (110, 68, 48))            # floor
    for i, y in enumerate(range(800, 1024, 56)):
        c.line((0, y), (1024, y), 5, (92, 56, 40))
    c.ellipse(620, 905, 430, 92, (84, 62, 110))                 # rug
    c.ellipse(620, 900, 400, 80, (108, 82, 140))
    c.ellipse(620, 898, 330, 60, (128, 100, 162))

    ORANGE = (242, 140, 40); DARKO = (198, 96, 24); CREAM = (255, 238, 205)
    PINK = (244, 150, 150)

    # ---- the cat: one enormous blissful loaf --------------------------
    c.ellipse(700, 838, 350, 96, INK)                          # cushion
    c.ellipse(700, 828, 350, 96, (88, 66, 132))
    c.ellipse(700, 820, 316, 78, (116, 90, 164))
    c.blob(725, 695, 322, 188, ORANGE, rot=-0.10)               # body
    c.ellipse(745, 752, 218, 118, CREAM, rot=-0.08)            # belly
    for i, x in enumerate((800, 880, 950)):                     # body stripes
        c.arc(x, 640, 66 - i * 8, -1.25, 0.55, 17, DARKO, ry=96)
    # tail curling round the front of the cushion
    c.curve([(990, 760), (1010, 860), (900, 935), (720, 950), (560, 928)],
            62, INK)
    c.curve([(990, 760), (1010, 860), (900, 935), (720, 950), (560, 928)],
            48, ORANGE)
    for x, y in ((935, 905), (820, 940), (690, 945)):
        c.line((x, y - 24), (x + 8, y + 24), 15, DARKO)
    c.ellipse(545, 922, 52, 34, CREAM, rot=0.2)                 # tail tip
    # hind paw draped over the cushion edge
    c.blob(905, 812, 86, 46, ORANGE, rot=0.35)
    for dx in (-34, 0, 34):
        c.line((905 + dx, 838), (905 + dx + 10, 862), 7, INK)
    # ears, then head
    c.poly([(432, 512), (448, 368), (548, 452)], INK)
    c.poly([(442, 496), (456, 396), (530, 452)], ORANGE)
    c.poly([(462, 470), (468, 420), (508, 452)], PINK)
    c.poly([(612, 452), (706, 362), (724, 512)], INK)
    c.poly([(622, 452), (694, 390), (706, 496)], ORANGE)
    c.poly([(644, 452), (684, 416), (688, 472)], PINK)
    c.blob(575, 615, 168, 158, ORANGE)                          # head
    for x in (520, 575, 630):                                   # forehead stripes
        c.arc(x, 520, 30, -2.5, -0.65, 14, DARKO, ry=44)
    c.ellipse(575, 688, 102, 70, CREAM)                         # muzzle
    c.ellipse(575, 652, 26, 17, (224, 96, 110))                 # nose
    c.arc(548, 668, 27, 0.25, 2.6, 8, INK, ry=22)               # smug smile
    c.arc(602, 668, 27, 0.55, 2.9, 8, INK, ry=22)
    c.ellipse(575, 708, 20, 11, PINK)                           # tongue tip
    c.arc(482, 600, 40, 0.35, 2.8, 11, INK, ry=30)              # shut eyes
    c.arc(668, 600, 40, 0.35, 2.8, 11, INK, ry=30)
    c.ellipse(448, 652, 30, 17, PINK, rot=0.3)                  # cheeks
    c.ellipse(702, 652, 30, 17, PINK, rot=-0.3)
    for sgn in (-1, 1):                                         # whiskers
        for i, dy in enumerate((-16, 4, 24)):
            c.line((575 + sgn * 78, 664 + dy),
                   (575 + sgn * 196, 648 + dy * 2), 6, (255, 250, 238))
    # sleep bubbles drifting from the nose
    for x, y, r in ((512, 612, 13), (486, 572, 18), (452, 522, 24)):
        c.circle(x, y, r, (210, 240, 245))
        c.circle(x - r // 3, y - r // 3, max(3, r // 3), (255, 255, 255))

    # ---- the clock: tiny, mid-leap, giving everything -----------------
    CX, CY = 218, 352
    for a in (-2.7, -2.2, 2.5, 2.95, 0.5, 1.05):               # vibration ticks
        c.line((CX + 138 * math.cos(a), CY + 138 * math.sin(a)),
               (CX + 168 * math.cos(a), CY + 168 * math.sin(a)), 11, INK)
    # legs kicking in opposite directions, little shoes
    c.line((CX - 46, CY + 96), (CX - 118, CY + 168), 26, INK)
    c.line((CX - 46, CY + 96), (CX - 118, CY + 168), 15, (214, 64, 64))
    c.blob(CX - 138, CY + 178, 44, 24, (52, 52, 96), rot=-0.5)
    c.line((CX + 52, CY + 96), (CX + 66, CY + 196), 26, INK)
    c.line((CX + 52, CY + 96), (CX + 66, CY + 196), 15, (214, 64, 64))
    c.blob(CX + 84, CY + 210, 46, 24, (52, 52, 96), rot=0.25)
    # bells + hammer, ringing hard
    c.line((CX - 66, CY - 78), (CX - 104, CY - 118), 20, INK)
    c.line((CX + 66, CY - 78), (CX + 104, CY - 118), 20, INK)
    c.blob(CX - 122, CY - 128, 58, 40, (250, 190, 60), rot=-0.65)
    c.blob(CX + 122, CY - 128, 58, 40, (250, 190, 60), rot=0.65)
    c.line((CX, CY - 104), (CX - 34, CY - 156), 13, INK)
    c.circle(CX - 40, CY - 162, 17, INK)
    for cxb, sgn in ((CX - 122, -1), (CX + 122, 1)):            # ring arcs
        for r in (74, 102):
            c.arc(cxb, CY - 128, r, -2.4 if sgn < 0 else -0.75,
                  -1.55 if sgn < 0 else 0.1, 9, INK)
    # body
    c.blob(CX, CY, 112, 112, (222, 70, 66))
    c.circle(CX, CY, 90, INK)
    c.circle(CX, CY, 84, (255, 246, 224))
    for k in range(12):                                         # tick marks
        a = k * math.pi / 6
        r1 = 66 if k % 3 == 0 else 72
        c.line((CX + r1 * math.cos(a), CY + r1 * math.sin(a)),
               (CX + 79 * math.cos(a), CY + 79 * math.sin(a)),
               8 if k % 3 == 0 else 5, INK)
    # frantic face: eyes locked on the cat, mouth wide open
    c.ellipse(CX - 34, CY - 26, 21, 26, (255, 255, 255))
    c.ellipse(CX + 34, CY - 26, 21, 26, (255, 255, 255))
    c.circle(CX - 24, CY - 16, 10, INK)
    c.circle(CX + 44, CY - 16, 10, INK)
    c.line((CX - 56, CY - 62), (CX - 16, CY - 46), 10, INK)     # strained brows
    c.line((CX + 56, CY - 62), (CX + 16, CY - 46), 10, INK)
    c.ellipse(CX + 4, CY + 38, 30, 38, INK)                    # shouting mouth
    c.ellipse(CX + 4, CY + 38, 24, 32, (128, 36, 48))
    c.ellipse(CX + 4, CY + 58, 17, 12, PINK)
    c.ellipse(CX - 62, CY + 22, 17, 11, PINK, rot=0.4)
    # sweat flying off
    for x, y, r in ((CX - 152, CY - 30, 15), (CX - 128, CY + 52, 12),
                    (CX + 96, CY - 196, 13)):
        c.poly([(x - r, y + r), (x + r, y + r), (x, y - r * 2)], (140, 205, 235))
        c.circle(x, y + r // 2, r, (140, 205, 235))

    # megaphone arm, aimed straight at the cat's ear
    c.line((CX + 100, CY + 30), (CX + 168, CY + 6), 26, INK)
    c.line((CX + 100, CY + 30), (CX + 168, CY + 6), 15, (222, 70, 66))
    c.poly([(CX + 158, CY - 26), (CX + 262, CY - 84), (CX + 262, CY + 96),
            (CX + 158, CY + 38)], INK)
    c.poly([(CX + 166, CY - 18), (CX + 254, CY - 72), (CX + 254, CY + 84),
            (CX + 166, CY + 30)], (46, 150, 160))
    c.ellipse(CX + 258, CY + 6, 20, 86, INK)
    c.ellipse(CX + 258, CY + 6, 13, 76, (250, 190, 60))
    for r in (40, 68, 96):                                      # sound waves
        c.arc(CX + 292, CY - 6, r, -0.8, 0.8, 10, (255, 214, 120), ry=r * 1.3)
    # feather arm, tickling the cat's nose
    c.line((CX + 66, CY + 92), (CX + 182, CY + 214), 26, INK)
    c.line((CX + 66, CY + 92), (CX + 182, CY + 214), 15, (222, 70, 66))
    c.line((CX + 182, CY + 214), (CX + 338, CY + 296), 7, INK)  # quill
    c.blob(CX + 262, CY + 252, 82, 21, (250, 250, 246), rot=0.47, ow=5)
    for t in (0.18, 0.38, 0.58, 0.78):                          # feather barbs
        bx = CX + 196 + 132 * t; by = CY + 220 + 66 * t
        c.line((bx, by), (bx - 16, by - 30), 5, (170, 196, 214))
        c.line((bx, by), (bx + 26, by + 22), 5, (170, 196, 214))
    for dx, dy in ((352, 268), (366, 300), (344, 330)):        # nose twitch
        c.line((CX + dx - 14, CY + dy), (CX + dx + 12, CY + dy - 8), 7, INK)

    # ---- the punchline: one lazy paw presses snooze -------------------
    c.poly([(CX - 26, CY - 128), (CX + 26, CY - 128), (CX + 26, CY - 104),
            (CX - 26, CY - 104)], INK)                          # snooze button
    c.poly([(CX - 19, CY - 122), (CX + 19, CY - 122), (CX + 19, CY - 106),
            (CX - 19, CY - 106)], (250, 190, 60))
    paw = [(806, 596), (700, 380), (520, 232), (348, 182), (252, 196)]
    c.curve(paw, 68, INK)
    c.curve(paw, 54, ORANGE)
    c.blob(806, 596, 52, 44, ORANGE, rot=0.4)                   # shoulder
    c.blob(228, 198, 54, 36, ORANGE, rot=-0.18)                 # paw on button
    for dx in (-28, 0, 28):
        c.line((228 + dx, 176), (228 + dx - 4, 154), 7, INK)
    c.ellipse(228, 214, 24, 14, PINK, rot=-0.18)                # paw pad
    c.poly([(CX + 30, CY - 122), (CX + 58, CY - 122), (CX + 58, CY - 104),
            (CX + 30, CY - 104)], INK)                          # button peeking out
    c.poly([(CX + 35, CY - 117), (CX + 53, CY - 117), (CX + 53, CY - 106),
            (CX + 35, CY - 106)], (250, 190, 60))
    return c


def save(canvas, path):
    out = bytearray(1024 * 1024 * 3)
    src = canvas.px
    for y in range(1024):
        r0 = (2 * y) * W * 3
        r1 = r0 + W * 3
        o = y * 1024 * 3
        for x in range(1024):
            i0 = r0 + 6 * x; i1 = r1 + 6 * x; j = o + 3 * x
            out[j] = (src[i0] + src[i0 + 3] + src[i1] + src[i1 + 3]) >> 2
            out[j + 1] = (src[i0 + 1] + src[i0 + 4] + src[i1 + 1] + src[i1 + 4]) >> 2
            out[j + 2] = (src[i0 + 2] + src[i0 + 5] + src[i1 + 2] + src[i1 + 5]) >> 2
    raw = b"".join(b"\x00" + bytes(out[y * 3072:(y + 1) * 3072])
                   for y in range(1024))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(raw, 9)) +
           chunk(b"IEND", b""))
    parent = os.path.dirname(path)
    if parent and not os.path.isdir(parent):
        os.makedirs(parent, exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)


if __name__ == "__main__":
    save(draw(), sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png")
