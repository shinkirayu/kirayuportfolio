"""Draws the empty room on v1's angles -> parts/background.png (and parts/sheer.png, the see-through blind bands).

Shapes and wall colours are measured from v1/room.png; the floor planks are v1's own pixels.
Coordinates are full-size pixels (1672 x 941). Drawn at 2x and scaled down for clean edges.
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H, S = 1672, 941, 2
LINE = (112, 98, 110)                    # soft grey-mauve outline, as in v1

# Room corners (v1 perspective)
BL_TOP, BR_TOP = (282, 130), (1544, 130)           # back wall, top corners
BL_BOT, BR_BOT = (282, 682), (1544, 682)           # back wall, floor corners
LEFT_CEIL, RIGHT_CEIL = (0, 0), (1672, 66)         # side wall / ceiling edges leaving the picture
LEFT_FLOOR, RIGHT_FLOOR = (0, 803), (1672, 746)    # side wall / floor edges leaving the picture


def rgb(r, g, b):
    return (round(r * 255), round(g * 255), round(b * 255))


room = Image.new("RGB", (W * S, H * S))
d = ImageDraw.Draw(room)
sc = lambda pts: [(x * S, y * S) for x, y in pts]
poly = lambda pts, col: d.polygon(sc(pts), fill=col)
line = lambda pts, col=LINE, w=3: d.line(sc(pts), fill=col, width=w * S, joint="curve")


def shade(shape, strength, blur, offset=(0, 0)):
    """Soft shadow of a polygon, multiplied onto what is already drawn."""
    global room, d
    m = Image.new("L", room.size)
    ImageDraw.Draw(m).polygon(sc([(x + offset[0], y + offset[1]) for x, y in shape]), fill=round(255 * strength))
    m = m.filter(ImageFilter.GaussianBlur(blur * S))
    room = Image.composite(Image.new("RGB", room.size, (40, 24, 40)), room, m)
    d = ImageDraw.Draw(room)


# ---------------------------------------------------------------- walls and ceiling
poly([(0, 0), (W, 0), RIGHT_CEIL, BR_TOP, BL_TOP, LEFT_CEIL], rgb(0.675, 0.567, 0.560))   # ceiling
poly([LEFT_CEIL, BL_TOP, BL_BOT, LEFT_FLOOR], rgb(0.833, 0.731, 0.712))                    # left wall
poly([BR_TOP, RIGHT_CEIL, RIGHT_FLOOR, BR_BOT], rgb(0.824, 0.722, 0.702))                  # right wall
poly([BL_TOP, BR_TOP, BR_BOT, BL_BOT], rgb(0.795, 0.692, 0.676))                           # back wall
shade([(282, 130), (1544, 130), (1544, 142), (282, 142)], 0.16, 9)                          # soft corner shading
shade([(270, 130), (284, 130), (284, 682), (270, 682)], 0.12, 10)
shade([(1544, 130), (1558, 130), (1558, 682), (1544, 682)], 0.12, 10)

# ---------------------------------------------------------------- floor: v1's planks, the clean front strip tiled back
v1 = np.asarray(Image.open("v1/room.png").convert("RGB"))
strip = v1[786:877]                                          # seven whole planks with nothing standing on them
floor = np.zeros_like(v1)
for y in range(660, H):
    tile, row = divmod(y - 786, len(strip))
    floor[y] = strip[row] if tile % 2 == 0 else strip[row, ::-1]      # mirror every other tile to hide repeats
floor[877:] = v1[877:]                                       # the front rows are v1's, untouched
mask = Image.new("L", room.size)
ImageDraw.Draw(mask).polygon(sc([LEFT_FLOOR, BL_BOT, BR_BOT, RIGHT_FLOOR, (W, H), (0, H)]), fill=255)
room.paste(Image.fromarray(floor).resize(room.size, Image.NEAREST), (0, 0), mask)
d = ImageDraw.Draw(room)
shade([(282, 676), (1544, 676), (1544, 692), (282, 692)], 0.30, 5)                          # where wall meets floor

# ---------------------------------------------------------------- room edges
line([LEFT_CEIL, BL_TOP, BR_TOP, RIGHT_CEIL])
line([BL_TOP, BL_BOT])
line([BR_TOP, BR_BOT])
line([LEFT_FLOOR, BL_BOT, BR_BOT, RIGHT_FLOOR], (74, 44, 48))

# ---------------------------------------------------------------- ceiling beam
BEAM = [(1004, 0), (1124, 0), (968, 175), (923, 175), (923, 130)]
shade(BEAM, 0.22, 6, offset=(10, 16))
poly(BEAM, rgb(0.62, 0.533, 0.51))                                                          # shaded side
poly([(1004, 0), (1051, 0), (925, 174), (923, 175), (923, 130)], rgb(0.867, 0.773, 0.737))  # lit underside
line([(1004, 0), (923, 130), (923, 175), (968, 175), (1124, 0)])

room = room.resize((W, H), Image.LANCZOS)

# ---------------------------------------------------------------- window blinds and light switch: v1's own pixels
src = v1.astype(float)
Y, X = np.mgrid[0:H, 0:W]


def area(pts):
    m = Image.new("L", (W, H))
    ImageDraw.Draw(m).polygon(pts, fill=255)
    return np.asarray(m) > 0


# v1's monitor and PC hid the lower right of the window. Rebuild it: the slats and the bottom rail are lines
# running to one vanishing point, so every hidden pixel is copied from the visible left part along that line.
VP = (857.0, 409.0)
hidden = area([(99, 423), (262, 419), (262, 411), (300, 409), (300, 490), (99, 490)])
fixed = src.copy()
for y, x in zip(*np.nonzero(hidden & (X < 270))):
    xs = 94                                                  # one clean source column: no tile seams
    ys = VP[1] + (y - VP[1]) * (xs - VP[0]) / (x - VP[0])
    y0, t = int(ys), ys - int(ys)
    fixed[y, x] = src[y0, xs] * (1 - t) + src[y0 + 1, xs] * t
for y, x in zip(*np.nonzero(hidden & (X >= 270))):
    fixed[y, x] = src[372 + y % 30, x]                       # the right-hand jamb runs straight down

WINDOW = [(35, 76), (52, 79), (66, 81), (290, 173), (290, 197), (284, 198), (284, 448), (276, 458), (52, 478), (36, 476)]
rebuilt_wall = hidden & (Y > 475 - (X - 50) * 0.07)          # below the rail it stays plain wall
m = area(WINDOW) & ~rebuilt_wall
canvas = np.asarray(room).copy()
canvas[m] = fixed[m].round().astype(np.uint8)
room = Image.fromarray(canvas)
d = ImageDraw.Draw(room)
d.line([(270, 447), (270, 459)], fill=(40, 36, 48), width=2)                     # right end of the rebuilt rail

# Two light switches: the pair from your picture (room_orig.png), cut off its pink wall and fitted to this wall.
# Narrowed (seen at an angle, and the window frame starts at x 35) and tilted like the blind stripes beside them.
from scipy.ndimage import map_coordinates

orig = np.asarray(Image.open("room_orig.png").convert("RGB"), float)
cut = Image.new("L", (W * 4, H * 4)); p = ImageDraw.Draw(cut)
for x0, x1 in ((8, 28), (28, 48)):
    p.rounded_rectangle((x0 * 4, 366 * 4, x1 * 4, 412 * 4), radius=16, fill=255)
cut = np.asarray(cut.resize((W, H), Image.LANCZOS), float) / 255

LEFT, RIGHT, TOP, BOTTOM = 3, 33, (367, 370), (408, 409)        # where the pair lands: edge y at left and right
u = (X - LEFT) / (RIGHT - LEFT)
top = TOP[0] + (TOP[1] - TOP[0]) * u
v = (Y - top) / (BOTTOM[0] + (BOTTOM[1] - BOTTOM[0]) * u - top)
inside = (u >= 0) & (u <= 1) & (v >= 0) & (v <= 1)
at = [366 + v * 46, 8 + u * 40]
alpha = np.where(inside, map_coordinates(cut, at, order=1), 0)
plates = np.stack([map_coordinates(orig[..., c], at, order=1) for c in range(3)], -1)
base = np.asarray(room, float)
drop = np.roll(alpha, (3, 2), (0, 1)) * 0.35                    # their shadow on the wall
base = base * (1 - drop[..., None]) + np.array([60.0, 34, 44]) * drop[..., None]
base = base * (1 - alpha[..., None]) + plates * alpha[..., None]
room = Image.fromarray(base.round().astype(np.uint8))
room.save("parts/background.png")

# Mask of the see-through bands (render.py puts the sky behind them): slate-blue pixels inside the blind.
r, g, b = (canvas[..., i] / 255 for i in range(3))
lum = (r + g + b) / 3
sheer = area([(50, 108), (270, 193), (270, 446), (50, 461)]) & (lum > 0.22) & (lum < 0.5) & (b >= r * 0.95)
Image.fromarray((sheer * 255).astype(np.uint8)).save("parts/sheer.png")
print("wrote parts/background.png, parts/sheer.png")
