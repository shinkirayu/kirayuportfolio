"""Puts the things from your reference art on your own table (make_desk.py), each as its own piece.

  python make_desk.py table final     the table
  python desk_items.py                cuts the items out of parts/source/desk_ref_raw.png and sets them on it
  python compose.py && python render.py
To move one item, change its (dx, dy) below and run this again, or edit x/y in layout.json.
"""
import json
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import binary_dilation, label

W, H = 1672, 941
SOURCE_SCALE, SOURCE_Y = 540 / 2155, 380 + 14        # 2155-wide preview of the source -> room pixels

# name: (outline in preview pixels, (dx, dy) from where it sat on the reference desk), listed back to front
ITEMS = {
    "monitor": ([(398, 225), (412, 210), (1040, 160), (1078, 170), (1084, 192), (1082, 532), (1068, 548), (706, 628), (704, 676),
                 (726, 690), (720, 702), (668, 716), (622, 702), (618, 690), (630, 680), (630, 642), (420, 682), (398, 668)], (8, -15)),
    # the PC and the mic overlap in the art, so they stay together
    "pc": ([(1122, 185), (1135, 172), (1200, 166), (1466, 171), (1482, 186), (1482, 588), (1466, 604), (1320, 634), (1222, 610),
            (1218, 628), (1196, 645), (1135, 648), (1096, 634), (1092, 610), (1114, 590), (1138, 583), (1138, 562), (1114, 548),
            (1112, 506), (1086, 500), (1084, 424), (1106, 416), (1118, 428), (1118, 390), (1124, 378)], (40, -18)),
    "keyboard": ([(652, 740), (676, 724), (1004, 642), (1028, 645), (1104, 712), (1103, 742), (782, 826), (756, 822), (718, 802),
                  (664, 800), (656, 780)], (10, -30)),
    "mouse": ([(1118, 690), (1132, 668), (1160, 655), (1202, 658), (1236, 683), (1248, 712), (1236, 729), (1180, 732), (1132, 721),
               (1118, 706)], (22, -30)),
    "mug": ([(414, 744), (434, 733), (450, 738), (450, 716), (474, 707), (536, 709), (553, 724), (556, 736), (580, 736), (591, 758),
             (588, 792), (566, 806), (552, 802), (550, 832), (530, 846), (474, 846), (452, 834), (449, 802), (430, 804), (415, 790)], (30, -40)),
    "bmo": ([(76, 850), (120, 788), (122, 578), (200, 564), (286, 552), (376, 574), (378, 756), (398, 712), (425, 709), (424, 738),
             (400, 772), (420, 826), (386, 830), (372, 816), (370, 852), (334, 852), (316, 828), (284, 832), (282, 866), (248, 866),
             (238, 848), (186, 846), (136, 836), (116, 868), (82, 862)], (23, -43)),
}

art = np.asarray(Image.open("parts/source/desk_ref_raw.png").convert("RGB"), float) / 255
r, g, b = art[..., 0], art[..., 1], art[..., 2]
green = np.abs(art - art[3, 3]).sum(-1) < 0.35
green |= binary_dilation(green, iterations=3) & (g > r * 1.3) & (g > b * 1.3) & (g > 0.25)      # green fringe
k = art.shape[1] / 2155

layout = json.load(open("layout.json", encoding="utf-8"))
others = {p["name"]: p for p in layout["pieces"]}
pieces = [others["desk"]]

# the dark red desk mat, drawn flat on the table top in the room's perspective
mat = [(913 + X * s, 410 + 113 * s) for X, s in ((-590, 1.15), (-512, 1.12), (-490, 1.30), (-578, 1.355))]
layer = Image.new("RGBA", (W * 3, H * 3))
ImageDraw.Draw(layer).polygon([(x * 3, y * 3) for x, y in mat], fill=(74, 32, 52, 255), outline=(35, 16, 28, 255))
layer = layer.resize((W, H), Image.LANCZOS)
x0, y0, x1, y1 = layer.getbbox()
layer.crop((x0, y0, x1, y1)).save("parts/mat.png")
pieces.append({"name": "mat", "file": "mat.png", "x": x0, "y": y0})

for name, (outline, (dx, dy)) in ITEMS.items():
    m = Image.new("L", (art.shape[1], art.shape[0]))
    ImageDraw.Draw(m).polygon([(x * k, y * k) for x, y in outline], fill=255)
    keep = ~green & (np.asarray(m) > 0)
    blobs, _ = label(keep)
    sizes = np.bincount(blobs.ravel())
    sizes[0] = 0
    keep = sizes[blobs] >= sizes.max() * 0.02
    ys, xs = np.nonzero(keep)
    x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    rgba = np.dstack([np.where(keep[..., None], art, 0), keep])[y0:y1, x0:x1]
    scale = SOURCE_SCALE / k
    size = (round((x1 - x0) * scale), round((y1 - y0) * scale))
    small = np.asarray(Image.fromarray((rgba * 255).astype(np.uint8), "RGBA").resize(size, Image.LANCZOS))
    Image.fromarray(np.dstack([small[..., :3], np.where(small[..., 3] > 127, 255, 0)]).astype(np.uint8), "RGBA").save(f"parts/{name}.png")
    pieces.append({"name": name, "file": f"{name}.png", "x": round(x0 * scale) + dx, "y": SOURCE_Y + round(y0 * scale) + dy})

pieces += [others["chair"]] if "chair" in others else []
layout["pieces"] = pieces
json.dump(layout, open("layout.json", "w", encoding="utf-8"), indent=2)
print("layout:", ", ".join(p["name"] for p in pieces))
