#!/usr/bin/env python3
"""kbtrace.py - a keyboard map picture traced from a scan of the real keyboard.

Usage: tools/keyboards/kbtrace.py NAME [--scan-colours]

NAME is the picture's name in src/Keyboard_.dfm (zx81kb, ts1000kb ...).
Reads the scan LAYOUTS names for it (tools/keyboards/scans/SCAN.png; one
scan can make several pictures) and writes
port/resources/keyboards/NAME.svg, which the program then shows instead
of upstream's 505x223 bitmap (see PORTING.md, "Keyboard map").

- Keys: clean rounded rectangles where the scan's keys are (no texture).
- Lettering: every legend traced from the scan with potrace (black ink on
  the keys, red ink, the light words on the membrane), so the shapes are
  the printed ones.  Faint printing is cut per word and per key.
- Graphics blocks (ZX81 family): the scan's fine checker print traces
  badly, so each block is upstream's exact pattern, scaled into the box the
  scan shows.
- Background flat, cropped to the keys and their words (no membrane edge),
  with margins above and below giving the picture upstream's 505x223 shape,
  so it is not squeezed sideways.
- Colours: upstream's (black, white, red), or with --scan-colours the
  scan's own, measured from it.

Needs Python 3 with numpy and Pillow, and potrace; only to make the SVGs,
which are kept in git: the build needs none of this.

This program is free software; you can redistribute it and/or modify it
under the terms of the GNU General Public License as published by the Free
Software Foundation; either version 2 of the License, or (at your option)
any later version.
"""
import io
import os
import re
import subprocess
import sys
import tempfile
from collections import deque

import numpy as np
from PIL import Image

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))

# Per picture: the scan it is traced from (tools/keyboards/scans/SCAN.png),
# its key count (a check on the scan) and, in reading order, the keys that
# carry a graphics block.  Add an entry for a new keyboard.
#
# 'relabel' changes legends where the picture's machine differs from the
# scanned keyboard.  Each entry:
#   at     the legend to replace: ("key", key, "red" | "black") or
#          ("word", word, "words") for a word on the membrane
#   like   the legend whose height and stroke weight the new one takes
#          (same forms; measured on the scan before any change)
#   place  "row": centred where 'like' sits in its row (a neighbour's)
#          "below": centred between 'like' and the bottom of the key
#          "top": from the top of the legend replaced
#   align  "centre" (default), "left" or "right", on the legend replaced,
#          or ("over", key): centred over that key
#   lines  dict(text=...): set from the scan's letters ('glyphs')
#          dict(old=True): the replaced legend itself, as printed
#          either with size= (part of like's height, default 1)
#   gap    between lines, a part of like's height (default 0.5)
# 'glyphs': letter -> where on the scan it is printed: ("word", word,
# letter) on the membrane (words numbered as --list-words shows), ("key",
# key) its big character, ("red", key) its red legend.  So new legends
# match the print without a font.
ZX81 = dict(
    scan="zx81kb", keys=40,
    graphic_keys=set(range(0, 8)) | set(range(10, 16)) | set(range(20, 26)),
    # The scan is of a later ZX81 membrane (DELETE, ENTER); the ZX81 has
    # RUBOUT and NEW LINE.
    relabel=[dict(at=("key", 9, "red"), like=("key", 8, "red"), place="row",            # as GRAPHICS
                  lines=[dict(text="RUBOUT")]),
             dict(at=("key", 29, "black"), like=("key", 29, "red"), place="below",      # as FUNCTION
                  lines=[dict(text="NEW"), dict(text="LINE")])],
    glyphs={"R": ("word", 3, 0), "U": ("word", 3, 1),                   # RUN
            "O": ("word", 8, 1),                                        # POKE
            "T": ("word", 19, 0),                                       # TAB
            "N": ("word", 20, 0), "E": ("word", 20, 1), "W": ("word", 20, 2),   # NEW
            "L": ("word", 27, 0), "I": ("word", 27, 1),                 # LIST
            "B": ("word", 37, 1),                                       # ABS
            "P": ("word", 0, 0),                                        # PLOT
            "C": ("word", 11, 0),                                       # COS
            "A": ("word", 21, 1),                                       # SAVE
            "D": ("word", 22, 0),                                       # DIM
            "F": ("word", 23, 0),                                       # FOR
            "G": ("word", 24, 0),                                       # GOTO
            "Y": ("word", 30, 3),                                       # COPY
            "X": ("word", 47, 1),                                       # EXP
            "Z": ("key", 31),                                           # the Z key (no Z in the words)
            "/": ("red", 34)})                                          # the V key's
