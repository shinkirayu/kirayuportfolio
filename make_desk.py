"""Builds the desk blockout in the room's exact perspective (run with the argument `bare`), for guide_desk.py to repaint.
Then: python cutout.py parts/source/desk_pro_raw.png desk --box parts/source/desk_pro_box.json

The table is real 3D boxes projected with the room's camera, so its edges run along the walls and its legs stand
on the floor. The things on it are cut out of parts/source/desk_v1angle_raw.png.
Room units: X = across, from the vanishing point (left wall = -631); Y = down from eye level (floor = 272);
s = nearness (back wall = 1, larger is closer). 212 units = about 1 metre at the back wall.
"""
import json
import sys
import numpy as np
from PIL import Image, ImageDraw

W, H = 1672, 941
VPX, VPY = 913, 410
FLOOR, TOP, THICK = 272, 113, 9                     # floor, desk-top height (~75 cm), desk-top thickness

INK, HI = (17, 14, 22, 255), (104, 97, 116, 255)
TOPC, FRONT, SIDE = (54, 50, 62, 255), (40, 37, 47, 255), (29, 26, 35, 255)

SS = 2 if "final" in sys.argv else 1               # `table final`: the clean finished table, drawn at 2x and scaled down
canvas = Image.new("RGBA", (W * SS, H * SS))
d = ImageDraw.Draw(canvas)


def P(X, Y, s):
    return (round((VPX + X * s) * SS), round((VPY + Y * s) * SS))


def face(points, colour, glint=None):
    d.polygon(points, fill=colour)
    d.line(points + [points[0]], fill=INK, width=2 * SS, joint="curve")
    if glint:
        d.line(glint, fill=HI, width=SS)


def box(x0, x1, y0, y1, s0, s1):
    """An upright box. The camera is to its right and above, so we see its front, right side and top."""
    face([P(x1, y0, s0), P(x1, y0, s1), P(x1, y1, s1), P(x1, y1, s0)], SIDE)
    a, b, c, e = P(x0, y0, s1), P(x1, y0, s1), P(x1, y1, s1), P(x0, y1, s1)
    face([a, b, c, e], FRONT, [(a[0] + 3 * SS, a[1] + 2 * SS), (e[0] + 3 * SS, e[1] - 3 * SS)] if b[0] - a[0] > 7 * SS else None)
    if y0 > 0:
        face([P(x0, y0, s0), P(x1, y0, s0), P(x1, y0, s1), P(x0, y0, s1)], TOPC)


def leg(X, s):
    box(X - 6, X + 6, TOP + THICK, FLOOR, s - 0.009, s + 0.009)


# L-shaped desk: long arm along the left wall (s 1.0 -> 1.40), short arm along the back wall.
# Structure copied from photos of the real desk: six posts (front legs only at the two ends), a floor bar and one
# middle rung on each end frame, two rails with struts along the walls, and one rung + floor bar next to the corner.
WALL, INNER, END = -622, -486, -398
FRONT_S, ARM_S, BACK_S = 1.40, 1.135, 1.004
UP, LOW = (188, 197), (231, 240)                    # upper and lower rail (Y top, Y bottom)
FOOT = (FLOOR - 9, FLOOR)                           # bar lying on the floor
UNDER = (TOP + THICK, TOP + THICK + 8)              # frame just under the top
S_C, S_M, S_F = 1.016, 1.115, FRONT_S - 0.018       # corner, middle and front-end posts along the left wall
S_R = ARM_S - 0.018                                 # front post of the right end

# back wall: corner post -> two rails with struts -> right end
leg(WALL + 7, S_C); leg(END - 8, S_C)
for y0, y1 in (UNDER, UP, LOW):
    box(WALL + 13, END - 14, y0, y1, 1.011, 1.022)
for X in (WALL + 80, END - 76):
    box(X - 4, X + 4, UP[1], LOW[0], 1.012, 1.021)

# right end frame
for y0, y1 in (UNDER, UP, FOOT):
    box(END - 12, END - 4, y0, y1, S_C + 0.009, S_R - 0.008)
leg(END - 8, S_R)

# left wall, far to near
for y0, y1 in (UNDER, UP, FOOT):                    # corner -> middle post: one rung and a floor bar
    box(WALL + 3, WALL + 11, y0, y1, S_C + 0.009, S_M - 0.008)
