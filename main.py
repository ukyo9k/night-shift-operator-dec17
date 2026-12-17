#!/usr/bin/env python3
"""Night Shift Operator - retro-futuristic mission patch.

Procedurally draws a circular sleeve patch (autonomous robot operator,
crescent moon, orbit ring, coffee mug, wrench) and writes /output/entry.png.
Pure Python standard library, no network, fully deterministic.
Rendered at 2x and box-downsampled for smooth edges.
"""
import math
import os
import struct
import zlib

SS = 2            # supersampling factor
W = H = 1024      # output size
CW, CH = W * SS, H * SS

# Palette (retro screen-print: navy / teal / amber / coral / cream)
INK    = (10, 16, 38)
NAVY   = (16, 34, 77)
NAVY_D = (9, 22, 52)
TEAL   = (13, 122, 134)
TEAL_L = (20, 184, 166)
CREAM  = (255, 243, 214)
PAPER  = (244, 233, 212)
AMBER  = (255, 183, 3)
CORAL  = (255, 107, 74)
SKY_T  = (19, 62, 112)
SKY_B  = (8, 26, 58)
GLOW   = (18, 88, 107)

buf = bytearray(bytes(PAPER) * (CW * CH))


def _span(y, x0, x1, col):
    if y < 0 or y >= CH:
        return
    x0 = max(0, int(x0)); x1 = min(CW - 1, int(x1))
    if x1 < x0:
        return
    i = (y * CW + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)


def rect(x0, y0, x1, y1, col):
    for y in range(int(y0 * SS), int(y1 * SS) + 1):
        _span(y, x0 * SS, x1 * SS, col)


def circle(cx, cy, r, col):
    cx, cy, r = cx * SS, cy * SS, r * SS
    for y in range(int(cy - r), int(cy + r) + 1):
        dy = y - cy
        d = r * r - dy * dy
        if d < 0:
            continue
        dx = math.sqrt(d)
        _span(y, cx - dx, cx + dx, col)


def ring(cx, cy, r_out, r_in, col):
    cx, cy = cx * SS, cy * SS
    ro, ri = r_out * SS, r_in * SS
    for y in range(int(cy - ro), int(cy + ro) + 1):
        dy = y - cy
        d = ro * ro - dy * dy
        if d < 0:
            continue
        dxo = math.sqrt(d)
        di = ri * ri - dy * dy
        if di <= 0:
            _span(y, cx - dxo, cx + dxo, col)
        else:
            dxi = math.sqrt(di)
            _span(y, cx - dxo, cx - dxi, col)
            _span(y, cx + dxi, cx + dxo, col)


def ellipse(cx, cy, rx, ry, col):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        d = 1.0 - t * t
        if d < 0:
            continue
        dx = rx * math.sqrt(d)
        _span(y, cx - dx, cx + dx, col)


def polygon(pts, col):
    pts = [(x * SS, y * SS) for x, y in pts]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        n = len(pts)
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(y, xs[i], xs[i + 1], col)


def line(x0, y0, x1, y1, w, col):
    """Thick line with round caps (stamped circles)."""
    dist = math.hypot(x1 - x0, y1 - y0)
    steps = max(1, int(dist * SS / 2))
    for i in range(steps + 1):
        t = i / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, w / 2, col)


def polyline(pts, w, col):
    for a, b in zip(pts, pts[1:]):
        line(a[0], a[1], b[0], b[1], w, col)


def arc(cx, cy, r, a0, a1, w, col):
    steps = max(2, int(abs(a1 - a0) * r * SS / 2))
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        circle(cx + r * math.cos(a), cy + r * math.sin(a), w / 2, col)


def rrect(x0, y0, x1, y1, r, col):
    rect(x0 + r, y0, x1 - r, y1, col)
    rect(x0, y0 + r, x1, y1 - r, col)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, col)


def crescent(cx, cy, r, cut_dx, cut_dy, cut_r, col):
    """Circle minus an offset circle, row-span subtraction."""
    for yy in range(int((cy - r) * SS), int((cy + r) * SS) + 1):
        y = yy / SS
        dy = y - cy
        d = r * r - dy * dy
        if d < 0:
            continue
        dx = math.sqrt(d)
        spans = [(cx - dx, cx + dx)]
        cdy = y - (cy + cut_dy)
        cd = cut_r * cut_r - cdy * cdy
        if cd > 0:
            cdx = math.sqrt(cd)
            lo, hi = cx + cut_dx - cdx, cx + cut_dx + cdx
            out = []
            for a, b in spans:
                if lo > a:
                    out.append((a, min(b, lo)))
                if hi < b:
                    out.append((max(a, hi), b))
            spans = [(a, b) for a, b in out if b > a]
        for a, b in spans:
            _span(yy, a * SS, b * SS, col)