LAYOUTS = {
    "zx81kb": ZX81,
    # The ZX81 with a ZXpand: its keys' new legends (upstream's picture):
    # S ZXPAND over LPRINT, G CONFIG over LLIST, CAT/COPY above Z.
    "zx81zxpandkb": dict(ZX81, relabel=ZX81["relabel"] + [
        dict(at=("key", 21, "red"), like=("key", 21, "red"), place="top", align="right", gap=0.25,
             lines=[dict(text="ZXPAND"), dict(old=True, size=0.6)]),
        dict(at=("key", 24, "red"), like=("key", 24, "red"), place="top", align="right", gap=0.25,
             lines=[dict(text="CONFIG"), dict(old=True, size=0.6)]),
        dict(at=("word", 30, "words"), like=("word", 30, "words"), place="top", align=("over", 31),
             lines=[dict(text="CAT/COPY")])]),
}

UPSTREAM_COLOURS = ("#000000", "#fcfcfc", "#000000", "#fc0000", "#fcfcfc")  # membrane, keys, ink, red, words
Z = 3                   # the masks are cut from the scan enlarged this much (smooth edges)


# ------------------------------------------------------------------ helpers

def components(mask):
    """The 4-connected regions of boolean 'mask': dicts with their bounding
    box (x0, y0, x1, y1), pixel count n and pixels pts [(y, x) ...]."""
    h, w = mask.shape
    seen = np.zeros(mask.shape, bool)
    out = []
    for y, x in zip(*np.nonzero(mask)):
        if seen[y, x]:
            continue
        q = deque([(y, x)])
        seen[y, x] = True
        pts = []
        while q:
            cy, cx = q.popleft()
            pts.append((cy, cx))
            for ny, nx in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):
                if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    q.append((ny, nx))
        ys = [p[0] for p in pts]
        xs = [p[1] for p in pts]
        out.append(dict(x0=min(xs), y0=min(ys), x1=max(xs), y1=max(ys), n=len(pts), pts=pts))
    return out


def bbox(mask):
    """(x0, y0, x1, y1) of the set pixels of 'mask', or None."""
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return None
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())


def without_edge(mask):
    """'mask' without the regions touching its border (for a key's box: the
    membrane outside its rounded corners)."""
    m = mask.copy()
    h, w = m.shape
    for c in components(m):
        if c["x0"] == 0 or c["y0"] == 0 or c["x1"] == w - 1 or c["y1"] == h - 1:
            for y, x in c["pts"]:
                m[y, x] = False
    return m


def up(a):
    """'a' enlarged Z times, smoothly (bicubic)."""
    h, w = a.shape
    return np.asarray(Image.fromarray(a.astype(np.float32), "F").resize((w * Z, h * Z), Image.BICUBIC))


def upmask(m):
    """A region mask enlarged Z times (each pixel a ZxZ square)."""
    return np.repeat(np.repeat(m, Z, axis=0), Z, axis=1)