leg(WALL + 7, S_M)
for y0, y1 in (UNDER, UP, LOW):                     # middle post -> front end: two rails
    box(WALL + 3, WALL + 11, y0, y1, S_M + 0.009, S_F - 0.009)
for s in (1.20, 1.285):
    box(WALL + 3, WALL + 11, UP[1], LOW[0], s - 0.005, s + 0.005)
leg(WALL + 7, S_F)
for y0, y1 in (UNDER, UP, FOOT):                    # front end frame
    box(WALL + 13, INNER - 14, y0, y1, S_F - 0.006, S_F + 0.006)
leg(INNER - 8, S_F)


def bolt(X, Y, s):
    x, y = P(X, Y, s)
    r = 2.7 * s * SS
    d.ellipse((x - r, y - r, x + r, y + r), fill=(66, 60, 78, 255), outline=INK, width=SS)
    d.ellipse((x - r * 0.45, y - r * 0.5, x + r * 0.05, y), fill=HI)


for y0, y1 in (UNDER, UP, FOOT):
    for X in (WALL + 7, INNER - 8):                 # front end
        bolt(X, (y0 + y1) / 2, S_F + 0.009)
    bolt(END - 8, (y0 + y1) / 2, S_R + 0.009)        # right end
for y0, y1 in (UP, LOW):                            # back rails where they meet the corner post
    bolt(WALL + 18, (y0 + y1) / 2, 1.022)

# desk top
plan = [(WALL, BACK_S), (END, BACK_S), (END, ARM_S), (INNER + 26, ARM_S), (INNER, ARM_S + 0.045), (INNER, FRONT_S), (WALL, FRONT_S)]
for (x0, s0), (x1, s1) in zip(plan[1:], plan[2:]):            # the edges that face the camera
    face([P(x0, TOP, s0), P(x1, TOP, s1), P(x1, TOP + THICK, s1), P(x0, TOP + THICK, s0)], SIDE if s0 != s1 else FRONT)
top = [P(x, TOP, s) for x, s in plan]
face(top, TOPC)
d.line([top[-1], top[-2], top[-3], top[-4], top[-5]], fill=HI, width=SS + 1, joint="curve")          # light catching the near edge
if "bare" not in sys.argv and "table" not in sys.argv:
    mat = [(-598, 1.13), (-505, 1.16), (-497, 1.33), (-592, 1.34)]
    face([P(x, TOP, s) for x, s in mat], (46, 32, 52, 255))

# ---------------------------------------------------------------- the things on the desk
art = np.asarray(Image.open("parts/source/desk_v1angle_raw.png").convert("RGB"))
magenta = np.abs(art.astype(float) - art[3, 3]).sum(-1) < 40


def item(outline, anchor, X, s, scale):
    """Cut `outline` from the art and stand its `anchor` pixel on the desk top at (X, s)."""
    if "bare" in sys.argv or "table" in sys.argv:
        return
    m = Image.new("L", (art.shape[1], art.shape[0]))
    ImageDraw.Draw(m).polygon(outline, fill=255)
    m = np.where(magenta, 0, np.asarray(m)).astype(np.uint8)
    cut = Image.fromarray(np.dstack([art, m]), "RGBA")
    x0, y0, x1, y1 = cut.getchannel("A").getbbox()
    cut = cut.crop((x0, y0, x1, y1)).resize((round((x1 - x0) * scale), round((y1 - y0) * scale)), Image.LANCZOS)
    px, py = P(X, TOP, s)
    layer = Image.new("RGBA", (W, H))
    layer.paste(cut, (px - round((anchor[0] - x0) * scale), py - round((anchor[1] - y0) * scale)))
    shadow = ImageDraw.Draw(canvas)
    half = (x1 - x0) * scale * 0.30
    shadow.ellipse((px - half, py - 5, px + half + 6, py + 5), fill=(24, 20, 30, 255))
    canvas.alpha_composite(layer)


