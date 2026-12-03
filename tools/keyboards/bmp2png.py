#!/usr/bin/env python3
"""Makes PNGs of upstream's keyboard-map pictures (the .bmp pictures in
src/Keyboard_.dfm, src/Keypad_.dfm and the ZX80 functions strip in
src/KeyboardFunctions_.dfm).

usage: bmp2png.py [--all] [NAME ...]

Each picture NAME becomes tools/keyboards/png/NAME.png (the copy to edit
by hand) and port/resources/keyboards/NAME.png (the one compiled into the
program).  Upstream's pictures are 505x223 pixel art (the keypads 150x223);
they are enlarged four times with Scale2x (as the program did when showing
them large): sharp edges, rounded letters, and smooth when scaled down.

With no NAME, every picture that has no PNG in port/resources/keyboards
yet (one traced from a scan, kbtrace.py, is never overwritten); --all
redoes them all, traced ones included (upstream's pictures again).
"""

import io
import os
import struct
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from dfm2cpp import load_dfm  # noqa: E402

FORMS = ("Keyboard_.dfm", "Keypad_.dfm", "KeyboardFunctions_.dfm")


def pictures():
    """name -> .bmp bytes, for every TImage of the keyboard forms."""
    found = {}

    def walk(o):
        if o.cls == "TImage" and "Picture.Data" in o.props:
            data = o.props["Picture.Data"][1]
            data = bytes.fromhex(data) if isinstance(data, str) else bytes(data)
            n = data[0]
            assert data[1:1 + n] == b"TBitmap", o.name
            size = struct.unpack_from("<I", data, 1 + n)[0]
            found[o.name] = data[5 + n:5 + n + size]
        for c in o.children:
            walk(c)

    for form in FORMS:
        walk(load_dfm(os.path.join(ROOT, "src", form)))
    return found


def bmp_image(bmp):
    """A .bmp as an RGB image.  Delphi stores only the palette entries in
    use (biClrUsed) but may leave the file header's offset as for a full
    palette: recompute it, as the program does."""
    bmp = bytearray(bmp)
    info, bpp = struct.unpack_from("<I", bmp, 14)[0], struct.unpack_from("<H", bmp, 28)[0]
    colours = struct.unpack_from("<I", bmp, 46)[0] or (1 << bpp if bpp <= 8 else 0)
    struct.pack_into("<II", bmp, 2, len(bmp), 0)
    struct.pack_into("<I", bmp, 10, 14 + info + 4 * colours)
    return Image.open(io.BytesIO(bytes(bmp))).convert("RGB")


def scale2x(a):
    """Scale2x (AdvMAME2x) of an HxWx3 array."""
    p = np.pad(a, ((1, 1), (1, 1), (0, 0)), mode="edge")
    e = p[1:-1, 1:-1]
    b, h = p[:-2, 1:-1], p[2:, 1:-1]
    d, f = p[1:-1, :-2], p[1:-1, 2:]
    eq = lambda x, y: np.all(x == y, axis=2)[..., None]  # noqa: E731
    ok = ~eq(b, h) & ~eq(d, f)
    e0 = np.where(ok & eq(d, b), d, e)
    e1 = np.where(ok & eq(b, f), f, e)
    e2 = np.where(ok & eq(d, h), d, e)
    e3 = np.where(ok & eq(h, f), f, e)
    out = np.empty((a.shape[0] * 2, a.shape[1] * 2, 3), a.dtype)
    out[0::2, 0::2], out[0::2, 1::2] = e0, e1
    out[1::2, 0::2], out[1::2, 1::2] = e2, e3
    return out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    every = "--all" in sys.argv
    pics = pictures()
    unknown = [a for a in args if a not in pics]
    if unknown:
        sys.exit(f"no such picture: {' '.join(unknown)}\n\n{__doc__}")
    port = os.path.join(ROOT, "port", "resources", "keyboards")
    copy = os.path.join(HERE, "png")
    os.makedirs(copy, exist_ok=True)
    for name in args or sorted(pics):
        dst = os.path.join(port, name + ".png")
        if not args and not every and os.path.exists(dst):
            continue
        a = np.asarray(bmp_image(pics[name]))
        a = scale2x(scale2x(a))
        img = Image.fromarray(a)
        for path in (dst, os.path.join(copy, name + ".png")):
            img.save(path, optimize=True)
        print(f"{dst}: {img.size[0]}x{img.size[1]}, {os.path.getsize(dst)} bytes")


if __name__ == "__main__":
    main()
