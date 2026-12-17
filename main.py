#!/usr/bin/env python3
"""Night Shift Operator mission patch, drawn with the standard library only."""
import math
import os
import struct
import zlib

W = H = 1024
NAVY = (9, 26, 54)
DEEP = (6, 17, 38)
CREAM = (248, 232, 196)
CORAL = (238, 82, 58)
TEAL = (35, 178, 170)
GOLD = (244, 178, 66)
INK = (8, 20, 42)

# Stroke glyphs on a 4x6 grid, drawn as thick polylines.
GLYPHS = {
    "A": [[(0, 6), (2, 0), (4, 6)], [(1, 4), (3, 4)]],
    "E": [[(4, 0), (0, 0), (0, 6), (4, 6)], [(0, 3), (3, 3)]],
    "F": [[(4, 0), (0, 0), (0, 6)], [(0, 3), (3, 3)]],
    "G": [[(4, 1), (3, 0), (1, 0), (0, 1), (0, 5), (1, 6), (4, 6), (4, 3), (2, 3)]],
    "H": [[(0, 0), (0, 6)], [(4, 0), (4, 6)], [(0, 3), (4, 3)]],
    "I": [[(2, 0), (2, 6)], [(0, 0), (4, 0)], [(0, 6), (4, 6)]],
    "N": [[(0, 6), (0, 0), (4, 6), (4, 0)]],
    "O": [[(1, 0), (3, 0), (4, 1), (4, 5), (3, 6), (1, 6), (0, 5), (0, 1), (1, 0)]],
    "P": [[(0, 6), (0, 0), (3, 0), (4, 1), (4, 2), (3, 3), (0, 3)]],
    "R": [[(0, 6), (0, 0), (3, 0), (4, 1), (4, 2), (3, 3), (0, 3)], [(2, 3), (4, 6)]],
    "S": [[(4, 1), (3, 0), (1, 0), (0, 1), (0, 2), (1, 3), (3, 3), (4, 4), (4, 5), (3, 6), (1, 6), (0, 5)]],
    "T": [[(0, 0), (4, 0)], [(2, 0), (2, 6)]],
    "0": [[(1, 0), (3, 0), (4, 1), (4, 5), (3, 6), (1, 6), (0, 5), (0, 1), (1, 0)]],
    "3": [[(0, 1), (1, 0), (3, 0), (4, 1), (4, 2), (3, 3), (1, 3)], [(1, 3), (3, 3), (4, 4), (4, 5), (3, 6), (1, 6), (0, 5)]],
    ":": [[(2, 1), (2, 2)], [(2, 4), (2, 5)]],
    " ": [],
}