# ---------------------------------------------------------------- bitmap font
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
    'J': ["00111", "00010", "00010", "00010", "00010", "10010", "01100"],
    'K': ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    'L': ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    'M': ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    'N': ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    'O': ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    'P': ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    'Q': ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    'R': ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    'S': ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    'T': ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    'U': ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    'V': ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    'W': ["10001", "10001", "10001", "10101", "10101", "10101", "01010"],
    'X': ["10001", "01010", "00100", "00100", "00100", "01010", "10001"],
    'Y': ["10001", "01010", "00100", "00100", "00100", "00100", "00100"],
    'Z': ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    '0': ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    '1': ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    '2': ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    '3': ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    '4': ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    '5': ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    '6': ["00110", "01000", "10000", "11110", "10001", "10001", "01110"],
    '7': ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    '8': ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    '9': ["01110", "10001", "10001", "01111", "00001", "00010", "01100"],
    ':': ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
    '.': ["00000", "00000", "00000", "00000", "00000", "00110", "00110"],
    '-': ["00000", "00000", "00000", "01110", "00000", "00000", "00000"],
    '*': ["00000", "00100", "10101", "01110", "10101", "00100", "00000"],
    ' ': ["00000"] * 7,
}


def _glyph_pixel(px, py, tx, ty, ux, uy, s, col):
    """One font pixel as a rotated square centred at (px,py)."""
    h = s * 0.56
    pts = []
    for a, b in ((-h, -h), (h, -h), (h, h), (-h, h)):
        pts.append((px + tx * a + ux * b, py + ty * a + uy * b))
    polygon(pts, col)


def arc_text(text, cx, cy, radius, centre_angle, scale, col, bottom=False):
    """Lettering along a circular arc, classic mission-patch style."""
    advance = 6.4 * scale
    span = advance * (len(text) - 1) / radius
    for i, ch in enumerate(text):
        glyph = FONT.get(ch, FONT[' '])
        frac = i / max(1, len(text) - 1) - 0.5
        if bottom:
            a = centre_angle - frac * span
            # reading direction left->right, glyph tops toward centre
            tx, ty = math.sin(a), -math.cos(a)
            ux, uy = -math.cos(a), -math.sin(a)   # glyph "up"
        else:
            a = centre_angle + frac * span
            tx, ty = -math.sin(a), math.cos(a)
            ux, uy = math.cos(a), math.sin(a)     # glyph "up" = outward
        px = cx + radius * math.cos(a)
        py = cy + radius * math.sin(a)
        for row in range(7):
            for col_i in range(5):
                if glyph[row][col_i] == '1':
                    dx = (col_i - 2) * scale
                    dy = (3 - row) * scale
                    _glyph_pixel(px + tx * dx + ux * dy,
                                 py + ty * dx + uy * dy,
                                 tx, ty, ux, uy, scale, col)


def flat_text(text, cx, cy, scale, col):
    advance = 6.2 * scale
    x_start = cx - advance * (len(text) - 1) / 2
    for i, ch in enumerate(text):
        glyph = FONT.get(ch, FONT[' '])
        gx = x_start + i * advance
        for row in range(7):
            for col_i in range(5):
                if glyph[row][col_i] == '1':
                    px = gx + (col_i - 2) * scale
                    py = cy + (row - 3) * scale
                    rect(px - scale * 0.56, py - scale * 0.56,
                         px + scale * 0.56, py + scale * 0.56, col)


def star4(cx, cy, r, col):
    polygon([(cx, cy - r), (cx + r * 0.22, cy - r * 0.22), (cx + r, cy),
             (cx + r * 0.22, cy + r * 0.22), (cx, cy + r),
             (cx - r * 0.22, cy + r * 0.22), (cx - r, cy),
             (cx - r * 0.22, cy - r * 0.22)], col)


def diamond(cx, cy, r, col):
    polygon([(cx, cy - r), (cx + r * 0.7, cy), (cx, cy + r),
             (cx - r * 0.7, cy)], col)


# ------------------------------------------------------------------- the patch
CX = CY = 512


