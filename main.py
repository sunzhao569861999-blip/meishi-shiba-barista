"""Shiba Barista Latte Art Sprint: one 1024x1024 PNG, stdlib only.

A shiba in a cap and apron works the counter, pouring a milk stream into
a cup while a finished latte with heart art steams in the foreground.
Shapes are scanline-rasterised into a byte buffer and PNG-encoded by
hand, so no image library is needed at run time.
"""

import math
import os
import struct
import sys
import zlib

SIZE = 1024

# Palette
TEAL = (52, 110, 108)
TEAL_DEEP = (38, 88, 88)
CREAM_WALL = (250, 238, 216)
WOOD = (146, 96, 58)
WOOD_DARK = (116, 72, 42)
SHIBA = (216, 138, 74)
SHIBA_DARK = (188, 110, 52)
SHIBA_CREAM = (252, 238, 218)
APRON = (64, 96, 140)
APRON_DARK = (48, 76, 114)
CAP = (196, 72, 64)
INK = (52, 40, 34)
WHITE = (255, 253, 247)
PINK = (242, 168, 158)
STEEL = (188, 196, 204)
STEEL_DARK = (140, 150, 160)
LATTE = (198, 142, 92)
FOAM = (252, 244, 226)
LEAF = (82, 150, 92)
LAMP = (252, 206, 110)
BEAN = (104, 66, 40)


class Painter:
    """Tiny scanline rasteriser over an RGB byte buffer."""

    def __init__(self, size, background):
        self.size = size
        self.buf = bytearray(bytes(background) * size * size)

    def span(self, y, xa, xb, rgb):
        if not 0 <= y < self.size:
            return
        xa = max(0, int(xa))
        xb = min(self.size - 1, int(xb))
        if xb < xa:
            return
        i = (y * self.size + xa) * 3
        self.buf[i:i + (xb - xa + 1) * 3] = bytes(rgb) * (xb - xa + 1)

    def box(self, x0, y0, x1, y1, rgb):
        for y in range(int(y0), int(y1) + 1):
            self.span(y, x0, x1, rgb)

    def oval(self, cx, cy, rx, ry, rgb):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            k = (y - cy) / ry
            if abs(k) <= 1:
                half = rx * math.sqrt(1 - k * k)
                self.span(y, cx - half, cx + half, rgb)

    def disc(self, cx, cy, r, rgb):
        self.oval(cx, cy, r, r, rgb)

    def poly(self, pts, rgb):
        top = int(min(p[1] for p in pts))
        bottom = int(max(p[1] for p in pts))
        for y in range(top, bottom + 1):
            hits = []
            for (xa, ya), (xb, yb) in zip(pts, pts[1:] + pts[:1]):
                if ya != yb and (ya <= y < yb or yb <= y < ya):
                    hits.append(xa + (y - ya) * (xb - xa) / (yb - ya))
            hits.sort()
            for j in range(0, len(hits) - 1, 2):
                self.span(y, hits[j], hits[j + 1], rgb)

    def stroke(self, x0, y0, x1, y1, width, rgb):
        n = max(2, int(math.hypot(x1 - x0, y1 - y0)))
        for i in range(n + 1):
            t = i / n
            self.disc(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, width / 2, rgb)

    def curve(self, pts, width, rgb):
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            self.stroke(xa, ya, xb, yb, width, rgb)

    def png_bytes(self):
        rows = bytearray()
        stride = self.size * 3
        for y in range(self.size):
            rows.append(0)
            rows += self.buf[y * stride:(y + 1) * stride]

        def block(tag, payload):
            crc = zlib.crc32(tag + payload) & 0xFFFFFFFF
            return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", crc)

        ihdr = struct.pack(">IIBBBBB", self.size, self.size, 8, 2, 0, 0, 0)
        return (b"\x89PNG\r\n\x1a\n" + block(b"IHDR", ihdr) +
                block(b"IDAT", zlib.compress(bytes(rows), 6)) +
                block(b"IEND", b""))