# PC tower (back corner)
item([(628, 62), (750, 58), (857, 63), (857, 334), (760, 350), (655, 346), (610, 338), (610, 300), (628, 296)], (740, 342), -536, 1.095, 0.43)
# light-blue box (right arm)
item([(882, 284), (903, 274), (1030, 274), (1040, 284), (1040, 346), (1000, 358), (886, 354), (882, 346)], (960, 354), -440, 1.07, 0.43)
# curved monitor on its arm
item([(241, 92), (470, 82), (651, 83), (657, 94), (657, 297), (645, 305), (462, 331), (458, 370), (410, 372), (410, 345), (300, 364),
      (300, 392), (338, 400), (338, 418), (248, 418), (248, 402), (270, 392), (270, 372), (241, 368), (241, 342), (156, 288),
      (154, 245), (232, 170), (241, 170)], (292, 414), -612, 1.255, 0.39)
# keyboard
item([(496, 394), (588, 364), (626, 364), (662, 384), (660, 398), (562, 430), (538, 430), (496, 406)], (575, 410), -535, 1.30, 0.46)
# pink mouse
item([(662, 384), (678, 366), (712, 360), (736, 370), (748, 388), (736, 400), (700, 402), (666, 396)], (705, 394), -508, 1.205, 0.46)
# mug
item([(390, 386), (406, 370), (476, 368), (480, 386), (499, 390), (499, 422), (480, 430), (476, 450), (465, 458), (420, 458),
      (408, 450), (406, 430), (390, 422)], (443, 453), -522, 1.35, 0.40)
# BMO
item([(90, 316), (165, 311), (220, 320), (224, 420), (248, 440), (242, 452), (216, 447), (206, 462), (186, 458), (184, 446),
      (172, 465), (150, 462), (148, 450), (102, 448), (86, 466), (72, 457), (90, 428), (88, 322)], (155, 455), -592, 1.355, 0.43)

if "bare" in sys.argv and "table" not in sys.argv:   # grey blocks mark where each object goes, for guide_desk.py
    def block(x0, x1, tall, s0, s1, lift=0):
        shades = ((150, 150, 158, 255), (128, 128, 136, 255), (178, 178, 186, 255))
        y0, y1 = TOP - lift - tall, TOP - lift
        face([P(x1, y0, s0), P(x1, y0, s1), P(x1, y1, s1), P(x1, y1, s0)], shades[1])
        face([P(x0, y0, s1), P(x1, y0, s1), P(x1, y1, s1), P(x0, y1, s1)], shades[0])
        face([P(x0, y0, s0), P(x1, y0, s0), P(x1, y0, s1), P(x0, y0, s1)], shades[2])

    face([P(x, TOP, s) for x, s in ((-598, 1.13), (-505, 1.16), (-497, 1.33), (-592, 1.34))], (120, 40, 60, 255))   # desk mat
    block(-560, -506, 98, 1.025, 1.095)             # PC tower
    block(-603, -590, 20, 1.20, 1.22)               # monitor arm post
    face([P(-608, 20, 1.33), P(-566, 20, 1.12), P(-566, 88, 1.12), P(-608, 88, 1.33)], (140, 140, 150, 255))   # monitor
    block(-566, -522, 5, 1.18, 1.31)                # keyboard
    block(-519, -507, 44, 1.115, 1.13)              # microphone
    block(-522, -506, 7, 1.15, 1.18)                # mouse
    block(-522, -505, 20, 1.345, 1.365)             # mug
    block(-614, -592, 36, 1.355, 1.38)              # BMO

if SS > 1:
    canvas = canvas.resize((W, H), Image.LANCZOS)
x0, y0, x1, y1 = canvas.getbbox()
canvas.crop((x0, y0, x1, y1)).save("parts/source/desk_blockout.png")
json.dump({"x": x0, "y": y0}, open("parts/source/desk_blockout.json", "w"))
print(f"parts/source/desk_blockout.png {x1 - x0}x{y1 - y0} at x={x0}, y={y0}")

if "final" in sys.argv:                             # put the finished table in the room
    canvas.crop((x0, y0, x1, y1)).save("parts/desk.png")
    layout = json.load(open("layout.json", encoding="utf-8"))
    desk = {"name": "desk", "file": "desk.png", "x": x0, "y": y0}
    names = [p.get("name") for p in layout["pieces"]]
    if "desk" in names:                             # keep its place in the drawing order
        layout["pieces"][names.index("desk")] = desk
    else:
        layout["pieces"].insert(0, desk)
    json.dump(layout, open("layout.json", "w", encoding="utf-8"), indent=2)
    print("placed parts/desk.png")
