#!/usr/bin/env python3
"""nordic.py - ZXSpectrum.png -> ZXSpectrum_nordic.png: the corrected 48K photo with the
Nordic ROM's extra letters added where upstream's Nordic picture has them
(a red and a white letter after the red keyword under Y, U, S, D, F, G),
set in Nimbus Sans Bold (the keyboard's Helvetica) at the red keywords'
cap height, in the photo's own red and white.

Usage: tools/keyboards/nordic.py
(then tools/keyboards/kbtrace.py spec48kbNordic)

This program is free software; you can redistribute it and/or modify it
under the terms of the GNU General Public License as published by the Free
Software Foundation; either version 2 of the License, or (at your option)
any later version.
"""
import os
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kbtrace as K

src = os.path.join(HERE, "scans", "ZXSpectrum.png")
dst = os.path.join(HERE, "scans", "ZXSpectrum_nordic.png")
FONT = "/usr/share/fonts/OTF/NimbusSans-Bold.otf"
# reading order of upstream's added glyphs: (red, white) per key
LETTERS = [("Æ", "Ä"), ("Å", "Å"), ("ø", "ö"), ("Ø", "Ö"), ("æ", "ä"), ("å", "å")]

up = K.upstream_picture("spec48kb").astype(int)          # from src/Keyboard_.dfm
upn = K.upstream_picture("spec48kbNordic").astype(int)
ukeys = K.reading_order([c for c in K.components(np.all(up == (87, 128, 140), axis=2)) if c["n"] > 300])
diff = np.any(up != upn, axis=2)
red_u = diff & (upn[..., 0] > 200) & (upn[..., 1] < 60)
white_u = diff & np.all(upn > 200, axis=2)

def glyphs(mask):
    """Glyph boxes (x0, y0, x1, y1) of 'mask': components grown together (accents, dots)."""
    g = mask.copy()
    for d in (1, 2):
        g[d:, :] |= mask[:-d, :]
        g[:-d, :] |= mask[d:, :]
    out = []
    for c in K.components(g):
        m = np.zeros(mask.shape, bool)
        for y, x in c["pts"]:
            m[y, x] = True
        b = K.bbox(m & mask)
        if b and (b[2] - b[0] + 1) * (b[3] - b[1] + 1) >= 12:
            out.append(b)
    return out

reds = sorted(glyphs(red_u), key=lambda b: (b[1] // 20, b[0]))
whites = sorted(glyphs(white_u), key=lambda b: (b[1] // 20, b[0]))
assert len(reds) == 6 and len(whites) == 6, (len(reds), len(whites), reds, whites)

img = Image.open(src).convert("RGBA")
bg = Image.new("RGBA", img.size, (23, 23, 23, 255))
photo = Image.alpha_composite(bg, img).convert("RGB")
p = np.asarray(photo).astype(int)
pkeys = K.reading_order([c for c in K.components(np.abs(p - np.array([75, 100, 118])).sum(axis=2) < 70)
                         if c["n"] > 1500 and 30 <= c["y1"] - c["y0"] <= 200])
assert len(pkeys) == 40, len(pkeys)

def to_photo(x, y):
    """Upstream point -> photo point, through the key above it."""
    above = [i for i, k in enumerate(ukeys) if k["x0"] - 4 <= x <= k["x1"] + 4 and k["y1"] < y]
    i = max(above, key=lambda i: ukeys[i]["y1"])
    u, q = ukeys[i], pkeys[i]
    fx = (x - u["x0"]) / (u["x1"] - u["x0"])
    fy = (y - u["y1"]) / (u["y1"] - u["y0"])
    return q["x0"] + fx * (q["x1"] - q["x0"]), q["y1"] + fy * (q["y1"] - q["y0"]), i

# the photo's print colours and the red keywords' cap height (under H: CIRCLE)
redness = p[..., 0] - (p[..., 1] + p[..., 2]) / 2
k = pkeys[25]
below = (slice(k["y1"] + 4, k["y1"] + int(0.6 * (k["y1"] - k["y0"]))), slice(k["x0"], k["x1"]))
rmask = redness[below] > 90
b = K.bbox(rmask)
cap = b[3] - b[1] + 1
red = tuple(int(v) for v in np.median(p[below][rmask & (redness[below] > 120)], axis=0))
wmask = (p.mean(axis=2) > 225) & (np.abs(p[..., 0] - p[..., 2]) < 20)
white = tuple(int(v) for v in np.median(p[wmask], axis=0))
print("cap height", cap, "red", red, "white", white)

Z = 4                                    # drawn 4x, then reduced: smooth edges
font = ImageFont.truetype(FONT, 100)
hb = font.getbbox("H", anchor="ls")
size = round(100 * cap * Z / (hb[3] - hb[1]))
font = ImageFont.truetype(FONT, size)
layer = Image.new("RGBA", (photo.width * Z, photo.height * Z), (0, 0, 0, 0))
draw = ImageDraw.Draw(layer)
def baseline(y):
    """The red keywords' base line in the photo near height y: the median
    bottom of red letters of about the cap height (not brackets)."""
    band = (slice(int(y - 2 * cap), int(y + cap)), slice(0, p.shape[1]))
    m = redness[band] > 90
    bottoms = [c["y1"] for c in K.components(m) if 0.75 * cap <= c["y1"] - c["y0"] + 1 <= 1.25 * cap]
    return band[0].start + float(np.median(bottoms)) + 1

gap = 0.2 * cap
for (rb, wb), (rc, wc) in zip(zip(reds, whites), LETTERS):
    x, y, i = to_photo(rb[0], rb[3] + 1)
    base = baseline(y)
    for ch, colour in ((rc, red), (wc, white)):
        draw.text((x * Z, base * Z), ch, font=font, fill=colour + (255,), anchor="ls")
        print(ch, "under key", i, "at", round(x), round(base))
        x += (font.getbbox(ch, anchor="ls")[2]) / Z + gap
small = layer.resize(photo.size, Image.LANCZOS)
out = Image.alpha_composite(photo.convert("RGBA"), small).convert("RGB")
out.save(dst, optimize=True)