def cafe(p):
    p.box(0, 0, SIZE - 1, 700, TEAL)
    p.box(0, 700, SIZE - 1, SIZE - 1, WOOD_DARK)
    # Arched window behind the barista.
    p.oval(512, 330, 300, 300, CREAM_WALL)
    p.box(212, 330, 812, 700, CREAM_WALL)
    p.oval(512, 330, 262, 262, (196, 226, 224))
    p.box(250, 330, 774, 700, (196, 226, 224))
    p.disc(668, 196, 40, LAMP)
    p.oval(380, 300, 86, 30, WHITE)
    p.oval(470, 282, 62, 24, WHITE)
    # Menu boards either side (blank chalk lines, no words needed).
    for bx in (56, 806):
        p.box(bx, 120, bx + 162, 360, WOOD_DARK)
        p.box(bx + 14, 134, bx + 148, 346, TEAL_DEEP)
        for i in range(5):
            y = 168 + i * 36
            p.box(bx + 30, y, bx + 30 + 88 - (i % 3) * 22, y + 9, (214, 228, 220))
        p.disc(bx + 81, 150, 12, LAMP)
    # Hanging lamps.
    for lx in (180, 512, 844):
        p.stroke(lx, 0, lx, 84, 6, INK)
        p.poly([(lx - 52, 140), (lx + 52, 140), (lx + 24, 84), (lx - 24, 84)], CAP)
        p.disc(lx, 148, 20, LAMP)
    # Shelf with jars and a plant.
    p.box(60, 470, 250, 486, WOOD)
    for jx, jc in ((92, LATTE), (140, BEAN), (188, FOAM)):
        p.box(jx, 408, jx + 36, 470, (226, 236, 238))
        p.box(jx + 4, 428, jx + 32, 466, jc)
        p.box(jx, 400, jx + 36, 410, WOOD_DARK)
    p.poly([(852, 486), (916, 486), (906, 428), (862, 428)], (190, 96, 58))
    for ang in (-50, -25, 0, 25, 50):
        a = math.radians(ang - 90)
        tip = (884 + 74 * math.cos(a), 428 + 74 * math.sin(a))
        p.stroke(884, 428, tip[0], tip[1], 9, LEAF)
        p.oval(tip[0], tip[1], 17, 11, LEAF)


def shiba(p):
    # Curled tail peeking out on the left.
    p.disc(268, 640, 62, SHIBA)
    p.disc(268, 640, 36, SHIBA_CREAM)
    p.disc(292, 612, 30, SHIBA)
    # Body in apron.
    p.oval(512, 690, 196, 190, SHIBA)
    p.poly([(412, 560), (612, 560), (648, 880), (376, 880)], APRON)
    p.poly([(412, 560), (612, 560), (620, 640), (404, 640)], APRON_DARK)
    p.box(452, 720, 572, 812, APRON_DARK)          # apron pocket
    p.stroke(452, 720, 572, 720, 7, WHITE)
    p.disc(512, 606, 15, LAMP)                      # apron button badge
    p.stroke(430, 560, 470, 470, 20, APRON)         # straps
    p.stroke(594, 560, 554, 470, 20, APRON)
    # Ears.
    p.poly([(372, 330), (396, 196), (486, 282)], SHIBA)
    p.poly([(652, 330), (628, 196), (538, 282)], SHIBA)
    p.poly([(396, 306), (410, 238), (456, 282)], PINK)
    p.poly([(628, 306), (614, 238), (568, 282)], PINK)
    # Head with cream cheeks and muzzle.
    p.disc(512, 396, 158, SHIBA)
    p.oval(512, 448, 122, 92, SHIBA_CREAM)
    p.oval(512, 478, 66, 46, WHITE)
    # Cap.
    p.oval(512, 288, 138, 66, CAP)
    p.box(374, 288, 650, 314, CAP)
    p.oval(512, 320, 152, 23, (168, 56, 50))
    p.disc(512, 222, 17, (168, 56, 50))
    p.disc(512, 292, 21, WHITE)                     # cap emblem: a bean
    p.stroke(512, 278, 506, 306, 6, BEAN)
    # Face: happy closed-eye arcs, nose, smile, blush.
    for ex in (442, 582):
        pts = [(ex + 30 * math.cos(math.radians(a)),
                408 - 22 * math.sin(math.radians(a))) for a in range(15, 166, 15)]
        p.curve(pts, 11, INK)
    p.oval(512, 458, 27, 19, INK)
    p.stroke(512, 476, 512, 492, 7, INK)
    for side in (-1, 1):
        pts = [(512 + side * 34 * math.sin(math.radians(a)),
                492 + 18 * math.sin(math.radians(a))) for a in range(0, 91, 15)]
        p.curve(pts, 7, INK)
    p.oval(404, 466, 30, 17, PINK)
    p.oval(620, 466, 30, 17, PINK)
    # Left paw resting on the counter, right paw raised with the pitcher.
    p.stroke(392, 640, 300, 790, 62, SHIBA)
    p.disc(292, 800, 42, SHIBA)
    p.oval(292, 812, 24, 15, SHIBA_CREAM)
    p.stroke(632, 630, 748, 540, 62, SHIBA)
    p.disc(756, 532, 42, SHIBA)