def potrace(mask, colour):
    """Traces boolean 'mask' (True = ink, Z times the scan's size); its SVG
    paths in scan pixels."""
    with tempfile.TemporaryDirectory() as d:
        src, dst = os.path.join(d, "m.pbm"), os.path.join(d, "m.svg")
        Image.fromarray(~mask).convert("1").save(src)          # PBM: black = set
        subprocess.run(["potrace", "-s", "-r", "72", "-t", str(12 * Z * Z), "-a", "1.1", "-O", "0.6",
                        "-C", colour, "-o", dst, src], check=True)
        with open(dst) as f:
            svg = f.read()
    g = re.search(r'<g transform="([^"]*)"[^>]*>(.*?)</g>', svg, re.S)
    return f'<g transform="scale({1 / Z:.6f}) {g.group(1)}" fill="{colour}" stroke="none">{g.group(2)}</g>'


def stroke(m):
    """The mean stroke width of the ink of 'm' (2 x area / outline)."""
    edges = (m[:, 1:] != m[:, :-1]).sum() + (m[1:, :] != m[:-1, :]).sum()
    return 2 * m.sum() / max(1, edges)


def strokes(masks):
    """The mean stroke width of several letters together."""
    area = sum(m.sum() for m in masks)
    edges = sum((np.pad(m, 1)[:, 1:] != np.pad(m, 1)[:, :-1]).sum() +
                (np.pad(m, 1)[1:, :] != np.pad(m, 1)[:-1, :]).sum() for m in masks)
    return 2 * area / max(1, edges)


def dilate(m):
    """'m' grown by one pixel (4 neighbours)."""
    g = m.copy()
    g[1:, :] |= m[:-1, :]
    g[:-1, :] |= m[1:, :]
    g[:, 1:] |= m[:, :-1]
    g[:, :-1] |= m[:, 1:]
    return g


def erode(m):
    """'m' shrunk by one pixel (4 neighbours)."""
    p = np.pad(m, 1)
    return p[1:-1, 1:-1] & p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]


def key_region(key, origin):
    """The inside of 'key' in the enlarged masks (no scanned key edge)."""
    ox, oy = origin
    return (slice((key["y0"] + 6 - oy) * Z, (key["y1"] - 5 - oy) * Z),
            slice((key["x0"] + 6 - ox) * Z, (key["x1"] - 5 - ox) * Z))


def word_region(box, origin):
    """Membrane word 'box' (scan pixels) in the enlarged masks, with a margin."""
    ox, oy = origin
    x0, y0, x1, y1 = box
    return (slice((y0 - oy) * Z - 2 * Z, (y1 - oy + 1) * Z + 2 * Z),
            slice((x0 - ox) * Z - 2 * Z, (x1 - ox + 1) * Z + 2 * Z))


def legend_box(mask, region):
    """(x0, y0, x1, y1) of the ink of 'mask' in 'region' (enlarged pixels)."""
    b = bbox(mask[region])
    if b is None:
        return None
    return (b[0] + region[1].start, b[1] + region[0].start, b[2] + region[1].start, b[3] + region[0].start)


def place_of(spec, keys, wordboxes, origin):
    """The enlarged-mask region and layer of a legend ("key", key, layer)
    or ("word", word, "words")."""
    if spec[0] == "key":
        return key_region(keys[spec[1]], origin), spec[2]
    return word_region(wordboxes[spec[1]], origin), "words"


def glyph(spec, src, keys, wordboxes, origin):
    """A letter printed on the scan (see LAYOUTS: glyphs), from the masks
    before any change: (its mask, its top below its line's letters' top,
    their height), enlarged pixels."""
    if spec[0] == "word":
        region = word_region(wordboxes[spec[1]], origin)
        box = src["words"][region]
        letters = []                            # x ranges of the letters, left to right
        for c in sorted(components(box), key=lambda c: c["x0"]):
            if c["n"] < 4 * Z * Z:
                continue
            if letters and c["x0"] <= letters[-1][1]:
                letters[-1][1] = max(letters[-1][1], c["x1"])
            else:
                letters.append([c["x0"], c["x1"]])
        lx0, lx1 = letters[spec[2]]
        m = box[:, lx0:lx1 + 1]
        ink = bbox(box)                         # the word's letters
    else:                                       # a key's big character or red legend
        m = src["black" if spec[0] == "key" else "red"][key_region(keys[spec[1]], origin)]
        ink = bbox(m)
    b = bbox(m)
    return m[b[1]:b[3] + 1, b[0]:b[2] + 1], b[1] - ink[1], ink[3] - ink[1] + 1


