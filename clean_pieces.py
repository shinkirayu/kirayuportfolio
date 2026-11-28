"""Clean keyboard and chair, drawn on the page's pixel grid (1 art pixel = 2 room pixels).

  python clean_pieces.py && python compose.py && python render.py
Keyboard: drawn from the room's camera (same as make_desk.py), so it lies exactly on the table.
Chair: the model's drawing (parts/source/chair_crisp_raw.png) reduced to flat colours with one outline.
"""
import json
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import binary_dilation, binary_erosion, label

W, H = 836, 470
layout = json.load(open("layout.json", encoding="utf-8"))
piece = {p["name"]: p for p in layout["pieces"]}


# ---------------------------------------------------------------- keyboard
def page(X, height, s):
    """Room camera -> page pixels. X across the desk, height above the floor datum, s nearness (as make_desk.P)."""
    return ((913 + X * s) / 2, (410 + height * s) / 2)


BACK, FRONT, NEAR, FAR, TOP = -560, -503, 1.35, 1.22, 113        # long sides run in s, short ends in X (level)
RAISE_BACK, RAISE_FRONT = 6, 4                                     # lies flat on the table, back a touch higher


def at(u, v, down=0):
    """u: near end -> far end, v: back edge -> front edge."""
    x, y = page(BACK + (FRONT - BACK) * v, TOP - (RAISE_BACK + (RAISE_FRONT - RAISE_BACK) * v), NEAR + (FAR - NEAR) * u)
    return (x, y + down)


S = 8                                                              # draw 8x large, then take clean pixels
INK, CASE, RIM, SIDE = (9, 8, 12), (46, 43, 54), (128, 130, 142), (28, 25, 34)
CAP, CAPLIT = (82, 80, 94), (178, 180, 192)
im = Image.new("RGBA", (W * S, H * S))
d = ImageDraw.Draw(im)
poly = lambda pts, fill: d.polygon([(x * S, y * S) for x, y in pts], fill=fill)
top = [at(0, 0), at(1, 0), at(1, 1), at(0, 1)]
rest = lambda u, v: page(BACK + (FRONT - BACK) * v, TOP, NEAR + (FAR - NEAR) * u)    # the same point on the tabletop
poly([at(0, 1), at(1, 1), rest(1, 1), rest(0, 1)], SIDE)           # front side, down to the table
poly([at(0, 0), at(0, 1), rest(0, 1), rest(0, 0)], SIDE)           # near end
poly(top, CASE)
small = np.asarray(im.resize((W, H), Image.NEAREST)).copy()
solid = small[..., 3] > 0
edge = solid & ~binary_erosion(solid)
small[binary_dilation(solid) & ~solid] = (*INK, 255)               # one clean outline around the whole thing
kb = Image.fromarray(small, "RGBA")
d = ImageDraw.Draw(kb)
px = lambda p: (int(round(p[0])), int(round(p[1])))
d.line([px(at(0.01, 0.02)), px(at(0.99, 0.02))], fill=RIM)         # lit back rim
d.line([px(at(0, 1.0)), px(at(1, 1.0))], fill=(70, 66, 82))        # front lip
for row, v in enumerate((0.20, 0.43, 0.66, 0.87)):                  # keys: short dashes along each row
    keys = [(i / 12 + 0.012, (i + 0.62) / 12) for i in range(12)] if row < 3 else \
        [(0.02, 0.07), (0.12, 0.17), (0.26, 0.72), (0.80, 0.85), (0.91, 0.96)]
    for a, b in keys:
        p0, p1 = px(at(a + 0.008 * (row % 2), v)), px(at(b, v))
        d.line([p0, p1], fill=CAP)
        d.point(p0, fill=CAPLIT)
x0, y0, x1, y1 = kb.getbbox()
sprite = kb.crop((x0, y0, x1, y1))
sprite.resize((sprite.width * 2, sprite.height * 2), Image.NEAREST).save("parts/keyboard.png")
piece["keyboard"].update(x=x0 * 2, y=y0 * 2)
print("keyboard", sprite.size, "at", x0 * 2, y0 * 2)

# ---------------------------------------------------------------- chair
PALETTE = np.array([(9, 7, 13), (40, 36, 48), (68, 63, 78), (108, 103, 120),       # outline, three blacks
                    (12, 54, 128), (20, 84, 196), (34, 118, 236), (120, 202, 255)], float)    # three blues, glint
art = np.asarray(Image.open("parts/source/chair_crisp_raw.png").convert("RGB"), float) / 255
r, g, b = art[..., 0], art[..., 1], art[..., 2]
green = np.abs(art - art[3, 3]).sum(-1) < 0.35
green |= binary_dilation(green, iterations=4) & (g > r * 1.25) & (g > b * 1.25) & (g > 0.2)
keep = ~green
blobs, _ = label(keep)
sizes = np.bincount(blobs.ravel()); sizes[0] = 0
keep = sizes[blobs] >= sizes.max() * 0.01
ys, xs = np.nonzero(keep)
art, keep = art[ys.min():ys.max() + 1, xs.min():xs.max() + 1] * 255, keep[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
nearest = np.argmin(((art[..., None, :] - PALETTE) ** 2).sum(-1), -1)

old = piece["chair"]
width = Image.open(f"parts/{old['file']}").width // 2
size = (width, round(art.shape[0] * width / art.shape[1]))
share = lambda m: np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize(size, Image.BOX), float)
alpha = share(keep) > 127
votes = np.stack([share(keep & (nearest == i)) for i in range(len(PALETTE))])
votes[7] *= 1.5                                                    # keep the small glints
votes[0] *= 1.9                                                    # and the inner outlines that separate the parts
colour = votes.argmax(0)
for _ in range(2):                                                 # remove stray single pixels
    counts = np.stack([sum(np.roll(((colour == i) & alpha).astype(int), (dy, dx), (0, 1))
                           for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx) for i in range(len(PALETTE))])
    own = np.take_along_axis(counts, colour[None], 0)[0]
    lonely = alpha & (own <= 1) & (colour != 7) & (colour != 0)
    colour[lonely] = counts.argmax(0)[lonely]
rim = alpha & ~binary_erosion(alpha)
colour[rim] = 0                                                    # crisp outline
chair = Image.fromarray(np.dstack([PALETTE[colour], alpha * 255]).astype(np.uint8), "RGBA")
chair = chair.resize((size[0] * 2, size[1] * 2), Image.NEAREST)
bottom = old["y"] + Image.open(f"parts/{old['file']}").height
chair.save(f"parts/{old['file']}")
old["y"] = (bottom - chair.height) // 2 * 2
json.dump(layout, open("layout.json", "w", encoding="utf-8"), indent=2)
print("chair", chair.size, "at", old["x"], old["y"])