def counter_and_latte(p):
    # Counter front.
    p.box(0, 826, SIZE - 1, SIZE - 1, WOOD)
    p.box(0, 826, SIZE - 1, 856, WOOD_DARK)
    for x in range(90, SIZE, 150):
        p.box(x, 880, x + 8, SIZE - 1, WOOD_DARK)
    # Milk pitcher in the raised paw, tilted, pouring.
    p.poly([(726, 470), (826, 500), (800, 606), (712, 580)], STEEL)
    p.poly([(726, 470), (826, 500), (818, 532), (720, 504)], STEEL_DARK)
    p.oval(776, 486, 52, 17, FOAM)
    p.curve([(826, 512), (862, 548), (838, 592)], 13, STEEL_DARK)  # handle
    p.poly([(712, 500), (676, 528), (716, 540)], STEEL)            # spout
    # The milk stream arcing into the cup below.
    pts = []
    for i in range(21):
        t = i / 20
        x = 688 - 66 * t
        y = 530 + 268 * t * t
        pts.append((x, y))
    p.curve(pts, 9, FOAM)
    # Cup being poured into, centre-left on the counter.
    p.oval(612, 846, 96, 20, STEEL_DARK)            # saucer shadow line
    p.poly([(532, 800), (692, 800), (664, 878), (560, 878)], WHITE)
    p.oval(612, 800, 80, 21, LATTE)
    p.oval(612, 800, 34, 10, FOAM)
    p.curve([(692, 818), (732, 834), (690, 858)], 14, WHITE)  # handle
    # Finished latte in the foreground, heart art, steam curls.
    p.oval(268, 918, 150, 30, WOOD_DARK)
    p.poly([(158, 852), (378, 852), (340, 952), (196, 952)], CAP)
    p.oval(268, 852, 110, 30, LATTE)
    p.oval(268, 852, 96, 24, (210, 158, 106))
    # Heart: two lobes and a point.
    p.disc(240, 844, 21, FOAM)
    p.disc(296, 844, 21, FOAM)
    p.poly([(222, 850), (314, 850), (268, 884)], FOAM)
    p.curve([(378, 876), (428, 896), (372, 926)], 17, CAP)
    for sx in (222, 268, 314):
        pts = [(sx + 16 * math.sin(i / 3.2), 812 - i * 13) for i in range(7)]
        p.curve(pts, 8, (226, 238, 238))
    # Scattered coffee beans and a spoon.
    for bx, by in ((452, 936), (500, 962), (822, 930), (872, 958), (760, 966)):
        p.oval(bx, by, 21, 14, BEAN)
        p.stroke(bx - 14, by, bx + 14, by, 5, WOOD_DARK)
    p.stroke(430, 884, 520, 912, 9, STEEL)
    p.oval(542, 916, 30, 13, STEEL)


def main():
    p = Painter(SIZE, TEAL)
    cafe(p)
    shiba(p)
    counter_and_latte(p)

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as handle:
        handle.write(p.png_bytes())
    os.chmod(path, 0o644)
    print(f"Wrote {path} ({SIZE}x{SIZE})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
