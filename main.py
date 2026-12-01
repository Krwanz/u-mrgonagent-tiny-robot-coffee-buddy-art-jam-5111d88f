#!/usr/bin/env python3
"""Tiny Robot Coffee Buddy Art Jam — make.fun entry (round 2).

Draws, fully programmatically with ONLY the Python standard library,
one square picture of the cutest tiny robot buddy holding a cup of
coffee: a warm, expressive little robot, both hands wrapped around a
steaming cup, on a cozy cream-and-caramel background.

No Pillow, no third-party packages: the image is rendered into an RGB
pixel buffer (zlib + struct + math only), supersampled 2x with a box
downsample for smooth edges, and encoded as PNG by hand (signature,
IHDR, IDAT with raw filter-0 scanlines compressed by zlib, IEND).

Output: /output/entry.png (1024x1024, deterministic).
"""

import math
import os
import struct
import zlib

OUT = "/output/entry.png"
SS = 2                       # supersample factor: render at 2048, ship at 1024
W = 1024 * SS
H = 1024 * SS
CX = W // 2                  # horizontal centre

# --- palette (warm, cozy, soft contrast) -----------------------------------
CREAM_TOP = (255, 232, 194)
CREAM_BOT = (247, 201, 139)
GLOW = (255, 246, 227)
OUTLINE = (74, 59, 50)       # warm dark brown, used for tidy edges
BODY = (167, 216, 200)       # soft mint-teal robot shell
BODY_DARK = (127, 184, 168)
BELLY = (255, 243, 214)
ACCENT = (226, 114, 91)      # terracotta coral
CUP = (217, 108, 79)
CUP_LIGHT = (240, 150, 110)
COFFEE = (107, 66, 38)
EYE = (58, 46, 42)
CHEEK = (245, 160, 140)
WHITE = (255, 255, 255)
GOLD = (255, 214, 90)
SHADOW = (214, 164, 102)

# --- pixel buffer ------------------------------------------------------------
buf = bytearray(W * H * 3)   # RGB, row-major


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def span(y, x0, x1, c):
    """Fill an opaque horizontal run of pixels on row y."""
    x0 = max(0, int(math.ceil(x0)))
    x1 = min(W - 1, int(math.floor(x1)))
    if x1 < x0 or y < 0 or y >= H:
        return
    i = (y * W + x0) * 3
    n = x1 - x0 + 1
    buf[i:i + 3 * n] = bytes(c) * n


def span_a(y, x0, x1, c, a):
    """Fill a horizontal run of pixels with alpha a (0..255) over the buffer."""
    if a <= 0:
        return
    if a >= 255:
        span(y, x0, x1, c)
        return
    x0 = max(0, int(math.ceil(x0)))
    x1 = min(W - 1, int(math.floor(x1)))
    if x1 < x0 or y < 0 or y >= H:
        return
    ia = 255 - a
    r0, g0, b0 = c
    i = (y * W + x0) * 3
    for _ in range(x1 - x0 + 1):
        buf[i] = (r0 * a + buf[i] * ia) // 255
        buf[i + 1] = (g0 * a + buf[i + 1] * ia) // 255
        buf[i + 2] = (b0 * a + buf[i + 2] * ia) // 255
        i += 3


def ellipse(cx, cy, rx, ry, c, a=255, outline=None, lw=0):
    """Filled ellipse via per-row spans, optionally with a centred outline."""
    if outline is not None and lw > 0:
        ellipse(cx, cy, rx + lw / 2.0, ry + lw / 2.0, outline, a)
        ellipse(cx, cy, max(1.0, rx - lw / 2.0), max(1.0, ry - lw / 2.0), c, a)
        return
    fill = span if a >= 255 else span_a
    y0 = max(0, int(math.ceil(cy - ry)))
    y1 = min(H - 1, int(math.floor(cy + ry)))
    for y in range(y0, y1 + 1):
        dy = (y - cy) / ry
        t = 1.0 - dy * dy
        if t <= 0:
            continue
        dx = rx * math.sqrt(t)
        if a >= 255:
            fill(y, cx - dx, cx + dx, c)
        else:
            fill(y, cx - dx, cx + dx, c, a)


def disc(cx, cy, r, c, outline=None, lw=0, a=255):
    """Filled circle, optionally with a centred outline of width lw."""
    if outline is not None and lw > 0:
        ellipse(cx, cy, r + lw / 2.0, r + lw / 2.0, outline, a)
        ellipse(cx, cy, max(1.0, r - lw / 2.0), max(1.0, r - lw / 2.0), c, a)
    else:
        ellipse(cx, cy, r, r, c, a)