def scaled(m, s):
    """Boolean mask 'm' scaled by 's', smoothly."""
    img = Image.fromarray(m.astype(np.uint8) * 255).resize(
        (max(1, round(m.shape[1] * s)), max(1, round(m.shape[0] * s))), Image.LANCZOS)
    return np.asarray(img) > 127


def set_text(text, h, weight, src, glyphs, keys, wordboxes, origin):
    """'text' from the scan's letters, 'h' high and of stroke 'weight':
    [[mask, top offset], ...].  The letters come from words of other sizes
    and weights (the membrane's print lighter, the keys' bold): each pixel
    of thickening or thinning changes the height by two, so they start
    that much smaller or larger."""
    best = None
    for grow in (0, 1, -1, 2, -2, 3, -3, 4, -4, 5, 6):
        parts = []
        for ch in text:
            m, dy, wh = glyph(glyphs[ch], src, keys, wordboxes, origin)
            s = (h - 2 * grow) / wh
            parts.append([scaled(m, s), dy * s])
        for _ in range(abs(grow)):
            parts = [[dilate(np.pad(p, 1)), dy - 1] if grow > 0 else [erode(p), dy] for p, dy in parts]
        error = abs(strokes([p for p, _ in parts]) - weight)
        if best is None or error < best[0] - 0.5:
            best = (error, parts, grow)
    return best[1]


def relabel(rl, keys, masks, src, wordboxes, glyphs, origin):
    """Replaces a legend with rl["lines"] (see LAYOUTS: relabel)."""
    region, layer = place_of(rl["at"], keys, wordboxes, origin)
    mask = masks[layer]
    old = legend_box(src[layer], region)        # the scan's legend there
    if old is None:
        sys.exit(f"{rl['at']}: no legend to replace")
    old_ink = src[layer][old[1]:old[3] + 1, old[0]:old[2] + 1]
    like_region, like_layer = place_of(rl["like"], keys, wordboxes, origin)
    like = legend_box(src[like_layer], like_region)
    h = like[3] - like[1] + 1                   # the letters' height
    weight = stroke(src[like_layer][like_region])
    mask[region] = False

    lines = []                                  # [[mask, top offset], ...] per line, and its height
    for line in rl["lines"]:
        size = line.get("size", 1.0)
        if line.get("old"):
            lines.append(([[scaled(old_ink, size), 0]], h * size))
        else:
            lines.append((set_text(line["text"], h * size, weight * size, src, glyphs, keys,
                                   wordboxes, origin), h * size))
    gap = h * rl.get("gap", 0.5)
    block = sum(lh for _, lh in lines) + gap * (len(lines) - 1)
    place = rl.get("place", "row")
    if place == "top":
        top = old[1]
    elif place == "below":                      # between 'like' and the key's bottom
        top = (like[3] + region[0].stop) / 2 - block / 2
    else:                                       # centred where 'like' sits
        top = (like[1] + like[3] + 1) / 2 - block / 2
    align = rl.get("align", "centre")
    for parts, lh in lines:
        letter_gap = 0.12 * lh
        width = sum(p.shape[1] for p, _ in parts) + letter_gap * (len(parts) - 1)
        if isinstance(align, tuple):            # centred over a key
            k = keys[align[1]]
            x = ((k["x0"] + k["x1"] + 1) / 2 - origin[0]) * Z - width / 2
        else:
            x = {"left": old[0], "right": old[2] + 1 - width}.get(align, (old[0] + old[2] + 1) / 2 - width / 2)
        for p, dy in parts:
            py, px = int(round(top + dy)), int(round(x))
            mask[py:py + p.shape[0], px:px + p.shape[1]] |= p
            x += p.shape[1] + letter_gap
        top += lh + gap


