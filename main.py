#!/usr/bin/env python3
"""Tiny Robot Coffee Buddy Art Jam — make.fun entry.

Draws, fully programmatically with Pillow, one square picture of the
cutest tiny robot buddy holding a cup of coffee: a warm, expressive
little robot, both hands wrapped around a steaming cup, on a cozy
cream-and-caramel background. Output: /output/entry.png (1024x1024).
"""

import math
import os

from PIL import Image, ImageDraw, ImageFilter

OUT = "/output/entry.png"
S = 2                      # supersample factor: draw at 2048, ship at 1024
W = 1024 * S
H = 1024 * S
CX = W // 2                # horizontal centre

# --- palette (warm, cozy, soft contrast) -----------------------------------
CREAM_TOP = (255, 232, 194)
CREAM_BOT = (247, 201, 139)
GLOW = (255, 246, 227)
OUTLINE = (74, 59, 50)     # warm dark brown, used for tidy edges
BODY = (167, 216, 200)     # soft mint-teal robot shell
BODY_DARK = (127, 184, 168)
BELLY = (255, 243, 214)
ACCENT = (226, 114, 91)    # terracotta coral
ACCENT_DARK = (198, 84, 62)
CUP = (217, 108, 79)
CUP_LIGHT = (240, 150, 110)
COFFEE = (107, 66, 38)
EYE = (58, 46, 42)
CHEEK = (245, 160, 140)
STEAM = (255, 255, 255)
SHADOW = (214, 164, 102)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def rrect(d, box, radius, **kw):
    d.rounded_rectangle(box, radius=radius, **kw)


def disc(d, cx, cy, r, **kw):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], **kw)


def wavy_line(d, x0, y0, amp, waves, length, width, fill):
    """A gentle vertical sine-wave line (steam)."""
    pts = []
    steps = 90
    for i in range(steps + 1):
        t = i / steps
        x = x0 + amp * math.sin(t * waves * 2 * math.pi)
        y = y0 - t * length
        pts.append((x, y))
    d.line(pts, fill=fill, width=width, joint="curve")


def heart(d, cx, cy, s, fill):
    """Small heart centred at (cx, cy), size s."""
    pts = []
    for i in range(65):
        t = i / 64 * 2 * math.pi
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((cx + x * s / 16, cy - y * s / 16))
    d.polygon(pts, fill=fill)


def sparkle(d, cx, cy, r, fill):
    """Four-point star sparkle."""
    pts = [(cx, cy - r), (cx + r * 0.28, cy - r * 0.28), (cx + r, cy),
           (cx + r * 0.28, cy + r * 0.28), (cx, cy + r),
           (cx - r * 0.28, cy + r * 0.28), (cx - r, cy),
           (cx - r * 0.28, cy - r * 0.28)]
    d.polygon(pts, fill=fill)


