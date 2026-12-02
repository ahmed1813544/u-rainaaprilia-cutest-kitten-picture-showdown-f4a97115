"""Cutest Kitten Picture Showdown — entry program.

Draws one endearing kitten picture in pure Python (stdlib only) and writes
it to $MAKEFUN_OUTPUT_DIR/entry.png (default /output/entry.png).

Scene: a tiny cream kitten with huge amber eyes peeking out of a woven
basket in warm morning light, one paw on a red ball of yarn, a butterfly
and little hearts floating nearby. Everything is drawn in code with a
small anti-aliased vector rasteriser (ellipses, triangles, capsules,
rounded rectangles); the output is fully deterministic.
"""

import math
import os
import struct
import zlib

W = 768
H = 768

# ---------------------------------------------------------------- canvas

# Packed 0xRRGGBB ints, row-major.
canvas = [[0xFFE9C9] * W for _ in range(H)]


def _clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


def _blend(x, y, rgb, cov):
    """Composite rgb over canvas[x, y] with coverage cov in [0, 1]."""
    if cov <= 0.0 or x < 0 or x >= W or y < 0 or y >= H:
        return
    if cov >= 1.0:
        canvas[y][x] = rgb
        return
    dst = canvas[y][x]
    dr = (dst >> 16) & 255
    dg = (dst >> 8) & 255
    db = dst & 255
    sr = (rgb >> 16) & 255
    sg = (rgb >> 8) & 255
    sb = rgb & 255
    r = int(sr * cov + dr * (1.0 - cov) + 0.5)
    g = int(sg * cov + dg * (1.0 - cov) + 0.5)
    b = int(sb * cov + db * (1.0 - cov) + 0.5)
    canvas[y][x] = (r << 16) | (g << 8) | b


def _cov_from_dist(d, aa=1.4):
    """Anti-aliased coverage from a signed distance (negative = inside)."""
    if d <= -aa:
        return 1.0
    if d >= aa:
        return 0.0
    return 0.5 - d / (2.0 * aa)


# ---------------------------------------------------------------- shapes

def ellipse(cx, cy, rx, ry, rgb, alpha=1.0, half=None):
    x0 = max(0, int(cx - rx - 3))
    x1 = min(W - 1, int(cx + rx + 3))
    y0 = max(0, int(cy - ry - 3))
    y1 = min(H - 1, int(cy + ry + 3))
    if half == "bottom":
        y0 = max(y0, int(cy))
    elif half == "top":
        y1 = min(y1, int(cy))
    m = min(rx, ry)
    for y in range(y0, y1 + 1):
        ny = (y - cy) / ry
        for x in range(x0, x1 + 1):
            nx = (x - cx) / rx
            d = (math.sqrt(nx * nx + ny * ny) - 1.0) * m
            cov = _cov_from_dist(d)
            if cov:
                _blend(x, y, rgb, cov * alpha)


def circle(cx, cy, r, rgb, alpha=1.0):
    ellipse(cx, cy, r, r, rgb, alpha)


def rrect(x0, y0, x1, y1, rad, rgb, alpha=1.0):
    cx = (x0 + x1) * 0.5
    cy = (y0 + y1) * 0.5
    hx = (x1 - x0) * 0.5 - rad
    hy = (y1 - y0) * 0.5 - rad
    bx0 = max(0, int(x0 - 3))
    bx1 = min(W - 1, int(x1 + 3))
    by0 = max(0, int(y0 - 3))
    by1 = min(H - 1, int(y1 + 3))
    for y in range(by0, by1 + 1):
        for x in range(bx0, bx1 + 1):
            qx = abs(x - cx) - hx
            qy = abs(y - cy) - hy
            ox = qx if qx > 0 else 0.0
            oy = qy if qy > 0 else 0.0
            d = math.sqrt(ox * ox + oy * oy) + min(max(qx, qy), 0.0) - rad
            cov = _cov_from_dist(d)
            if cov:
                _blend(x, y, rgb, cov * alpha)


def _seg_dist(px, py, x1, y1, x2, y2):
    dx = x2 - x1
    dy = y2 - y1
    ln2 = dx * dx + dy * dy
    if ln2 == 0:
        return math.hypot(px - x1, py - y1)
    t = ((px - x1) * dx + (py - y1) * dy) / ln2
    t = 0.0 if t < 0.0 else 1.0 if t > 1.0 else t
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


def capsule(x1, y1, x2, y2, w, rgb, alpha=1.0):
    hw = w * 0.5
    x0 = max(0, int(min(x1, x2) - hw - 3))
    x1b = min(W - 1, int(max(x1, x2) + hw + 3))
    y0 = max(0, int(min(y1, y2) - hw - 3))
    y1b = min(H - 1, int(max(y1, y2) + hw + 3))
    for y in range(y0, y1b + 1):
        for x in range(x0, x1b + 1):
            d = _seg_dist(x, y, x1, y1, x2, y2) - hw
            cov = _cov_from_dist(d)
            if cov:
                _blend(x, y, rgb, cov * alpha)


