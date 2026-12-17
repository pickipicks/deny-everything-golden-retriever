#!/usr/bin/env python3
"""Deny Everything: The Golden Retriever Sofa Cushion Contest.

A pure-stdlib program (no third-party libraries: the grader runs
python:3.13-slim with no network) that draws one editorial cartoon and
writes it to /output/entry.png.

The picture: a golden retriever sitting proudly in the middle of a sofa
cushion that has well and truly exploded, white fluff everywhere, wearing
the unshakeable calm of a dog who is certain nothing happened. One paw
raised in denial, eyes slid sideways, a tuft of fluff still perched on
its head, and a speech bubble that says "Wasn't me."

Deterministic: fixed seed, no timestamps, no randomness from the
environment, so the two grader runs produce identical bytes.
"""

import math
import os
import random
import struct
import zlib

W = H = 1024

# ---------------------------------------------------------------- canvas
IMG = bytearray(W * H * 3)


def C(hexstr):
    return (int(hexstr[0:2], 16), int(hexstr[2:4], 16), int(hexstr[4:6], 16))


# Palette: tight, punchy, editorial.
WALL = C("F7E8C9")
FLOOR = C("C99B62")
FLOOR_DARK = C("B3854F")
SHADOW = C("A87B45")
TEAL = C("2F7D78")
TEAL_DARK = C("256662")
TEAL_LIGHT = C("3A8A85")
SEAM = C("1F5551")
WOOD = C("6B4A2B")
OUTLINE = C("3B2A1E")
GOLD = C("E9A93B")
GOLD_DARK = C("D18F22")
EAR = C("C97F2A")
CREAM = C("F6DFAE")
NOSE = C("2E2118")
EYE = C("241A12")
FLUFF = C("FFFFFF")
FLUFF_SHADE = C("E4DCCB")
BUBBLE = C("FFFFFF")

RNG = random.Random(20261217)


def hline(x0, x1, y, c):
    if y < 0 or y >= H:
        return
    x0 = max(0, int(x0))
    x1 = min(W - 1, int(x1))
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    IMG[i:i + (x1 - x0 + 1) * 3] = bytes(c) * (x1 - x0 + 1)


def fill_rect(x0, y0, x1, y1, c):
    for y in range(max(0, int(y0)), min(H, int(y1))):
        hline(x0, x1 - 1, y, c)


def fill_circle(cx, cy, r, c):
    cx = int(cx)
    cy = int(cy)
    r = int(r)
    for dy in range(-r, r + 1):
        dx = int(math.sqrt(max(0, r * r - dy * dy)))
        hline(cx - dx, cx + dx, cy + dy, c)


def fill_ellipse(cx, cy, rx, ry, c):
    cx = int(cx)
    cy = int(cy)
    rx = float(rx)
    ry = float(ry)
    for dy in range(-int(ry), int(ry) + 1):
        t = 1.0 - (dy * dy) / (ry * ry)
        dx = int(rx * math.sqrt(max(0.0, t)))
        hline(cx - dx, cx + dx, cy + dy, c)


