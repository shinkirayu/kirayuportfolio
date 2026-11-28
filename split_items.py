"""Cuts separate pieces out of the items Gemini painted on your table (parts/source/items_paint_raw.png).

  python split_items.py preview          writes parts/source/split_preview.png with a room-pixel grid
  python split_items.py                  writes parts/<name>.png for every entry in PIECES and adds them to layout.json
Each piece is the painted object inside its outline (room pixels); the table itself is never taken.
"""
import json
import sys
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import binary_dilation, label

sys.path.insert(0, ".")
from items_paint import BOX, blockouts                    # noqa: E402  same guide the painting was made from

# name: outline in room pixels. Pieces claim their pixels in this order (front-most first), so where two outlines
# overlap the pixel goes to the thing in front.
PIECES = {
    "bmo": [(40, 495), (130, 495), (130, 580), (40, 580)],
    "mug": [(195, 528), (245, 528), (245, 570), (195, 570)],
    "mouse": [(316, 527), (321, 523), (330, 522), (338, 524), (343, 529), (342, 535), (336, 539), (325, 540), (318, 537), (315, 532)],
    "keyboard": [(218, 534), (300, 524), (318, 528), (316, 547), (246, 565), (218, 560)],   # the keys, claimed first
    "desk_microphone": [(395, 460), (440, 460), (440, 535), (395, 535)],
    "monitor_display": [(95, 410), (300, 410), (300, 530), (235, 537), (235, 552), (160, 552), (160, 540), (95, 540)],
    "pc": [(290, 410), (400, 410), (400, 540), (290, 540)],
}
DRAW_ORDER = ["pc", "monitor_display", "keyboard", "desk_microphone", "mouse", "mug", "bmo"]   # back to front
MOVE = {"pc": (-32, 0)}                                    # the PC slid left into the corner, behind the monitor's end
KEEP_CURRENT = []                                          # pieces you already have that stay as they are
NO_MAT = True                                              # take the desk mat out from under the keyboard


def painted():
    guide, table = blockouts()
    g, t = np.asarray(guide, float) / 255, np.asarray(table, float) / 255
    blocks = np.abs(g - t).sum(-1) > 0.05
    near = binary_dilation(blocks, iterations=4)
    paint = np.asarray(Image.open("parts/source/items_paint_raw.png").convert("RGB").resize(BOX[2:], Image.LANCZOS), float) / 255
    magenta = np.abs(paint - np.array([1, 0, 1])).sum(-1) < 0.45
    off_table = np.abs(t - np.array([1, 0, 1])).sum(-1) < 0.1
    diff = np.abs(paint - t).sum(-1)
    keep = ~magenta & (off_table | (near & (blocks | (diff > 0.25))) | (diff > 0.7))
    rows = np.arange(t.shape[0])[:, None]
    first = np.where(off_table, t.shape[0], rows).min(0)
    keep &= (rows <= first[None, :] + 28) & (first[None, :] < t.shape[0])
    pinkish = (paint[..., 0] > 0.55) & (paint[..., 2] > 0.55) & (paint[..., 1] < 0.42)
    keep &= ~(pinkish & binary_dilation(magenta, iterations=2))
    return paint, keep


paint, keep = painted()
if sys.argv[1:] == ["preview"]:
    im = Image.new("RGB", BOX[2:], (40, 40, 40))
    im.paste(Image.fromarray((paint * 255).astype(np.uint8)), mask=Image.fromarray((keep * 255).astype(np.uint8)))
    im = im.resize((BOX[2] * 3, BOX[3] * 3), Image.NEAREST)
    d = ImageDraw.Draw(im)
    for x in range(0, BOX[2], 20):
        d.line([(x * 3, 0), (x * 3, im.height)], fill=(90, 90, 90) if (BOX[0] + x) % 100 else (200, 200, 0))
        if (BOX[0] + x) % 100 == 0:
            d.text((x * 3 + 2, 2), str(BOX[0] + x), fill=(255, 255, 0))
    for y in range(0, BOX[3], 20):
        d.line([(0, y * 3), (im.width, y * 3)], fill=(90, 90, 90) if (BOX[1] + y) % 100 else (200, 200, 0))
        if (BOX[1] + y) % 100 == 0:
            d.text((2, y * 3 + 2), str(BOX[1] + y), fill=(255, 255, 0))
    im.save("parts/source/split_preview.png")
    sys.exit("wrote parts/source/split_preview.png")

layout = json.load(open("layout.json", encoding="utf-8"))
current = {p["name"]: p for p in layout["pieces"]}
pieces = [current["desk"]]
claimed = np.zeros_like(keep)
made = {}
for name, outline in PIECES.items():
    m = Image.new("L", BOX[2:])
    ImageDraw.Draw(m).polygon([(x - BOX[0], y - BOX[1]) for x, y in outline], fill=255)
    mine = keep & (np.asarray(m) > 0) & ~claimed
    blobs, _ = label(mine)
    sizes = np.bincount(blobs.ravel()); sizes[0] = 0
    claimed |= mine
    if NO_MAT:                                             # the dark red desk mat is left out of every piece
        r, g, b = paint[..., 0], paint[..., 1], paint[..., 2]
        low = np.arange(paint.shape[0])[:, None] + BOX[1] >= 520
        mat = (r - g > 0.07) & (r - b > -0.02) & (paint.mean(-1) < 0.38) & low
        if name != "mouse":                                # the mouse has its own snug outline instead
            mine &= ~mat
    blobs, _ = label(mine)                                 # drop specks and loose bits
    sizes = np.bincount(blobs.ravel()); sizes[0] = 0
    mine &= sizes[blobs] >= max(12, sizes.max() * 0.03)
    im = Image.fromarray((np.dstack([paint, mine]) * 255).astype(np.uint8), "RGBA")
    x0, y0, x1, y1 = im.getbbox()
    im.crop((x0, y0, x1, y1)).save(f"parts/{name}.png")
    made[name] = {"name": name, "file": f"{name}.png", "x": BOX[0] + x0, "y": BOX[1] + y0}
    print(f"parts/{name}.png at {BOX[0] + x0},{BOX[1] + y0}")
for name, (dx, dy) in MOVE.items():
    made[name]["x"] += dx
    made[name]["y"] += dy
pieces += [made[n] for n in DRAW_ORDER]
pieces += [current[n] for n in KEEP_CURRENT if n in current]
pieces += [current["chair"]] if "chair" in current else []
layout["pieces"] = pieces
json.dump(layout, open("layout.json", "w", encoding="utf-8"), indent=2)
print("layout:", ", ".join(p["name"] for p in pieces))