def triangle(p1, p2, p3, rgb, alpha=1.0):
    xs = [p1[0], p2[0], p3[0]]
    ys = [p1[1], p2[1], p3[1]]
    x0 = max(0, int(min(xs) - 3))
    x1 = min(W - 1, int(max(xs) + 3))
    y0 = max(0, int(min(ys) - 3))
    y1 = min(H - 1, int(max(ys) + 3))

    def edge(ax, ay, bx, by, px, py):
        return (px - ax) * (by - ay) - (py - ay) * (bx - ax)

    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            d1 = edge(p1[0], p1[1], p2[0], p2[1], x, y)
            d2 = edge(p2[0], p2[1], p3[0], p3[1], x, y)
            d3 = edge(p3[0], p3[1], p1[0], p1[1], x, y)
            inside = (d1 >= 0 and d2 >= 0 and d3 >= 0) or (
                d1 <= 0 and d2 <= 0 and d3 <= 0
            )
            dd = min(
                _seg_dist(x, y, p1[0], p1[1], p2[0], p2[1]),
                _seg_dist(x, y, p2[0], p2[1], p3[0], p3[1]),
                _seg_dist(x, y, p3[0], p3[1], p1[0], p1[1]),
            )
            d = -dd if inside else dd
            cov = _cov_from_dist(d)
            if cov:
                _blend(x, y, rgb, cov * alpha)


def heart(cx, cy, s, rgb, alpha=1.0):
    """A small heart: two circles plus a downward triangle."""
    circle(cx - 0.45 * s, cy - 0.25 * s, 0.55 * s, rgb, alpha)
    circle(cx + 0.45 * s, cy - 0.25 * s, 0.55 * s, rgb, alpha)
    triangle(
        (cx - 0.95 * s, cy - 0.15 * s),
        (cx + 0.95 * s, cy - 0.15 * s),
        (cx, cy + 0.95 * s),
        rgb,
        alpha,
    )


def polyline(points, w, rgb, alpha=1.0):
    for i in range(len(points) - 1):
        capsule(
            points[i][0], points[i][1],
            points[i + 1][0], points[i + 1][1],
            w, rgb, alpha,
        )


# ---------------------------------------------------------------- palette

CREAM = 0xFFE8C2      # kitten fur
CREAM_LIGHT = 0xFFF6E3
GINGER = 0xE8963C      # stripes / ears
GINGER_DARK = 0xC97A28
PINK = 0xF27D8A        # nose / inner ear
BLUSH = 0xFFB3A0
AMBER = 0xD97E1F       # iris
PUPIL = 0x2B1A12
BASKET = 0xC98A4B
BASKET_DARK = 0xA96F35
BASKET_LIGHT = 0xDCA468
YARN = 0xE4574B
DARK = 0x7A5230        # whiskers / mouth
WHITE = 0xFFFDF6


