"""Bed: left end becomes the right end mirrored (edge-on, as seen from the front). Source: parts/source/bed_before_mirror.png."""
import json
import numpy as np
from PIL import Image

src = np.asarray(Image.open("parts/source/bed_before_mirror.png").convert("RGBA")).copy()
H, W = src.shape[:2]
END, CUT = 46, 140                                    # right end frame width; where the body starts after the old angled end
body = src[:, CUT:].copy()
lum = body[..., :3].astype(float).mean(-1)
handle = np.zeros(body.shape[:2], bool); handle[100:150, :30] = True
body[handle & (lum < 70)] = 0                         # leftover of the hanging handle
left = src[:, W - END:][:, ::-1]
out = np.concatenate([np.zeros((H, END, 4), np.uint8), body], 1)
m = left[..., 3] > 0
light = left[..., :3].astype(float).mean(-1) > 70
m[180:255] &= ~light[180:255]                         # no stray bit of the far pillows on the new end
out[:, :END][m] = left[m]
Image.fromarray(out).save("parts/bed.png")
layout = json.load(open("layout.json", encoding="utf-8"))
p = next(p for p in layout["pieces"] if p["name"] == "bed")
p["x"] = 1116 + W - out.shape[1]                      # keep the right side against the wall
json.dump(layout, open("layout.json", "w", encoding="utf-8"), indent=2)
print("bed", out.shape[1], "wide at x", p["x"])