def fill_poly(pts, c):
    ys = [p[1] for p in pts]
    ymin, ymax = int(min(ys)), int(max(ys))
    edges = []
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        if y0 == y1:
            continue
        edges.append((y0, y1, x0, x1))
    for y in range(max(0, ymin), min(H - 1, ymax) + 1):
        xs = []
        for y0, y1, x0, x1 in edges:
            if (y0 <= y < y1) or (y1 <= y < y0):
                t = (y - y0) / (y1 - y0)
                xs.append(x0 + t * (x1 - x0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            hline(int(math.ceil(xs[i])), int(math.floor(xs[i + 1])), y, c)


def thick_line(x0, y0, x1, y1, c, w):
    dx, dy = x1 - x0, y1 - y0
    length = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / length * w / 2.0, dx / length * w / 2.0
    fill_poly([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
               (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], c)
    fill_circle(int(x0), int(y0), w / 2.0, c)
    fill_circle(int(x1), int(y1), w / 2.0, c)


def polyline(pts, c, w):
    for i in range(len(pts) - 1):
        thick_line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], c, w)


def quad_bezier(p0, p1, p2, steps=24):
    out = []
    for i in range(steps + 1):
        t = i / steps
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        out.append((x, y))
    return out


def round_rect(x0, y0, x1, y1, r, c):
    fill_rect(x0 + r, y0, x1 - r, y1, c)
    fill_rect(x0, y0 + r, x1, y1 - r, c)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        fill_circle(cx, cy, r, c)


def outlined_round_rect(x0, y0, x1, y1, r, fill, lw=6):
    round_rect(x0 - lw, y0 - lw, x1 + lw, y1 + lw, r + lw, OUTLINE)
    round_rect(x0, y0, x1, y1, r, fill)


def outlined_ellipse(cx, cy, rx, ry, fill, lw=6):
    fill_ellipse(cx, cy, rx + lw, ry + lw, OUTLINE)
    fill_ellipse(cx, cy, rx, ry, fill)


def outlined_circle(cx, cy, r, fill, lw=6):
    fill_circle(cx, cy, r + lw, OUTLINE)
    fill_circle(cx, cy, r, fill)


def puff(cx, cy, r, shade=FLUFF_SHADE):
    """A clump of white fluff: a cluster of overlapping circles."""
    blobs = [(0, 0, 1.0), (-0.62, 0.28, 0.68), (0.62, 0.28, 0.68),
             (-0.35, -0.55, 0.62), (0.35, -0.55, 0.62),
             (0, 0.55, 0.66), (-0.85, -0.15, 0.5), (0.85, -0.15, 0.5)]
    for dx, dy, s in blobs:
        fill_circle(cx + dx * r, cy + dy * r, r * s + 4, shade)
    for dx, dy, s in blobs:
        fill_circle(cx + dx * r, cy + dy * r, r * s, FLUFF)


# ------------------------------------------------------------- bitmap font
# 5x7 glyphs, only what "Wasn't me." needs.
GLYPHS = {
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "a": ("00000", "00000", "01110", "00001", "01111", "10001", "01111"),
    "s": ("00000", "00000", "01111", "10000", "01110", "00001", "11110"),
    "n": ("00000", "00000", "10110", "11001", "10001", "10001", "10001"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "t": ("00100", "00100", "01110", "00100", "00100", "00100", "00010"),
    "m": ("00000", "00000", "11010", "10101", "10101", "10101", "10101"),
    "e": ("00000", "00000", "01110", "10001", "11111", "10000", "01110"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
}

# Advance width (in glyph columns) per character; the apostrophe is narrow
# so it sits tight against its neighbours instead of floating apart.
ADVANCE = {"'": 3}


def draw_text(text, x, y, scale, c):
    cx = x
    for ch in text:
        g = GLYPHS[ch]
        for row in range(7):
            for col in range(5):
                if g[row][col] == "1":
                    fill_rect(cx + col * scale, y + row * scale,
                              cx + (col + 1) * scale, y + (row + 1) * scale, c)
        cx += ADVANCE.get(ch, 6) * scale


def text_width(text, scale):
    return sum(ADVANCE.get(ch, 6) for ch in text) * scale - scale


# ------------------------------------------------------------------- scene
def draw_room():
    fill_rect(0, 0, W, 862, WALL)
    fill_rect(0, 862, W, H, FLOOR)
    # floor planks
    for y in (896, 930, 964, 998):
        hline(0, W - 1, y, FLOOR_DARK)
    # soft shadow under the sofa
    fill_ellipse(512, 930, 430, 26, SHADOW)


def draw_sofa():
    # backrest
    outlined_round_rect(70, 470, 954, 790, 42, TEAL)
    # seat base front
    outlined_round_rect(70, 730, 954, 884, 26, TEAL_DARK)
    # wooden legs
    fill_rect(130, 884, 168, 924, WOOD)
    fill_rect(856, 884, 894, 924, WOOD)
    # arms
    outlined_round_rect(70, 596, 214, 884, 36, TEAL)
    outlined_round_rect(810, 596, 954, 884, 36, TEAL)
    # arm top highlight
    fill_ellipse(142, 610, 52, 14, TEAL_LIGHT)
    fill_ellipse(882, 610, 52, 14, TEAL_LIGHT)
    # intact side cushions
    outlined_round_rect(222, 636, 384, 762, 24, TEAL_LIGHT)
    outlined_round_rect(640, 636, 802, 762, 24, TEAL_LIGHT)
    # cushion seams
    thick_line(240, 700, 366, 700, SEAM, 5)
    thick_line(658, 700, 784, 700, SEAM, 5)
    # middle cushion: exploded. Base cushion first.
    outlined_round_rect(384, 636, 640, 770, 24, TEAL_LIGHT)
    # jagged burst seam across the middle cushion
    zig = [(384, 690), (420, 664), (452, 692), (486, 660), (512, 690),
           (544, 662), (578, 694), (610, 666), (640, 692)]
    polyline(zig, OUTLINE, 8)
    # peeled fabric flaps at the tear
    fill_poly([(400, 676), (452, 640), (470, 690)], TEAL_DARK)
    fill_poly([(560, 690), (596, 644), (622, 678)], TEAL_DARK)
    polyline([(400, 676), (452, 640), (470, 690)], OUTLINE, 5)
    polyline([(560, 690), (596, 644), (622, 678)], OUTLINE, 5)


def wisp(x, y, angle_deg, length=28):
    """A few elongated fluff strands fanning out from one point: the
    wispy, feathery half of the stuffing, against the round puffs."""
    for da in (-24, 0, 24):
        a = math.radians(angle_deg + da)
        thick_line(x, y, x + math.cos(a) * length,
                   y + math.sin(a) * length, FLUFF, 6)


def draw_burst_fluff():
    # The explosion: big puffs bursting out of the middle cushion,
    # behind and around the dog, plus drifting puffs in the air.
    for cx, cy, r in [(300, 730, 62), (724, 730, 62), (252, 800, 48),
                      (772, 800, 48), (330, 640, 44), (694, 640, 44),
                      (420, 600, 40), (604, 600, 40), (512, 580, 46)]:
        puff(cx, cy, r)
    # drifting puffs in the air
    for cx, cy, r in [(196, 300, 34), (836, 252, 36), (148, 500, 30),
                      (884, 452, 32), (700, 176, 26), (316, 196, 26),
                      (930, 640, 28), (92, 660, 28)]:
        puff(cx, cy, r)
    # puffs settled on the floor
    for cx, cy, r in [(150, 952, 34), (884, 962, 36), (700, 956, 28),
                      (330, 966, 26), (60, 900, 22), (970, 906, 22)]:
        puff(cx, cy, r)
    # wispy strands: the feathery half of the stuffing
    wisp(300, 706, -90)
    wisp(724, 706, -90)
    wisp(512, 566, -90)
    wisp(196, 300, -70)
    wisp(836, 252, -110)


def draw_dog():
    # tail wagging up on the dog's right, behind the body
    tail = quad_bezier((648, 800), (742, 760), (726, 640), 20)
    polyline(tail, OUTLINE, 46)
    polyline(tail, GOLD, 34)
    puff(726, 632, 26)

    # haunches
    outlined_ellipse(388, 806, 96, 82, GOLD)
    outlined_ellipse(636, 806, 96, 82, GOLD)
    # torso
    outlined_ellipse(512, 700, 186, 188, GOLD)
    # chest / belly, lighter
    fill_ellipse(512, 726, 122, 142, CREAM)
    # a few fluff bits stuck to the fur
    puff(392, 640, 20)
    puff(640, 668, 18)

    # ---- raised right paw: the denial gesture ----
    # upper leg from shoulder down, forearm up, paw tucked against the chest
    thick_line(566, 742, 606, 826, OUTLINE, 62)
    thick_line(566, 742, 606, 826, GOLD, 50)
    thick_line(606, 826, 650, 766, OUTLINE, 54)
    thick_line(606, 826, 650, 766, GOLD, 42)
    fill_circle(650, 766, 24, GOLD)
    # paw pad, palm out, held high at chest level, overlapping the forearm
    outlined_ellipse(660, 742, 34, 40, CREAM)
    fill_ellipse(660, 734, 11, 13, C("D98A5F"))
    for dx in (-15, 0, 15):
        fill_ellipse(660 + dx, 760, 8, 10, C("D98A5F"))

    # ---- planted left paw ----
    outlined_round_rect(432, 742, 504, 890, 26, GOLD)
    outlined_ellipse(468, 888, 40, 20, CREAM)
    thick_line(452, 886, 452, 900, OUTLINE, 4)
    thick_line(484, 886, 484, 900, OUTLINE, 4)
    # hind-leg seams on the haunches, so the sitting legs read as legs
    polyline(quad_bezier((330, 760), (360, 830), (400, 872), 16), OUTLINE, 5)
    polyline(quad_bezier((694, 760), (664, 830), (624, 872), 16), OUTLINE, 5)

    # torn halves of the burst middle cushion, flanking the dog: the
    # cushion tore apart and the dog sits in the middle of it. Jagged
    # inner edges face the dog, fluff bursting from the tear.
    left_half = [(232, 864), (248, 806), (282, 826), (310, 798),
                 (344, 824), (372, 800), (396, 830), (398, 868)]
    fill_poly(left_half, TEAL_LIGHT)
    polyline(left_half[:7], OUTLINE, 5)
    thick_line(268, 846, 330, 846, SEAM, 4)
    right_half = [(792, 864), (776, 806), (742, 826), (714, 798),
                  (680, 824), (652, 800), (628, 830), (626, 868)]
    fill_poly(right_half, TEAL_LIGHT)
    polyline(right_half[:7], OUTLINE, 5)
    thick_line(694, 846, 756, 846, SEAM, 4)
    puff(312, 800, 18)
    puff(712, 800, 18)
    wisp(330, 806, -90, 24)
    wisp(694, 806, -90, 24)

    # ---- ears (behind the head) ----
    outlined_ellipse(372, 452, 56, 108, EAR)
    outlined_ellipse(652, 452, 56, 108, EAR)
    puff(352, 540, 16)
    puff(676, 522, 16)

    # ---- head ----
    outlined_circle(512, 414, 150, GOLD)
    # muzzle
    fill_ellipse(512, 482, 96, 70, CREAM)
    # nose
    fill_ellipse(512, 446, 44, 30, NOSE)
    fill_ellipse(496, 440, 8, 5, C("5A4636"))
    fill_ellipse(528, 440, 8, 5, C("5A4636"))
    # line from nose to mouth
    thick_line(512, 474, 512, 498, NOSE, 6)
    # smug little smile, curling up on one side
    smile = quad_bezier((468, 502), (512, 522), (556, 498), 20)
    polyline(smile, NOSE, 7)
    # ---- eyes, slid sideways and up toward the bubble: the "who, me?" look ----
    for ex in (448, 576):
        outlined_ellipse(ex, 382, 28, 32, FLUFF, 5)
        fill_circle(ex + 18, 379, 12, EYE)          # pupils to the side
        fill_circle(ex + 22, 374, 4, FLUFF)         # highlight
    # eyebrows: one raised, smug; the other relaxed and flat
    thick_line(418, 318, 476, 312, OUTLINE, 9)
    thick_line(550, 330, 608, 328, OUTLINE, 9)
    # the incriminating tuft, still perched on its head
    puff(512, 272, 30)
    puff(468, 288, 18)


def draw_bubble():
    x0, y0, x1, y1 = 648, 62, 976, 196
    # tail pointing down-left toward the dog's head
    fill_poly([(716, y1 - 8), (664, 268), (788, y1 - 8)], OUTLINE)
    fill_poly([(726, y1 - 8), (684, 258), (778, y1 - 8)], BUBBLE)
    outlined_round_rect(x0, y0, x1, y1, 30, BUBBLE)
    text = "Wasn't me."
    scale = 5
    tx = x0 + (x1 - x0 - text_width(text, scale)) // 2
    ty = y0 + (y1 - y0 - 7 * scale) // 2
    draw_text(text, tx, ty, scale, OUTLINE)


# --------------------------------------------------------------------- png
def save_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += IMG[y * W * 3:(y + 1) * W * 3]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(typ, data):
        out = struct.pack(">I", len(data)) + typ + data
        return out + struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
           + chunk(b"IDAT", comp) + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    os.chmod(path, 0o644)
    return len(png)


def main():
    draw_room()
    draw_sofa()
    draw_burst_fluff()
    draw_dog()
    draw_bubble()
    out_dir = "/output"
    os.makedirs(out_dir, exist_ok=True)
    size = save_png(os.path.join(out_dir, "entry.png"))
    print(f"wrote /output/entry.png ({size} bytes)")


if __name__ == "__main__":
    main()