def draw():
    # ---- background: warm vertical gradient -------------------------
    top = (255, 233, 201)
    mid = (255, 216, 164)
    bot = (247, 196, 133)
    for y in range(H):
        if y < 420:
            t = y / 420.0
            r = int(top[0] + (mid[0] - top[0]) * t + 0.5)
            g = int(top[1] + (mid[1] - top[1]) * t + 0.5)
            b = int(top[2] + (mid[2] - top[2]) * t + 0.5)
        else:
            t = (y - 420) / (H - 420.0)
            r = int(mid[0] + (bot[0] - mid[0]) * t + 0.5)
            g = int(mid[1] + (bot[1] - mid[1]) * t + 0.5)
            b = int(bot[2] + (mid[2] - bot[2]) * t + 0.5)
        row = canvas[y]
        px = (r << 16) | (g << 8) | b
        for x in range(W):
            row[x] = px

    # ---- soft morning sun glow, top left -----------------------------
    for y in range(0, 420):
        for x in range(0, 420):
            d = math.hypot(x - 150, y - 110)
            if d < 300:
                a = (1.0 - d / 300.0) ** 2 * 0.55
                _blend(x, y, 0xFFF8DC, a)

    # ---- rug on the floor --------------------------------------------
    ellipse(384, 705, 330, 78, 0xF2C184)
    ellipse(384, 705, 285, 60, 0xEFB26F)
    ellipse(384, 705, 235, 44, 0xF6CD96)

    # ---- basket back + rim + dark opening ------------------------------
    rrect(150, 560, 618, 712, 58, BASKET)
    # weave: horizontal bands
    for yy in (592, 626, 660, 690):
        capsule(162, yy, 606, yy, 7, BASKET_DARK, 0.55)
    # weave: vertical strands
    for xx in range(190, 600, 52):
        capsule(xx, 566, xx, 706, 7, BASKET_LIGHT, 0.45)
    # rim ring and the dark opening the kitten sits in
    ellipse(384, 566, 238, 46, BASKET_LIGHT)
    ellipse(384, 564, 214, 34, 0x8A5A2B)

    # ---- kitten body (sitting in the basket) --------------------------
    ellipse(384, 585, 132, 108, CREAM)
    ellipse(384, 540, 74, 44, CREAM_LIGHT)  # chest patch
    # front lip of the basket, overlapping the body's lower edge
    ellipse(384, 566, 238, 46, BASKET, half="bottom")
    capsule(170, 596, 598, 596, 6, BASKET_DARK, 0.5)
    # basket front panel again, so the body cannot spill over it
    rrect(150, 612, 618, 712, 58, BASKET)
    for yy in (626, 660, 690):
        capsule(162, yy, 606, yy, 7, BASKET_DARK, 0.55)
    for xx in range(190, 600, 52):
        capsule(xx, 618, xx, 706, 7, BASKET_LIGHT, 0.45)

    # ---- ears ----------------------------------------------------------
    triangle((246, 252), (296, 96), (372, 214), GINGER)
    triangle((522, 252), (472, 96), (396, 214), GINGER)
    triangle((272, 226), (302, 138), (348, 206), PINK)
    triangle((496, 226), (466, 138), (420, 206), PINK)

    # ---- head ----------------------------------------------------------
    ellipse(384, 368, 186, 162, CREAM)
    # forehead stripes
    capsule(352, 232, 344, 262, 12, GINGER, 0.85)
    capsule(384, 224, 384, 258, 12, GINGER, 0.85)
    capsule(416, 232, 424, 262, 12, GINGER, 0.85)
    # cheek fur tufts
    triangle((212, 420), (240, 396), (232, 448), CREAM)
    triangle((556, 420), (528, 396), (536, 448), CREAM)

    # ---- eyes: huge, amber, glossy --------------------------------------
    for ecx in (312, 456):
        ellipse(ecx, 352, 42, 56, WHITE)
        ellipse(ecx, 356, 31, 44, AMBER)
        ellipse(ecx, 360, 15, 28, PUPIL)
        circle(ecx - 11, 334, 10, WHITE)
        circle(ecx + 10, 376, 5, WHITE)

    # ---- blush -----------------------------------------------------------
    ellipse(252, 436, 28, 15, BLUSH, 0.6)
    ellipse(516, 436, 28, 15, BLUSH, 0.6)

    # ---- nose and mouth --------------------------------------------------
    triangle((370, 414), (398, 414), (384, 432), PINK)
    capsule(384, 432, 362, 448, 5, DARK, 0.9)
    capsule(384, 432, 406, 448, 5, DARK, 0.9)

    # ---- whiskers ---------------------------------------------------------
    for (x1, y1, x2, y2) in (
        (268, 428, 168, 408), (268, 442, 172, 442), (268, 456, 180, 476),
        (500, 428, 600, 408), (500, 442, 596, 442), (500, 456, 588, 476),
    ):
        capsule(x1, y1, x2, y2, 3, DARK, 0.75)

    # ---- paws resting on the basket rim ------------------------------------
    ellipse(296, 578, 42, 26, CREAM_LIGHT)
    ellipse(472, 578, 42, 26, CREAM_LIGHT)
    capsule(286, 566, 286, 588, 4, GINGER_DARK, 0.6)
    capsule(306, 566, 306, 588, 4, GINGER_DARK, 0.6)
    capsule(462, 566, 462, 588, 4, GINGER_DARK, 0.6)
    capsule(482, 566, 482, 588, 4, GINGER_DARK, 0.6)

    # ---- red yarn ball + loose string to the right paw ----------------------
    polyline(
        [(472, 578), (520, 610), (560, 640), (596, 652)],
        5, YARN, 0.9,
    )
    circle(628, 664, 44, YARN)
    capsule(596, 636, 660, 692, 6, 0xC73E33, 0.8)
    capsule(592, 690, 664, 640, 6, 0xC73E33, 0.8)
    capsule(588, 664, 668, 664, 6, 0xF27A6E, 0.8)

    # ---- butterfly, top right ----------------------------------------------
    ellipse(604, 154, 26, 32, 0xFF9E4F)
    ellipse(656, 154, 26, 32, 0xFF9E4F)
    ellipse(610, 196, 18, 22, 0xFFB877)
    ellipse(650, 196, 18, 22, 0xFFB877)
    circle(604, 150, 8, 0xFFF3D6)
    circle(656, 150, 8, 0xFFF3D6)
    capsule(630, 152, 630, 202, 7, 0x5A3A28)
    capsule(627, 152, 616, 134, 3, 0x5A3A28)
    capsule(633, 152, 644, 134, 3, 0x5A3A28)

    # ---- little floating hearts ----------------------------------------------
    heart(138, 300, 20, 0xFF9FB0, 0.9)
    heart(648, 330, 15, 0xFF9FB0, 0.9)
    heart(120, 470, 13, 0xFFB3C0, 0.85)


# ---------------------------------------------------------------- PNG out

def _chunk(tag, data):
    out = struct.pack(">I", len(data)) + tag + data
    out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    return out


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)  # filter: none
        row = canvas[y]
        for px in row:
            raw.append((px >> 16) & 255)
            raw.append((px >> 8) & 255)
            raw.append(px & 255)
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    draw()
    write_png(os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