def draw():
    # paper backdrop with faint halftone dots in the corners
    for gy in range(28, 1024, 46):
        for gx in range(28, 1024, 46):
            if math.hypot(gx - CX, gy - CY) > 492:
                circle(gx, gy, 3.2, (222, 205, 172))

    # patch body: coral edge, navy rim band, amber pinstripe
    circle(CX, CY, 474, INK)
    circle(CX, CY, 466, CORAL)
    circle(CX, CY, 450, NAVY)
    ring(CX, CY, 450, 444, AMBER)

    # stitched seam dashes just inside the coral edge
    for i in range(72):
        a = i * 2 * math.pi / 72
        x0 = CX + 458 * math.cos(a); y0 = CY + 458 * math.sin(a)
        x1 = CX + 458 * math.cos(a + 0.045); y1 = CY + 458 * math.sin(a + 0.045)
        line(x0, y0, x1, y1, 4.5, CREAM)

    # rim lettering
    arc_text("NIGHT SHIFT OPERATOR", CX, CY, 408, -math.pi / 2, 6.6, CREAM)
    arc_text("AUTONOMOUS UNIT * EST 03:00", CX, CY, 408, math.pi / 2, 4.9,
             AMBER, bottom=True)
    diamond(CX - 408, CY, 17, AMBER)
    diamond(CX + 408, CY, 17, AMBER)
    circle(CX - 408, CY, 5, NAVY)
    circle(CX + 408, CY, 5, NAVY)

    # inner scene disc with vertical night-sky gradient
    R_IN = 366
    for yy in range(int((CY - R_IN) * SS), int((CY + R_IN) * SS) + 1):
        y = yy / SS
        dy = y - CY
        d = R_IN * R_IN - dy * dy
        if d < 0:
            continue
        dx = math.sqrt(d)
        t = (y - (CY - R_IN)) / (2 * R_IN)
        col = tuple(int(SKY_T[i] + (SKY_B[i] - SKY_T[i]) * t) for i in range(3))
        _span(yy, (CX - dx) * SS, (CX + dx) * SS, col)
    ring(CX, CY, 372, 366, AMBER)

    # teal glow behind the operator
    circle(CX, 520, 262, GLOW)
    ring(CX, 520, 262, 254, TEAL)

    # deterministic stars
    seed = 20261217
    for _ in range(150):
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        sx = 170 + seed % 684
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        sy = 170 + seed % 620
        if math.hypot(sx - CX, sy - CY) > 348:
            continue
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        r = 1.6 + (seed % 10) / 6.0
        circle(sx, sy, r, CREAM if seed % 3 else AMBER)
    for sx, sy, r in ((262, 300, 17), (330, 218, 12), (756, 452, 13),
                      (238, 520, 11), (712, 214, 10)):
        star4(sx, sy, r, CREAM)

    # crescent moon, upper right
    crescent(688, 292, 104, 52, -30, 90, AMBER)
    crescent(688, 292, 104, 52, -30, 90, AMBER)
    star4(772, 352, 15, AMBER)

    # circuit traces in the lower corners
    for pts, col in (
            ([(212, 700), (262, 700), (262, 748), (322, 748)], TEAL_L),
            ([(812, 690), (764, 690), (764, 740), (706, 740)], TEAL_L),
            ([(228, 648), (282, 648), (282, 604)], AMBER)):
        polyline(pts, 5, col)
        circle(pts[0][0], pts[0][1], 7, col)
        circle(pts[-1][0], pts[-1][1], 7, col)

    # orbit ring (back half) tilted around the operator
    tilt = math.radians(-18)
    def orbit_pt(a):
        ex, ey = 330 * math.cos(a), 102 * math.sin(a)
        return (CX + ex * math.cos(tilt) - ey * math.sin(tilt),
                545 + ex * math.sin(tilt) + ey * math.cos(tilt))
    back = [orbit_pt(math.pi + i * math.pi / 60) for i in range(61)]
    polyline(back, 8, AMBER)

    # ground shadow
    ellipse(CX, 792, 215, 34, (6, 18, 42))

    # ------------------------------------------------------------ the operator
    # antenna
    line(CX, 262, CX, 208, 11, INK)
    line(CX, 262, CX, 208, 6, CREAM)
    circle(CX, 196, 21, INK)
    circle(CX, 196, 16, CORAL)
    circle(CX - 5, 190, 5, CREAM)
    arc(CX, 196, 34, math.radians(-55), math.radians(35), 6, AMBER)
    arc(CX, 196, 48, math.radians(-55), math.radians(35), 6, TEAL_L)

    # ear caps
    for ex, col in ((366, CORAL), (658, TEAL_L)):
        circle(ex, 386, 37, INK)
        circle(ex, 386, 30, col)
        circle(ex, 386, 13, NAVY)
        circle(ex, 386, 6, AMBER)

    # arms (behind torso): left holds coffee, right holds a wrench
    line(408, 566, 316, 664, 70, INK)
    line(408, 566, 316, 664, 54, CORAL)
    line(616, 566, 706, 648, 70, INK)
    line(616, 566, 706, 648, 54, CORAL)

    # torso
    torso = [(402, 516), (622, 516), (662, 768), (362, 768)]
    polygon([(x + (14 if x > CX else -14), y + (10 if y > 600 else -12))
             for x, y in torso], INK)
    polygon(torso, TEAL)
    polygon([(402, 516), (622, 516), (634, 588), (390, 588)], TEAL_L)
    # collar
    polygon([(452, 510), (572, 510), (512, 578)], CORAL)
    polygon([(452, 510), (572, 510), (512, 578)], CORAL)
    line(452, 510, 512, 578, 7, INK)
    line(572, 510, 512, 578, 7, INK)

    # neck + head dome
    rect(480, 468, 544, 522, NAVY)
    rrect(366, 248, 658, 482, 96, INK)
    rrect(376, 258, 648, 472, 88, CREAM)
    # dome stripe
    arc(CX, 372, 128, math.radians(205), math.radians(335), 20, CORAL)
    for dx in (-46, 0, 46):
        circle(CX + dx, 292, 7, NAVY)

    # visor with glowing eyes and a smile
    rrect(402, 306, 622, 442, 58, INK)
    rrect(412, 316, 612, 432, 50, (11, 22, 51))
    for ex in (468, 556):
        circle(ex, 368, 24, (255, 140, 0))
        circle(ex, 368, 17, AMBER)
        circle(ex - 5, 362, 5, CREAM)
    arc(CX, 384, 40, math.radians(25), math.radians(155), 10, AMBER)
    circle(438, 402, 10, CORAL)
    circle(586, 402, 10, CORAL)

    # chest panel: gauge, buttons, name tag
    rrect(438, 592, 586, 730, 26, INK)
    rrect(446, 600, 578, 722, 20, CREAM)
    circle(512, 648, 37, INK)
    circle(512, 648, 31, NAVY)
    arc(512, 648, 23, math.radians(150), math.radians(390), 7, TEAL_L)
    line(512, 648, 530, 630, 7, CORAL)
    circle(512, 648, 7, AMBER)
    for i, col in enumerate((CORAL, AMBER, TEAL_L)):
        circle(478 + i * 34, 702, 11, INK)
        circle(478 + i * 34, 702, 8, col)
    flat_text("UNIT-03", CX, 562, 3.4, CREAM)

    # coffee mug in the left hand
    circle(308, 672, 33, INK)
    circle(308, 672, 26, CREAM)
    arc(262, 688, 30, math.radians(80), math.radians(280), 13, INK)
    arc(262, 688, 30, math.radians(80), math.radians(280), 8, CORAL)
    rrect(252, 634, 340, 730, 16, INK)
    rrect(259, 641, 333, 723, 12, CORAL)
    ellipse(296, 645, 36, 10, (74, 38, 20))
    star4(296, 686, 17, CREAM)
    for sx in (278, 306):
        pts = [(sx + 6 * math.sin(t / 13.0), 618 - t) for t in range(0, 46, 4)]
        polyline(pts, 6, CREAM)

    # wrench in the right hand
    line(700, 660, 772, 560, 34, INK)
    line(700, 660, 772, 560, 22, (203, 213, 225))
    circle(788, 542, 40, INK)
    circle(788, 542, 33, (203, 213, 225))
    polygon([(788, 542), (838, 500), (846, 556)], (13, 44, 84))
    circle(788, 542, 15, (13, 44, 84))
    circle(712, 652, 33, INK)
    circle(712, 652, 26, CREAM)

    # orbit ring (front half) + a small ringed planet riding it
    front = [orbit_pt(i * math.pi / 60) for i in range(61)]
    polyline(front, 8, AMBER)
    px, py = orbit_pt(math.radians(16))
    circle(px, py, 19, INK)
    circle(px, py, 15, CORAL)
    arc(px, py, 30, math.radians(160), math.radians(350), 6, CREAM)


def write_png(path):
    # box-downsample SSxSS -> final pixels
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * CW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += buf[i]; g += buf[i + 1]; b += buf[i + 2]
            n = SS * SS
            raw += bytes((r // n, g // n, b // n))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)


if __name__ == "__main__":
    draw()
    write_png("/output/entry.png")
