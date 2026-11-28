"""Draws the keyboard pixel by pixel on the page's grid (1 art pixel = 2 room pixels), at the table's angle.

  python draw_keyboard.py && python compose.py && python render.py
"""
import json
import numpy as np
from PIL import Image, ImageDraw

W, H = 836, 470
INK, CASE, RIM, SIDE = (8, 7, 11), (50, 48, 58), (112, 114, 124), (30, 27, 36)
CAP, LIT, GLINT = (92, 92, 104), (146, 148, 160), (240, 242, 250)

# top face on the page grid: back-left, back-right, front-right, front-left
BL, BR, FR, FL = (np.array(p, float) for p in ((92, 273), (130, 265), (142, 273), (101, 282)))

im = Image.new("RGBA", (W, H))
d = ImageDraw.Draw(im)


def at(u, v):
    p = (BL + (BR - BL) * u) * (1 - v) + (FL + (FR - FL) * u) * v
    return (int(round(p[0])), int(round(p[1])))


top = [at(0, 0), at(1, 0), at(1, 1), at(0, 1)]
drop = lambda p, n: (p[0], p[1] + n)
for pts in ([top[3], top[2], drop(top[2], 2), drop(top[3], 2)], [top[0], top[3], drop(top[3], 2), drop(top[0], 2)]):
    d.polygon(pts, fill=SIDE, outline=INK)
d.polygon(top, fill=CASE, outline=INK)
d.line([(top[0][0] + 1, top[0][1] + 1), (top[1][0] - 1, top[1][1] + 1)], fill=RIM)     # lit back rim

# four rows of caps, each a 2-pixel dash with a bright pixel; the front row has the space bar
for row, v in enumerate((0.22, 0.43, 0.64)):
    for k in range(11):
        x, y = at(0.07 + k * 0.083 + row * 0.008, v)
        d.point((x, y), fill=LIT if (k + row) % 4 else GLINT)
        d.point((x + 1, y), fill=CAP)
for u in (0.08, 0.17, 0.75, 0.84):
    x, y = at(u, 0.84)
    d.point((x, y), fill=LIT)
    d.point((x + 1, y), fill=CAP)
d.line([at(0.29, 0.84), at(0.67, 0.84)], fill=CAP)
d.point(at(0.29, 0.84), fill=GLINT)

x0, y0, x1, y1 = im.getbbox()
sprite = im.crop((x0, y0, x1, y1))
sprite.resize((sprite.width * 2, sprite.height * 2), Image.NEAREST).save("parts/keyboard.png")
layout = json.load(open("layout.json", encoding="utf-8"))
next(p for p in layout["pieces"] if p["name"] == "keyboard").update(x=x0 * 2, y=y0 * 2)
json.dump(layout, open("layout.json", "w", encoding="utf-8"), indent=2)
print("keyboard", sprite.size, "at", x0 * 2, y0 * 2)
