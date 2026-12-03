#!/usr/bin/env python3
"""tv_icons.py - draws the TV Emulation dialog's six icons (Options > TV
Emulation, src/Artifacts_.dfm), one above each slider.

usage: tools/pictures/tv_icons.py

Each icon is a small television (antennas, a grey cabinet, a dark screen)
with the slider's subject on its screen: brightness (a sun), contrast (a
half-filled circle), colour (red, green and blue light mixing), noise
(static), ghosting (a shape with fading echoes to its right) and scan
lines.  Writes tools/pictures/svg/Artifacts.ImageN.svg, drawn with
rsvg-convert as port/resources/pictures/Artifacts.ImageN.png, 112 pixels
square (four times the dialog's 28: the program shows it at 28 times the
font scale), with a copy in tools/pictures.  Needs rsvg-convert.
"""

import math
import os
import random
import shutil
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))

# The screen: x 18..94, y 30..94 of the 112-unit icon.
SX, SY, SW, SH = 18, 30, 76, 64
CX, CY = SX + SW / 2, SY + SH / 2


def tv(screen):
    """The television around 'screen' (SVG drawn clipped to the screen)."""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 112 112" width="112" height="112">
<defs><clipPath id="screen"><rect x="{SX}" y="{SY}" width="{SW}" height="{SH}" rx="9"/></clipPath></defs>
<g stroke="#5b6270" stroke-width="5" stroke-linecap="round">
  <line x1="36" y1="5" x2="54" y2="20"/><line x1="78" y1="5" x2="58" y2="20"/>
</g>
<rect x="6" y="19" width="100" height="87" rx="15" fill="#5b6270"/>
<rect x="9" y="22" width="94" height="81" rx="12" fill="#717887"/>
<rect x="{SX}" y="{SY}" width="{SW}" height="{SH}" rx="9" fill="#10141c"/>
<g clip-path="url(#screen)">
{screen}
</g>
<rect x="{SX}" y="{SY}" width="{SW}" height="{SH}" rx="9" fill="none" stroke="#2b303a" stroke-width="3"/>
</svg>
"""


def brightness():
    rays = []
    for i in range(8):
        a = i * math.pi / 4
        rays.append(f'<line x1="{CX + 17 * math.cos(a):.1f}" y1="{CY + 17 * math.sin(a):.1f}" '
                    f'x2="{CX + 26 * math.cos(a):.1f}" y2="{CY + 26 * math.sin(a):.1f}"/>')
    return (f'<g stroke="#ffd23f" stroke-width="6" stroke-linecap="round">{"".join(rays)}</g>'
            f'<circle cx="{CX}" cy="{CY}" r="11" fill="#ffd23f"/>')


def contrast():
    r = 22
    return (f'<circle cx="{CX}" cy="{CY}" r="{r}" fill="#10141c" stroke="#ffffff" stroke-width="5"/>'
            f'<path d="M {CX} {CY - r} A {r} {r} 0 0 1 {CX} {CY + r} Z" fill="#ffffff"/>')


def colour():
    r, d = 15, 10
    spots = [("#ff2a2a", CX, CY - d), ("#2aff4a", CX - d * 0.95, CY + d * 0.6),
             ("#3a5bff", CX + d * 0.95, CY + d * 0.6)]
    return ('<g style="mix-blend-mode:screen">' + "".join(
        f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{c}" style="mix-blend-mode:screen"/>'
        for c, x, y in spots) + "</g>")


def noise():
    rnd = random.Random(81)
    cells = []
    step = 4
    for y in range(SY, SY + SH, step):
        for x in range(SX, SX + SW, step):
            v = rnd.random()
            if v > 0.45:
                g = int(90 + 165 * rnd.random())
                cells.append(f'<rect x="{x}" y="{y}" width="{step}" height="{step}" fill="rgb({g},{g},{g})"/>')
    return "".join(cells)


def ghosting():
    shape = lambda dx, o: (f'<rect x="{CX - 22 + dx}" y="{CY - 15}" width="18" height="30" rx="4" '  # noqa: E731
                           f'fill="#ffffff" fill-opacity="{o}"/>')
    return shape(30, 0.18) + shape(15, 0.4) + shape(0, 1)


def scanlines():
    lines = [f'<rect x="{SX}" y="{SY}" width="{SW}" height="{SH}" fill="#c9d3e3"/>']
    for y in range(SY + 2, SY + SH, 8):
        lines.append(f'<rect x="{SX}" y="{y}" width="{SW}" height="4" fill="#10141c"/>')
    return "".join(lines)


ICONS = {               # the dialog's picture above each slider
    "Image2": brightness,
    "Image3": contrast,
    "Image1": colour,
    "Image4": noise,
    "Image5": ghosting,
    "Image6": scanlines,
}


def main():
    for image, draw in ICONS.items():
        name = f"Artifacts.{image}"
        svg = os.path.join(HERE, "svg", name + ".svg")
        os.makedirs(os.path.dirname(svg), exist_ok=True)
        with open(svg, "w") as f:
            f.write(tv(draw()))
        dst = os.path.join(ROOT, "port", "resources", "pictures", name + ".png")
        subprocess.run(["rsvg-convert", "-o", dst, svg], check=True)
        shutil.copyfile(dst, os.path.join(HERE, name + ".png"))
        print(f"{dst} ({draw.__name__})")


if __name__ == "__main__":
    main()