def hexcolour(pixels):
    """The median colour of 'pixels' (N x 3) as #rrggbb."""
    return "#%02x%02x%02x" % tuple(int(v) for v in np.median(pixels, axis=0))


# ------------------------------------------------------------ the pictures

def upstream_picture(name):
    """Picture 'name' of src/Keyboard_.dfm as an RGB array."""
    with open(os.path.join(ROOT, "src", "Keyboard_.dfm"), encoding="latin-1") as f:
        dfm = f.read()
    m = re.search(r"object " + re.escape(name) + r": TImage.*?Picture\.Data = \{(.*?)\}", dfm, re.S)
    if not m:
        sys.exit(f"{name}: no such picture in src/Keyboard_.dfm")
    data = bytes.fromhex(re.sub(r"\s", "", m.group(1)))
    cls = data[1:1 + data[0]].decode()
    body = data[1 + data[0]:]
    if cls == "TBitmap":
        body = body[4:]                                         # its length
    return np.asarray(Image.open(io.BytesIO(body)).convert("RGB"))


def upstream_blocks(a, graphic_keys):
    """The graphics block of each key in 'graphic_keys' in upstream picture
    'a': {key index: boolean pattern}.  Keys are its large light regions in
    reading order; a block is the black right of the key's character."""
    lum = a.mean(axis=2)
    keys = [c for c in components(lum > 200) if c["n"] > 300]
    keys.sort(key=lambda k: (k["y0"] // 30, k["x0"]))
    blocks = {}
    for i in graphic_keys:
        k = keys[i]
        m = without_edge(np.all(a[k["y0"]:k["y1"] + 1, k["x0"]:k["x1"] + 1] == 0, axis=2))
        cols = np.nonzero(m.any(axis=0))[0]
        gaps = [cols[j] for j in range(len(cols) - 1) if cols[j + 1] > cols[j] + 2]
        g = m[:, (gaps[-1] + 1 if gaps else 0):]
        b = bbox(g)
        blocks[i] = g[b[1]:b[3] + 1, b[0]:b[2] + 1]
    return blocks


# ------------------------------------------------------------------ tracing

def trace(name, scan_colours=False):
    """Picture NAME traced from its scan (LAYOUTS); the SVG's text."""
    layout = LAYOUTS.get(name)
    if layout is None:
        sys.exit(f"{name}: no layout in LAYOUTS (kbtrace.py): add one")
    a = np.asarray(Image.open(os.path.join(ROOT, "tools", "keyboards", "scans", layout["scan"] + ".png")).convert("RGBA"))
    rgb, alpha = a[..., :3].astype(int), a[..., 3].astype(int)
    lum = rgb.mean(axis=2)
    redness = rgb[..., 0] - (rgb[..., 1] + rgb[..., 2]) / 2
    H, W = lum.shape

    # Keys: the large light regions (with any red on them)
    light = (lum > 120) & (alpha > 200) | (rgb[..., 0] > 120) & (redness > 60)
    keys = [c for c in components(light) if c["n"] > 2500]
    keys.sort(key=lambda k: ((k["y0"] + k["y1"]) // 2 // 100, k["x0"]))
    if len(keys) != layout["keys"]:
        sys.exit(f"{name}: {len(keys)} keys found in the scan, {layout['keys']} expected")

    # Crop: the keys and the words above and below them, nothing more.
    kx0, kx1 = min(k["x0"] for k in keys), max(k["x1"] for k in keys)
    ky0, ky1 = min(k["y0"] for k in keys), max(k["y1"] for k in keys)
    cx0, cy0, cx1, cy1 = max(0, kx0 - 45), max(0, ky0 - 45), min(W, kx1 + 46), min(H, ky1 + 62)
    area = np.zeros(lum.shape, bool)
    area[cy0:cy1, cx0:cx1] = True

    # Clean keys: one size (the median) at each scanned key's centre.
    kw = int(np.median([k["x1"] - k["x0"] + 1 for k in keys]))
    kh = int(np.median([k["y1"] - k["y0"] + 1 for k in keys]))
    inkey = np.zeros(lum.shape, bool)
    interior = np.zeros(lum.shape, bool)        # well inside the keys: no scanned key edge
    for k in keys:
        inkey[k["y0"]:k["y1"] + 1, k["x0"]:k["x1"] + 1] = True
        interior[k["y0"] + 6:k["y1"] - 5, k["x0"] + 6:k["x1"] - 5] = True

    if scan_colours:
        keylum = np.median(lum[interior])
        r = interior & (redness > 40)
        w = area & ~inkey & (alpha > 200) & (lum > 90)
        colours = (hexcolour(rgb[area & ~inkey & (alpha > 200) & (lum < 40)]),
                   hexcolour(rgb[interior & (lum > keylum - 15) & (np.abs(redness) < 25)]),
                   hexcolour(rgb[interior & (lum < 45) & (redness < 20)]),
                   hexcolour(rgb[r & (redness > np.percentile(redness[r], 60))]),
                   hexcolour(rgb[w & (lum > np.percentile(lum[w], 60))]))
    else:
        colours = UPSTREAM_COLOURS
    c_bg, c_key, c_ink, c_red, c_words = colours

    # Red legends: thin strokes print faintly, so each key's red is cut
    # halfway up its own strength.
    red_cut = np.full(lum.shape, 1e9, np.float32)
    for k in keys:
        sl = (slice(k["y0"] + 6, k["y1"] - 5), slice(k["x0"] + 6, k["x1"] - 5))
        r = redness[sl]
        if (r > 40).sum() > 20:
            red_cut[sl] = max(35, np.percentile(r[r > 40], 95) / 2)

    # Graphics blocks: upstream's patterns in the boxes the scan shows (the
    # largest dark region in the lower right of the key).
    black = (lum < 104) & interior & (redness < 30)
    patterns = upstream_blocks(upstream_picture(name), layout["graphic_keys"])
    blocks = []
    for i in sorted(layout["graphic_keys"]):
        k = keys[i]
        x0, y0 = k["x0"] + (k["x1"] - k["x0"]) // 2, k["y0"] + (k["y1"] - k["y0"]) * 35 // 100
        c = max(components(black[y0:k["y1"] + 1, x0:k["x1"] + 1]),
                key=lambda c: (c["x1"] - c["x0"]) * (c["y1"] - c["y0"]))
        blocks.append(((x0 + c["x0"], y0 + c["y0"], x0 + c["x1"] + 1, y0 + c["y1"] + 1), patterns[i]))

    # The light words on the membrane, printed more or less brightly: each
    # word, found with a low threshold, is cut halfway between the membrane
    # and its own brightness.  The keys' soft scanned edges are not words.
    nearkey = inkey.copy()
    for d in range(1, 6):
        nearkey[d:, :] |= inkey[:-d, :]
        nearkey[:-d, :] |= inkey[d:, :]
        nearkey[:, d:] |= inkey[:, :-d]
        nearkey[:, :-d] |= inkey[:, d:]
    seeds = (lum > 55) & (alpha > 200) & ~nearkey & area
    grown = seeds.copy()                        # letters of a word together
    for d in range(1, 9):
        grown[:, d:] |= seeds[:, :-d]
        grown[:, :-d] |= seeds[:, d:]
    for d in range(1, 4):
        grown[d:, :] |= grown[:-d, :]
    word_cut = np.full(lum.shape, 1e9, np.float32)
    wordboxes = []                              # (x0, y0, x1, y1) in reading order
    for c in components(grown):
        if (c["n"] < 60 or c["y1"] - c["y0"] < 12 or c["x0"] <= cx0 or c["x1"] >= cx1 - 1
                or c["y0"] <= cy0 or c["y1"] >= cy1 - 1):
            continue                            # specks of texture, the membrane's edge
        sl = (slice(c["y0"] - 2, c["y1"] + 3), slice(c["x0"] - 2, c["x1"] + 3))
        peak = np.percentile(lum[sl][seeds[sl]], 95)
        word_cut[sl] = np.minimum(word_cut[sl], 20 + 0.42 * (peak - 20))
        wordboxes.append((c["x0"], c["y0"], c["x1"], c["y1"]))
    word_cut[nearkey] = 1e9
    wordboxes.sort(key=lambda b: ((b[1] + b[3]) // 2 // 40, b[0]))
    if "--list-words" in sys.argv:
        for i, b in enumerate(wordboxes):
            print(f"word {i:2d}: x={b[0]:4d} y={b[1]:3d} w={b[2] - b[0] + 1:3d} h={b[3] - b[1] + 1:2d}")
        for i, k in enumerate(keys):
            print(f"key {i:2d}: x={k['x0']:4d} y={k['y0']:3d}")

    # The masks, cut from the enlarged scan, and the SVG.
    crop = (slice(cy0, cy1), slice(cx0, cx1))
    no_block = np.ones(lum.shape, bool)          # the blocks are drawn, not traced
    for (gx0, gy0, gx1, gy1), _ in blocks:
        no_block[gy0 - 3:gy1 + 3, gx0 - 3:gx1 + 3] = False
    L, R = up(lum[crop]), up(redness[crop])
    words = L > upmask(word_cut[crop])
    red_ink = R > upmask(red_cut[crop])
    black_ink = (L < 104) & (R < 30) & upmask((interior & no_block)[crop])
    masks = {"red": red_ink, "black": black_ink, "words": words}
    src = {k: m.copy() for k, m in masks.items()}   # letters and sizes come from the scan as printed
    for rl in layout.get("relabel", []):
        relabel(rl, keys, masks, src, wordboxes, layout["glyphs"], (cx0, cy0))

    vw, ch = cx1 - cx0, cy1 - cy0
    vh = vw * 223 / 505                         # upstream's picture shape
    pad = (vh - ch) / 2
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 {-pad:.1f} {vw} {vh:.1f}" '
           f'width="{vw}" height="{vh:.0f}">',
           f"<!-- {name}: traced from tools/keyboards/scans/{layout['scan']}.png by tools/keyboards/kbtrace.py -->",
           f'<rect y="{-pad:.1f}" width="{vw}" height="{vh:.1f}" fill="{c_bg}"/>']
    for k in keys:
        x = (k["x0"] + k["x1"] + 1) / 2 - kw / 2 - cx0
        y = (k["y0"] + k["y1"] + 1) / 2 - kh / 2 - cy0
        out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{kw}" height="{kh}" rx="11" fill="{c_key}"/>')
    out.append(potrace(words, c_words))
    out.append(potrace(red_ink, c_red))
    out.append(potrace(black_ink, c_ink))
    for (gx0, gy0, gx1, gy1), g in blocks:
        # one path per block: separate rectangles would show seams
        ph, pw = g.shape
        sx, sy = (gx1 - gx0) / pw, (gy1 - gy0) / ph
        d = []
        for y in range(ph):
            x = 0
            while x < pw:
                if g[y, x]:
                    s0 = x
                    while x < pw and g[y, x]:
                        x += 1
                    d.append(f"M{gx0 - cx0 + s0 * sx:.2f},{gy0 - cy0 + y * sy:.2f}h{(x - s0) * sx:.2f}"
                             f"v{sy:.2f}h{-(x - s0) * sx:.2f}z")
                else:
                    x += 1
        out.append(f'<path d="{"".join(d)}" fill="{c_ink}"/>')
    out.append("</svg>")
    return "\n".join(out) + "\n"


def main():
    """Traces the picture named on the command line; usage on bad arguments."""
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        sys.exit(__doc__)
    name = args[0]
    svg = trace(name, "--scan-colours" in sys.argv)
    dst = os.path.join(ROOT, "port", "resources", "keyboards", name + ".svg")
    with open(dst, "w") as f:
        f.write(svg)
    print(f"{dst}: {len(svg)} bytes")


if __name__ == "__main__":
    main()
