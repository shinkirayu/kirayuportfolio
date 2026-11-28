"""Turns a sprite drawn on magenta into a room piece.

  python cutout.py <source.png> <name> <width> <left> <bottom>
Saves parts/<name>.png (transparent, scaled to <width>) and adds/updates it in layout.json with its bottom-left
corner at (<left>, <bottom>) in room pixels. Then run compose.py and render.py.

  python cutout.py <source.png> <name> --box <box.json>
Same, but the source covers the room box in <box.json> (from guide_desk.py), so it goes back exactly where it was.
Add `--clip "x,y x,y ..."` to keep only that outline (in pixels of a 2155-wide preview of the source),
`--shift dx dy` to nudge the piece afterwards. Green backgrounds work the same as magenta.
Add `--mask <blockout.png> <blockout.json>` to drop anything painted outside the guide's own shape.
"""
import json
import sys
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import binary_dilation, label

source, name = sys.argv[1:3]
box = json.load(open(sys.argv[4]))["box"] if sys.argv[3] == "--box" else None
if not box:
    width, left, bottom = map(int, sys.argv[3:6])
spr = np.asarray(Image.open(source).convert("RGB"), float) / 255
r, g, b = spr[..., 0], spr[..., 1], spr[..., 2]
background = np.abs(spr - spr[3, 3]).sum(-1) < 0.15              # the corner's exact magenta only: pink-purple lights survive
fringe = binary_dilation(background, iterations=2) & (r > g * 1.8) & (b > g * 1.8) & (spr.mean(-1) > 0.22)
if spr[3, 3, 1] > spr[3, 3, 0]:                                  # green background
    background = np.abs(spr - spr[3, 3]).sum(-1) < 0.35
    fringe = binary_dilation(background, iterations=3) & (g > r * 1.3) & (g > b * 1.3) & (g > 0.25)
clear = background | fringe
if "--clip" in sys.argv:
    k = spr.shape[1] / 2155
    m = Image.new("L", (spr.shape[1], spr.shape[0]))
    points = [tuple(float(v) * k for v in p.split(",")) for p in sys.argv[sys.argv.index("--clip") + 1].split()]
    ImageDraw.Draw(m).polygon(points, fill=255)
    clear |= np.asarray(m) == 0
if "--mask" in sys.argv:                                         # keep only what lies on the guide's shape
    i = sys.argv.index("--mask")
    guide, at = Image.open(sys.argv[i + 1]).getchannel("A"), json.load(open(sys.argv[i + 2]))
    shape = Image.new("L", (box[2], box[3]))
    shape.paste(guide, (at["x"] - box[0], at["y"] - box[1]))
    shape = np.asarray(shape.resize((spr.shape[1], spr.shape[0]), Image.NEAREST)) > 127
    clear |= ~binary_dilation(shape, iterations=3)
if "--strip-magenta" in sys.argv:                                # for sprites with no pink of their own
    clear |= (r - g > 0.16) & (b - g > 0.16)
if "--strip-green" in sys.argv:                                  # for sprites with no green of their own
    clear |= (g - r > 0.07) & (g - b > 0.07)
blobs, _ = label(~clear)                                         # drop stray specks the model leaves in the background
clear |= np.bincount(blobs.ravel())[blobs] < 150
ys, xs = np.nonzero(~clear)
if box:                                                          # keep the position inside the source picture
    scale = box[2] / spr.shape[1]
    width = round((xs.max() + 1 - xs.min()) * scale)
    left, bottom = box[0] + round(xs.min() * scale), box[1] + round((ys.max() + 1) * scale)
spr, clear = spr[ys.min():ys.max() + 1, xs.min():xs.max() + 1], clear[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
h = round(spr.shape[0] * width / spr.shape[1])
spr = np.where(clear[..., None], 0, spr)                         # no magenta left to bleed into the edges
rgba = Image.fromarray((np.dstack([spr, ~clear]) * 255).astype(np.uint8), "RGBA").resize((width, h), Image.LANCZOS)
a = np.asarray(rgba)
Image.fromarray(np.dstack([a[..., :3], np.where(a[..., 3] > 127, 255, 0)]).astype(np.uint8), "RGBA").save(f"parts/{name}.png")

layout = json.load(open("layout.json", encoding="utf-8"))
if "--shift" in sys.argv:
    i = sys.argv.index("--shift")
    left, bottom = left + int(sys.argv[i + 1]), bottom + int(sys.argv[i + 2])
piece = {"name": name, "file": f"{name}.png", "x": left, "y": bottom - h}
layout["pieces"] = [p for p in layout["pieces"] if p.get("name") != name] + [piece]
json.dump(layout, open("layout.json", "w", encoding="utf-8"), indent=2)
print(f"parts/{name}.png {width}x{h} at x={left}, y={bottom - h}")