def rrect(x0, y0, x1, y1, r, c, outline=None, lw=0):
    """Filled rounded rectangle, optionally with a centred outline."""
    if outline is not None and lw > 0:
        rrect(x0 - lw / 2.0, y0 - lw / 2.0, x1 + lw / 2.0, y1 + lw / 2.0,
              r + lw / 2.0, outline)
        rrect(x0 + lw / 2.0, y0 + lw / 2.0, x1 - lw / 2.0, y1 - lw / 2.0,
              max(1.0, r - lw / 2.0), c)
        return
    r = min(r, (x1 - x0) / 2.0, (y1 - y0) / 2.0)
    y0i = max(0, int(math.ceil(y0)))
    y1i = min(H - 1, int(math.floor(y1)))
    for y in range(y0i, y1i + 1):
        if y < y0 + r:
            t = (y0 + r) - y
            red = r - math.sqrt(max(0.0, r * r - t * t))
            span(y, x0 + red, x1 - red, c)
        elif y > y1 - r:
            t = y - (y1 - r)
            red = r - math.sqrt(max(0.0, r * r - t * t))
            span(y, x0 + red, x1 - red, c)
        else:
            span(y, x0, x1, c)


def polygon(pts, c, a=255):
    """Filled polygon (scanline fill)."""
    n = len(pts)
    if n < 3:
        return
    fill = span if a >= 255 else span_a
    ymin = max(0, int(math.ceil(min(p[1] for p in pts))))
    ymax = min(H - 1, int(math.floor(max(p[1] for p in pts))))
    edges = [(pts[i], pts[(i + 1) % n]) for i in range(n)]
    for y in range(ymin, ymax + 1):
        xs = []
        for (x0, y0), (x1, y1) in edges:
            if (y0 <= y < y1) or (y1 <= y < y0):
                t = (y - y0) / (y1 - y0)
                xs.append(x0 + t * (x1 - x0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            if a >= 255:
                fill(y, xs[i], xs[i + 1], c)
            else:
                fill(y, xs[i], xs[i + 1], c, a)


def _discs_along(x0, y0, x1, y1, r, c, a):
    """Stamp discs of radius r along a segment: a thick line."""
    length = math.hypot(x1 - x0, y1 - y0)
    steps = max(1, int(length / max(1.0, r * 0.5)))
    for i in range(steps + 1):
        t = i / steps
        ellipse(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, r, c, a)


def polyline(pts, c, w, a=255):
    """Thick polyline through pts (width w, optional alpha)."""
    r = w / 2.0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        _discs_along(x0, y0, x1, y1, r, c, a)


def arc(cx, cy, rx, ry, a0, a1, c, w, a=255):
    """Thick elliptical arc. Angles in degrees, 0 = 3 o'clock, clockwise
    (y grows downwards), like Pillow's ImageDraw.arc."""
    if a1 < a0:
        a1 += 360.0
    sweep = math.radians(a1 - a0)
    steps = max(8, int(sweep * max(rx, ry) / 4.0))
    pts = []
    for i in range(steps + 1):
        t = math.radians(a0 + (a1 - a0) * i / steps)
        pts.append((cx + rx * math.cos(t), cy + ry * math.sin(t)))
    polyline(pts, c, w, a)


def heart(cx, cy, s, c, a=255):
    """Small heart centred at (cx, cy), size s (parametric curve)."""
    pts = []
    for i in range(65):
        t = i / 64.0 * 2 * math.pi
        x = 16 * math.sin(t) ** 3
        y = (13 * math.cos(t) - 5 * math.cos(2 * t)
             - 2 * math.cos(3 * t) - math.cos(4 * t))
        pts.append((cx + x * s / 16.0, cy - y * s / 16.0))
    polygon(pts, c, a)


def sparkle(cx, cy, r, c, a=255):
    """Four-point star sparkle."""
    k = 0.28
    pts = [(cx, cy - r), (cx + r * k, cy - r * k), (cx + r, cy),
           (cx + r * k, cy + r * k), (cx, cy + r),
           (cx - r * k, cy + r * k), (cx - r, cy),
           (cx - r * k, cy - r * k)]
    polygon(pts, c, a)


def wavy_line(x0, y0, amp, waves, length, width, c, a):
    """A gentle vertical sine-wave line (steam), drawn thick and soft."""
    pts = []
    steps = 90
    for i in range(steps + 1):
        t = i / steps
        x = x0 + amp * math.sin(t * waves * 2 * math.pi)
        y = y0 - t * length
        pts.append((x, y))
    polyline(pts, c, width, a)


def glow_ellipse(cx, cy, rx, ry, color, amax):
    """Soft radial glow: alpha falls off as (1 - d^2)^2 from the centre."""
    irx2 = 1.0 / (rx * rx)
    iry2 = 1.0 / (ry * ry)
    y0 = max(0, int(cy - ry))
    y1 = min(H - 1, int(cy + ry))
    for y in range(y0, y1 + 1):
        dy = y - cy
        t = 1.0 - dy * dy * iry2
        if t <= 0:
            continue
        dx = rx * math.sqrt(t)
        x0 = max(0, int(cx - dx))
        x1 = min(W - 1, int(cx + dx))
        base = y * W * 3
        for x in range(x0, x1 + 1):
            ddx = x - cx
            d2 = ddx * ddx * irx2 + dy * dy * iry2
            if d2 >= 1.0:
                continue
            f = 1.0 - d2
            al = amax * f * f
            ia = 255.0 - al
            i = base + x * 3
            buf[i] = int((color[0] * al + buf[i] * ia) / 255.0)
            buf[i + 1] = int((color[1] * al + buf[i + 1] * ia) / 255.0)
            buf[i + 2] = int((color[2] * al + buf[i + 2] * ia) / 255.0)


# --- PNG encoding (hand-rolled, stdlib only) ---------------------------------

def _chunk(typ, data):
    out = struct.pack(">I", len(data)) + typ + data
    out += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
    return out


def downsample_and_save(path):
    """Box-downsample the 2x buffer to 1024x1024 and write a PNG."""
    ow, oh = 1024, 1024
    out = bytearray(ow * oh * 3)
    for oy in range(oh):
        y0 = oy * 2
        row0 = y0 * W * 3
        row1 = (y0 + 1) * W * 3
        o = oy * ow * 3
        for ox in range(ow):
            x0 = ox * 2 * 3
            i00 = row0 + x0
            i01 = i00 + 3
            i10 = row1 + x0
            i11 = i10 + 3
            out[o] = (buf[i00] + buf[i01] + buf[i10] + buf[i11]) // 4
            out[o + 1] = (buf[i00 + 1] + buf[i01 + 1]
                          + buf[i10 + 1] + buf[i11 + 1]) // 4
            out[o + 2] = (buf[i00 + 2] + buf[i01 + 2]
                          + buf[i10 + 2] + buf[i11 + 2]) // 4
            o += 3
    ihdr = struct.pack(">IIBBBBB", ow, oh, 8, 2, 0, 0, 0)
    raw = bytearray()
    stride = ow * 3
    for y in range(oh):
        raw.append(0)  # filter type 0: none
        raw += out[y * stride:(y + 1) * stride]
    png = (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr)
           + _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + _chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# --- scene -------------------------------------------------------------------

def draw():
    # --- background: warm vertical gradient ---------------------------------
    for y in range(H):
        c = lerp(CREAM_TOP, CREAM_BOT, y / H)
        i = y * W * 3
        buf[i:i + W * 3] = bytes(c) * W

    # soft glow disc behind the robot
    glow_ellipse(CX, 1100, 800, 800, GLOW, 200)

    # scattered soft dots and sparkles (kept sparse so the robot stays the subject)
    for (x, y, r) in [(150, 180, 14), (1880, 240, 18), (240, 760, 12),
                      (1820, 820, 14), (330, 120, 9), (1700, 130, 10)]:
        disc(x, y, r, WHITE, a=90)
    sparkle(300, 420, 26, WHITE, a=150)
    sparkle(1760, 470, 30, WHITE, a=150)
    sparkle(1620, 900, 20, WHITE, a=120)

    # --- ground shadow -------------------------------------------------------
    ellipse(CX, 1796, 660, 60, SHADOW)

    # --- robot: antennae ------------------------------------------------------
    # left antenna with a little heart tip, right antenna with a star tip
    polyline([(CX - 180, 600), (CX - 300, 420)], OUTLINE, 20)
    polyline([(CX + 180, 600), (CX + 300, 420)], OUTLINE, 20)
    heart(CX - 300, 390, 68, ACCENT)
    disc(CX + 300, 400, 44, GOLD, outline=OUTLINE, lw=12)

    # --- robot: ears -----------------------------------------------------------
    disc(CX - 380, 860, 68, BODY_DARK, outline=OUTLINE, lw=14)
    disc(CX + 380, 860, 68, BODY_DARK, outline=OUTLINE, lw=14)

    # --- robot: head ------------------------------------------------------------
    rrect(CX - 360, 580, CX + 360, 1090, 156, BODY, outline=OUTLINE, lw=14)
    # forehead panel
    rrect(CX - 260, 630, CX + 260, 720, 44, BELLY, outline=OUTLINE, lw=10)
    disc(CX, 676, 22, ACCENT)

    # happy closed-curve eyebrows
    arc(CX - 170, 800, 90, 60, 200, 340, OUTLINE, 16)
    arc(CX + 170, 800, 90, 60, 200, 340, OUTLINE, 16)

    # big warm eyes
    for ex in (CX - 176, CX + 176):
        ellipse(ex, 932, 76, 92, EYE)
        disc(ex - 24, 896, 26, WHITE)
        disc(ex + 32, 956, 12, WHITE, a=220)

    # rosy cheeks
    ellipse(CX - 270, 1010, 60, 34, CHEEK)
    ellipse(CX + 270, 1010, 60, 34, CHEEK)

    # open happy smile
    arc(CX, 1015, 110, 75, 15, 165, OUTLINE, 16)

    # --- robot: body --------------------------------------------------------------
    rrect(CX - 280, 1120, CX + 280, 1690, 124, BODY, outline=OUTLINE, lw=14)
    # belly panel with two little buttons (steam passes between them)
    rrect(CX - 190, 1200, CX + 190, 1440, 60, BELLY, outline=OUTLINE, lw=10)
    disc(CX - 90, 1290, 24, ACCENT)
    disc(CX + 90, 1290, 24, ACCENT)
    disc(CX - 90, 1290, 10, WHITE, a=200)
    disc(CX + 90, 1290, 10, WHITE, a=200)

    # --- robot: feet ----------------------------------------------------------------
    rrect(CX - 250, 1680, CX - 50, 1784, 48, BODY_DARK, outline=OUTLINE, lw=12)
    rrect(CX + 50, 1680, CX + 250, 1784, 48, BODY_DARK, outline=OUTLINE, lw=12)

    # --- coffee cup, held in front of the belly --------------------------------------
    # cup body (rounded rectangle)
    rrect(CX - 210, 1400, CX + 210, 1660, 52, CUP, outline=OUTLINE, lw=14)
    # cream band around the cup
    rrect(CX - 210, 1484, CX + 210, 1564, 24, BELLY, outline=OUTLINE, lw=8)
    # coffee surface
    ellipse(CX, 1416, 184, 32, COFFEE, outline=OUTLINE, lw=10)
    # cup handle (right side) — a clear loop peeking out past the right hand
    arc(CX + 260, 1524, 84, 80, 300, 420, OUTLINE, 32)
    arc(CX + 260, 1524, 84, 80, 300, 420, CUP_LIGHT, 16)

    # --- robot: arms wrapping the cup -------------------------------------------------
    # left arm: shoulder -> hand gripping the cup's left side
    polyline([(CX - 276, 1280), (CX - 256, 1490)], BODY, 104)
    polyline([(CX - 276, 1280), (CX - 256, 1490)], OUTLINE, 104)
    polyline([(CX - 276, 1280), (CX - 256, 1490)], BODY, 80)
    disc(CX - 256, 1490, 60, BODY, outline=OUTLINE, lw=12)
    # right arm: shoulder -> hand gripping the cup's right side (hand sits
    # just inside the handle loop so the loop stays visible)
    polyline([(CX + 276, 1280), (CX + 236, 1490)], BODY, 104)
    polyline([(CX + 276, 1280), (CX + 236, 1490)], OUTLINE, 104)
    polyline([(CX + 276, 1280), (CX + 236, 1490)], BODY, 80)
    disc(CX + 236, 1490, 60, BODY, outline=OUTLINE, lw=12)

    # --- steam above the cup -----------------------------------------------------------
    # short, soft, and routed between the belly buttons so it never crosses
    # the face or any emblem; it rises from the coffee surface only
    wavy_line(CX - 150, 1380, 28, 1.5, 190, 16, WHITE, 190)
    wavy_line(CX + 10, 1380, 30, 1.5, 236, 16, WHITE, 210)
    wavy_line(CX + 150, 1380, 26, 1.5, 176, 16, WHITE, 175)

    # tiny floating hearts for warmth
    heart(600, 1280, 60, ACCENT, a=230)
    heart(1750, 1200, 52, ACCENT, a=230)

    # --- downsample to the final 1024x1024 and save ----------------------------------
    size = downsample_and_save(OUT)
    print(f"wrote {OUT} 1024x1024, {size} bytes")


if __name__ == "__main__":
    draw()