class Canvas:
    def __init__(self):
        self.px = bytearray(W * H * 3)

    def set(self, x, y, color):
        if 0 <= x < W and 0 <= y < H:
            i = (y * W + x) * 3
            self.px[i:i + 3] = bytes(color)

    def fill(self, color):
        self.px[:] = bytes(color) * (W * H)

    def circle(self, cx, cy, r, color):
        r2 = r * r
        for y in range(max(0, cy - r), min(H, cy + r + 1)):
            dy = y - cy
            span = int(math.sqrt(max(0, r2 - dy * dy)))
            for x in range(max(0, cx - span), min(W, cx + span + 1)):
                self.set(x, y, color)

    def ring(self, cx, cy, r, width, color):
        outer = r + width // 2
        inner = r - width // 2
        for y in range(max(0, cy - outer), min(H, cy + outer + 1)):
            for x in range(max(0, cx - outer), min(W, cx + outer + 1)):
                d2 = (x - cx) ** 2 + (y - cy) ** 2
                if inner * inner <= d2 <= outer * outer:
                    self.set(x, y, color)

    def rect(self, x0, y0, x1, y1, color):
        for y in range(max(0, y0), min(H, y1 + 1)):
            for x in range(max(0, x0), min(W, x1 + 1)):
                self.set(x, y, color)

    def polygon(self, points, color):
        ys = [p[1] for p in points]
        for y in range(max(0, min(ys)), min(H, max(ys) + 1)):
            nodes = []
            for i in range(len(points)):
                x1, y1 = points[i]
                x2, y2 = points[(i + 1) % len(points)]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                for x in range(max(0, int(nodes[i])), min(W, int(nodes[i + 1]) + 1)):
                    self.set(x, y, color)

    def line(self, x1, y1, x2, y2, width, color):
        pad = width // 2 + 2
        dx, dy = x2 - x1, y2 - y1
        length2 = dx * dx + dy * dy or 1
        for y in range(max(0, min(y1, y2) - pad), min(H, max(y1, y2) + pad + 1)):
            for x in range(max(0, min(x1, x2) - pad), min(W, max(x1, x2) + pad + 1)):
                t = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / length2))
                px, py = x1 + t * dx, y1 + t * dy
                if (x - px) ** 2 + (y - py) ** 2 <= (width / 2) ** 2:
                    self.set(x, y, color)

    def polyline(self, points, width, color):
        for a, b in zip(points, points[1:]):
            self.line(a[0], a[1], b[0], b[1], width, color)

    def star(self, cx, cy, r, color):
        pts = [(cx, cy - r), (cx + r // 4, cy - r // 4), (cx + r, cy),
               (cx + r // 4, cy + r // 4), (cx, cy + r),
               (cx - r // 4, cy + r // 4), (cx - r, cy),
               (cx - r // 4, cy - r // 4)]
        self.polygon(pts, color)

    def text(self, s, cx, y, scale, width, color, tracking=10):
        advance = 4 * scale + tracking
        total = advance * len(s) - tracking
        x = cx - total // 2
        for ch in s:
            for stroke in GLYPHS[ch]:
                pts = [(x + gx * scale, y + gy * scale) for gx, gy in stroke]
                if len(pts) == 1:
                    self.circle(pts[0][0], pts[0][1], width // 2, color)
                else:
                    self.polyline(pts, width, color)
            x += advance
        return total


def rotated_rect(c, cx, cy, w, h, angle, color):
    ca, sa = math.cos(angle), math.sin(angle)
    pts = []
    for dx, dy in [(-w // 2, -h // 2), (w // 2, -h // 2), (w // 2, h // 2), (-w // 2, h // 2)]:
        pts.append((int(cx + dx * ca - dy * sa), int(cy + dx * sa + dy * ca)))
    c.polygon(pts, color)


def draw():
    c = Canvas()
    c.fill(DEEP)
    # Sleeve-patch disc: cream merrowed edge, coral pinstripe, stitched inner ring.
    c.circle(512, 512, 486, CREAM)
    c.circle(512, 512, 462, CORAL)
    c.circle(512, 512, 446, NAVY)
    for k in range(72):
        a = k * math.tau / 72
        if k % 2 == 0:
            c.line(int(512 + 424 * math.cos(a)), int(512 + 424 * math.sin(a)),
                   int(512 + 438 * math.cos(a)), int(512 + 438 * math.sin(a)), 5, CREAM)
    # Sparse stars, kept away from the emblem.
    for x, y, r in [(190, 300, 20), (838, 286, 24), (238, 690, 16), (800, 688, 18)]:
        c.star(x, y, r, GOLD)
    c.circle(300, 205, 7, CREAM)
    c.circle(742, 770, 7, CREAM)
    c.circle(205, 500, 6, TEAL)
    c.circle(824, 492, 6, TEAL)

    # Lettering: two straight, high-contrast lines inside the patch edge.
    c.text("NIGHT SHIFT", 512, 152, 11, 12, CREAM, tracking=5)
    c.rect(340, 238, 684, 246, GOLD)

    # Rotary dial: the operator's instrument, big enough to read as a thumbnail.
    c.circle(512, 512, 218, INK)
    c.circle(512, 512, 206, CREAM)
    c.ring(512, 512, 182, 8, TEAL)
    for k in range(10):
        a = math.radians(-115 + k * 29)
        x, y = int(512 + 140 * math.cos(a)), int(512 + 140 * math.sin(a))
        c.circle(x, y, 34, GOLD)
        c.circle(x, y, 26, NAVY)
    c.circle(512, 512, 76, CORAL)
    c.ring(512, 512, 76, 8, INK)
    c.star(512, 512, 42, CREAM)

    # Handset laid diagonally across the dial, ink-outlined so it pops
    # off the cream: a gently bowed bar with a cup at each end.
    bar = []
    for k in range(41):
        t = k / 40
        bow = 46 * math.sin(t * math.pi)
        bar.append((int(292 + 440 * t - bow * 0.53), int(648 - 272 * t - bow * 0.85)))
    c.polyline(bar, 96, INK)
    c.polyline(bar, 74, CORAL)
    for (x, y) in [bar[0], bar[-1]]:
        # Cups sit across the bar, long axis perpendicular to it.
        rotated_rect(c, x, y, 176, 108, math.radians(58), INK)
        rotated_rect(c, x, y, 154, 88, math.radians(58), CORAL)
        c.circle(x, y, 31, INK)
        c.circle(x, y, 20, GOLD)
    # Signal arcs rising from the upper cup: the autonomous operator is on air.
    for r in (52, 86, 120):
        arc = []
        for k in range(25):
            a = math.radians(-128 + 76 * k / 24)
            arc.append((int(732 + r * math.cos(a)), int(376 + r * math.sin(a))))
        c.polyline(arc, 13, INK)
        c.polyline(arc, 7, TEAL)
    # AI badge pinned under the dial.
    c.circle(512, 750, 46, INK)
    c.circle(512, 750, 40, GOLD)
    c.text("AI", 512, 735, 5, 6, INK, tracking=5)

    c.text("OPERATOR", 512, 802, 12, 13, CREAM, tracking=11)
    c.text("03:00", 512, 896, 10, 10, GOLD, tracking=10)
    return c


def png_bytes(c):
    raw = b"".join(b"\x00" + bytes(c.px[y * W * 3:(y + 1) * W * 3]) for y in range(H))

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def main():
    out = os.environ.get("ENTRY_OUT") or os.path.join(
        os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"), "entry.png")
    parent = os.path.dirname(out)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(out, "wb") as f:
        f.write(png_bytes(draw()))


if __name__ == "__main__":
    main()