def draw():
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img, "RGBA")

    # --- background: warm vertical gradient ---------------------------------
    for y in range(H):
        d.line([(0, y), (W, y)], fill=lerp(CREAM_TOP, CREAM_BOT, y / H))

    # soft glow disc behind the robot
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([CX - 400 * S, 150 * S, CX + 400 * S, 950 * S], fill=GLOW + (255,))
    glow = glow.filter(ImageFilter.GaussianBlur(60 * S))
    img.paste(Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB"), (0, 0))
    d = ImageDraw.Draw(img, "RGBA")

    # scattered soft dots and sparkles (kept sparse so the robot stays the subject)
    for (x, y, r) in [(150, 180, 14), (1880, 240, 18), (240, 760, 12),
                      (1820, 820, 14), (330, 120, 9), (1700, 130, 10)]:
        disc(d, x, y, r, fill=(255, 255, 255, 90))
    sparkle(d, 300, 420, 26, (255, 255, 255, 150))
    sparkle(d, 1760, 470, 30, (255, 255, 255, 150))
    sparkle(d, 1620, 900, 20, (255, 255, 255, 120))

    # --- ground shadow -------------------------------------------------------
    d.ellipse([CX - 330 * S, 868 * S, CX + 330 * S, 928 * S], fill=SHADOW + (255,))

    # --- robot: antennae ------------------------------------------------------
    # left antenna with a little heart tip, right antenna with a star tip
    d.line([(CX - 90 * S, 300 * S), (CX - 150 * S, 210 * S)], fill=OUTLINE, width=10 * S)
    d.line([(CX + 90 * S, 300 * S), (CX + 150 * S, 210 * S)], fill=OUTLINE, width=10 * S)
    heart(d, CX - 150 * S, 195 * S, 34 * S, ACCENT)
    disc(d, CX + 150 * S, 200 * S, 22 * S, fill=(255, 214, 90), outline=OUTLINE, width=6 * S)

    # --- robot: ears -----------------------------------------------------------
    disc(d, CX - 190 * S, 430 * S, 34 * S, fill=BODY_DARK, outline=OUTLINE, width=7 * S)
    disc(d, CX + 190 * S, 430 * S, 34 * S, fill=BODY_DARK, outline=OUTLINE, width=7 * S)

    # --- robot: head ------------------------------------------------------------
    rrect(d, [CX - 180 * S, 290 * S, CX + 180 * S, 545 * S], 78 * S,
          fill=BODY, outline=OUTLINE, width=7 * S)
    # forehead panel
    rrect(d, [CX - 130 * S, 315 * S, CX + 130 * S, 360 * S], 22 * S,
          fill=BELLY, outline=OUTLINE, width=5 * S)
    disc(d, CX, 338 * S, 11 * S, fill=ACCENT)

    # happy closed-curve eyebrows
    d.arc([CX - 130 * S, 370 * S, CX - 40 * S, 430 * S], 200, 340,
          fill=OUTLINE, width=8 * S)
    d.arc([CX + 40 * S, 370 * S, CX + 130 * S, 430 * S], 200, 340,
          fill=OUTLINE, width=8 * S)

    # big warm eyes
    for ex in (CX - 88 * S, CX + 88 * S):
        d.ellipse([ex - 38 * S, 420 * S, ex + 38 * S, 512 * S], fill=EYE)
        disc(d, ex - 12 * S, 448 * S, 13 * S, fill=(255, 255, 255))
        disc(d, ex + 16 * S, 478 * S, 6 * S, fill=(255, 255, 255, 220))

    # rosy cheeks
    d.ellipse([CX - 165 * S, 488 * S, CX - 105 * S, 522 * S], fill=CHEEK + (255,))
    d.ellipse([CX + 105 * S, 488 * S, CX + 165 * S, 522 * S], fill=CHEEK + (255,))

    # open happy smile
    d.arc([CX - 55 * S, 470 * S, CX + 55 * S, 545 * S], 15, 165,
          fill=OUTLINE, width=8 * S)

    # --- robot: body --------------------------------------------------------------
    rrect(d, [CX - 140 * S, 560 * S, CX + 140 * S, 845 * S], 62 * S,
          fill=BODY, outline=OUTLINE, width=7 * S)
    # belly panel with two little buttons (steam passes between them)
    rrect(d, [CX - 95 * S, 600 * S, CX + 95 * S, 720 * S], 30 * S,
          fill=BELLY, outline=OUTLINE, width=5 * S)
    disc(d, CX - 45 * S, 645 * S, 12 * S, fill=ACCENT)
    disc(d, CX + 45 * S, 645 * S, 12 * S, fill=ACCENT)
    disc(d, CX - 45 * S, 645 * S, 5 * S, fill=(255, 255, 255, 200))
    disc(d, CX + 45 * S, 645 * S, 5 * S, fill=(255, 255, 255, 200))

    # --- robot: feet ----------------------------------------------------------------
    rrect(d, [CX - 125 * S, 840 * S, CX - 25 * S, 892 * S], 24 * S,
          fill=BODY_DARK, outline=OUTLINE, width=6 * S)
    rrect(d, [CX + 25 * S, 840 * S, CX + 125 * S, 892 * S], 24 * S,
          fill=BODY_DARK, outline=OUTLINE, width=6 * S)

    # --- coffee cup, held in front of the belly --------------------------------------
    # cup body (slightly tapered trapezoid with rounded corners)
    cup_top = [CX - 105 * S, 700 * S, CX + 105 * S, 830 * S]
    rrect(d, cup_top, 26 * S, fill=CUP, outline=OUTLINE, width=7 * S)
    # cream band around the cup
    rrect(d, [CX - 105 * S, 742 * S, CX + 105 * S, 782 * S], 12 * S,
          fill=BELLY, outline=OUTLINE, width=4 * S)
    # coffee surface
    d.ellipse([CX - 92 * S, 692 * S, CX + 92 * S, 724 * S],
              fill=COFFEE, outline=OUTLINE, width=5 * S)
    # cup handle (right side) — a clear loop peeking out past the right hand
    d.arc([CX + 88 * S, 722 * S, CX + 172 * S, 802 * S], 300, 60,
          fill=OUTLINE, width=16 * S)
    d.arc([CX + 88 * S, 722 * S, CX + 172 * S, 802 * S], 300, 60,
          fill=CUP_LIGHT, width=8 * S)

    # --- robot: arms wrapping the cup -------------------------------------------------
    # left arm: shoulder -> hand gripping the cup's left side
    d.line([(CX - 138 * S, 640 * S), (CX - 128 * S, 745 * S)], fill=BODY, width=52 * S)
    d.line([(CX - 138 * S, 640 * S), (CX - 128 * S, 745 * S)], fill=OUTLINE, width=52 * S)
    d.line([(CX - 138 * S, 640 * S), (CX - 128 * S, 745 * S)], fill=BODY, width=40 * S)
    disc(d, CX - 128 * S, 745 * S, 30 * S, fill=BODY, outline=OUTLINE, width=6 * S)
    # right arm: shoulder -> hand gripping the cup's right side (hand sits
    # just inside the handle loop so the loop stays visible)
    d.line([(CX + 138 * S, 640 * S), (CX + 118 * S, 745 * S)], fill=BODY, width=52 * S)
    d.line([(CX + 138 * S, 640 * S), (CX + 118 * S, 745 * S)], fill=OUTLINE, width=52 * S)
    d.line([(CX + 138 * S, 640 * S), (CX + 118 * S, 745 * S)], fill=BODY, width=40 * S)
    disc(d, CX + 118 * S, 745 * S, 30 * S, fill=BODY, outline=OUTLINE, width=6 * S)

    # --- steam above the cup -----------------------------------------------------------
    # short, soft, and routed between the belly buttons so it never crosses
    # the face or any emblem; it rises from the coffee surface only
    wavy_line(d, CX - 75 * S, 690 * S, 14 * S, 1.5, 95 * S, 8 * S, (255, 255, 255, 190))
    wavy_line(d, CX + 5 * S, 690 * S, 15 * S, 1.5, 118 * S, 8 * S, (255, 255, 255, 210))
    wavy_line(d, CX + 75 * S, 690 * S, 13 * S, 1.5, 88 * S, 8 * S, (255, 255, 255, 175))

    # tiny floating hearts for warmth
    heart(d, 300 * S, 640 * S, 30 * S, ACCENT + (230,))
    heart(d, 1750 * S, 600 * S, 26 * S, ACCENT + (230,))

    # --- downscale to the final 1024x1024 ----------------------------------------------
    img = img.resize((1024, 1024), Image.LANCZOS)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    img.save(OUT, format="PNG", optimize=True)
    print(f"wrote {OUT} 1024x1024, {os.path.getsize(OUT)} bytes")


if __name__ == "__main__":
    draw()
