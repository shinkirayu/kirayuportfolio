"""Draws the bunk bed directly in the room's 3D camera, in pixel style (free) -> parts/bed.png, then compose.py + render.py.

Same camera as make_desk.py: page = (913 + X*s, 410 + Y*s); floor Y = 272; back wall s = 1; ~212 units = 1 m.
Proportions from the photos: thick round tubes, thick mattresses on flat steel side rails, a wide rounded loop over the
top bunk at each end, and a C-shaped tube (down, across, down) to the deeper lower bunk with ladder rungs.
"""
import json
import numpy as np
from PIL import Image, ImageDraw

SS = 3
FLOOR = 272
X0, X1 = 160, 580                        # bed ends: the near-right corner just fits in the picture
S_BACK, S_TOP, S_LOW = 1.005, 1.16, 1.30  # back edge, front of the twin top bunk, front of the much deeper full lower bunk
TUBE = 14                                # tube thickness, room units
Y_LOOP = -55                             # top of the loops
Y_TM, Y_TMB = -18, 20                     # top mattress: top, bottom
Y_TR = 27                                 # bottom of the top bunk's steel rail
Y_C = 62                                 # height of the C-curve's horizontal run
Y_LM, Y_LMB = 165, 213                   # lower mattress: top, bottom
Y_LR = 221                               # bottom of the lower bunk's steel rail
R_Y, R_S = 22, 0.022                     # corner radius (in height, in depth)

INK, TUBE_C, TUBE_HI = (7, 6, 11, 255), (28, 27, 35, 255), (96, 94, 112, 255)
RAIL_C, RAIL_HI = (22, 21, 28, 255), (58, 56, 70, 255)
MAT_TOP, MAT_FRONT, MAT_SIDE, MAT_SEAM = (138, 143, 132, 255), (114, 119, 109, 255), (96, 101, 92, 255), (88, 93, 84, 255)
QUILT = (162, 167, 154, 255)                                   # the sheet's light wavy stitching

im = Image.new("RGBA", (1672 * SS, 941 * SS))
d = ImageDraw.Draw(im)


def P(X, Y, s):
    return ((913 + X * s) * SS, (410 + Y * s) * SS)


def tube(points, w=TUBE):
    """A round tube along 3D points: dark outline, body, and a highlight line along its upper-left side."""
    pts = [P(*p) for p in points]
    s = np.mean([p[2] for p in points])
    d.line(pts, fill=INK, width=round((w + 4) * s * SS), joint="curve")
    d.line(pts, fill=TUBE_C, width=round(w * s * SS), joint="curve")
    off = w * s * SS * 0.22
    d.line([(x + off, y + off) for x, y in pts], fill=(15, 14, 20, 255), width=max(4 * SS, round(w * s * SS * 0.3)), joint="curve")
    d.line([(x - off, y - off) for x, y in pts], fill=TUBE_HI, width=4 * SS, joint="curve")    # one grid pixel: survives


def face(pts, fill, outline=INK):
    q = [P(*p) for p in pts]
    d.polygon(q, fill=fill)
    d.line(q + [q[0]], fill=outline, width=SS * 2, joint="curve")


def corner(y0, s0, y1, s1, n=7, first="y"):
    """Quarter-circle from (y0, s0) to (y1, s1); `first` = which axis changes first."""
    t = np.linspace(0, 1, n)
    if first == "y":
        return [(y0 + (y1 - y0) * np.sin(a * np.pi / 2), s0 + (s1 - s0) * (1 - np.cos(a * np.pi / 2))) for a in t]
    return [(y0 + (y1 - y0) * (1 - np.cos(a * np.pi / 2)), s0 + (s1 - s0) * np.sin(a * np.pi / 2)) for a in t]


S_MID = S_BACK + (S_TOP - S_BACK) * 0.5    # where the middle (ladder) tube drops from the top bunk


def back_post(X):
    """The end's back post, against the wall."""
    tube([(X, FLOOR, S_BACK), (X, Y_LOOP + R_Y, S_BACK)])


def footboard(X):
    """Low panel at the lower bunk, between the back post and the middle tube: two bars and short uprights."""
    for y in (Y_LM - 4, Y_LMB + 4):
        tube([(X, y, S_BACK), (X, y, S_LOW - 0.01)], TUBE * 0.7)
    for k in (0.3, 0.6):
        sk = S_BACK + (S_LOW - S_BACK) * k
        tube([(X, Y_LM - 4, sk), (X, Y_LMB + 4, sk)], TUBE * 0.6)


def end_frame(X):
    """Loop over the top bunk with three uprights; the middle tube dropping from under the top bunk, curving out to
    the lower bunk's front corner and down to the floor; ladder rungs between the back post and the middle tube."""
    loop = [(Y_LOOP + R_Y, S_BACK)]
    loop += corner(Y_LOOP + R_Y, S_BACK, Y_LOOP, S_BACK + R_S)[1:]
    loop += [(Y_LOOP, S_TOP - R_S)]
    loop += corner(Y_LOOP, S_TOP - R_S, Y_LOOP + R_Y, S_TOP, first="s")[1:]
    loop += [(Y_TR + 8, S_TOP)]                                        # front leg stops under the top bunk, capped
    tube([(X, y, s) for y, s in loop])
    for k in (0.28, 0.52, 0.76):                                       # the three uprights inside the loop, like the bed
        sk = S_BACK + (S_TOP - S_BACK) * k
        tube([(X, Y_LOOP + 3, sk), (X, Y_TM, sk)], TUBE * 0.6)
    cx, cy = P(X, Y_TR + 8, S_TOP)
    r = TUBE * S_TOP * SS * 0.55
    d.ellipse((cx - r, cy - r * 0.5, cx + r, cy + r * 0.5), fill=TUBE_HI, outline=INK)
    ya, yb = Y_LM - 60, Y_LM                                           # middle tube: straight, then the C-curve
    mid = [(Y_TR, S_MID), (ya, S_MID)]
    for t in np.linspace(0, 1, 16)[1:]:
        e = t * t * (3 - 2 * t)
        mid.append((ya + (yb - ya) * np.sin(t * np.pi / 2), S_MID + (S_LOW - S_MID) * e))
    mid += [(FLOOR, S_LOW)]
    tube([(X, y, s) for y, s in mid])
    for y in (Y_TR + 30, Y_TR + 62, Y_TR + 94):                        # ladder rungs
        tube([(X, y, S_BACK + 0.004), (X, y, S_MID - 0.004)], TUBE * 0.75)


def mattress(ytop, ybot, s_front, rail_bottom):
    """Thick padded mattress: rounded front corners, a lit rounded top edge, soft folds; on a bevelled steel rail."""
    x0, x1 = X0 + 4, X1 - 4
    s0 = S_BACK + 0.008
    r = 9                                                    # corner rounding, room units
    lift = 0                                                 # true camera angle: the top bunk is above eye level
    face([(x0, ytop - lift, s0), (x1, ytop - lift, s0), (x1, ytop, s_front), (x0, ytop, s_front)], MAT_TOP)   # top
    face([(x0, ytop - lift, s0), (x0, ytop, s_front), (x0, ybot, s_front), (x0, ybot, s0)], MAT_SIDE)  # left side
    front = [(x0 + r, ytop, s_front), (x1 - r, ytop, s_front), (x1, ytop + r, s_front), (x1, ybot - r, s_front),
             (x1 - r, ybot, s_front), (x0 + r, ybot, s_front), (x0, ybot - r, s_front), (x0, ytop + r, s_front)]
    face(front, MAT_FRONT)
    lit = [(x0 + r, ytop + 1, s_front), (x1 - r, ytop + 1, s_front), (x1 - 2, ytop + 8, s_front), (x0 + 2, ytop + 8, s_front)]
    d.polygon([P(*p) for p in lit], fill=MAT_TOP)                                                   # rounded top edge
    d.line([P(x0 + r, ytop + 10, s_front), P(x1 - r, ytop + 10, s_front)], fill=MAT_SEAM, width=4 * SS)    # piping seam
    d.line([P(x0 + r, ybot - 4, s_front), P(x1 - r, ybot - 4, s_front)], fill=MAT_SIDE, width=4 * SS)  # shaded underside
    face([(X0, ybot, s_front), (X1, ybot, s_front), (X1, rail_bottom, s_front), (X0, rail_bottom, s_front)], RAIL_C)
    d.line([P(X0, ybot + 2, s_front), P(X1, ybot + 2, s_front)], fill=RAIL_HI, width=4 * SS)           # bevel
    d.line([P(X0, rail_bottom - 2, s_front), P(X1, rail_bottom - 2, s_front)], fill=(12, 11, 16, 255), width=SS)
    for bx in (X0 + 22, X1 - 22):                                                                       # bolts
        cx, cy = P(bx, (ybot + rail_bottom) / 2, s_front)
        d.ellipse((cx - 2 * SS, cy - 2 * SS, cx + 2 * SS, cy + 2 * SS), fill=RAIL_HI)


def zigzag(points_at, n=14, amp=0.35):
    """A wavy stitch line: points_at(u, v) on a face, u along the line, v across; drawn one grid pixel wide."""
    pts = [P(*points_at(i / n, amp * (1 if i % 2 else -1))) for i in range(n + 1)]
    d.line(pts, fill=QUILT, width=3 * SS, joint="curve")


def quilt(ytop, ybot, s_front, top_visible):
    """Quilting like the real sheet: wavy lines across the front, and along the top where it can be seen."""
    x0, x1 = X0 + 14, X1 - 14
    zigzag(lambda u, v: (x0 + (x1 - x0) * u, (ytop + ybot) / 2 + v * 8, s_front), n=18)
    if top_visible:
        for k in (0.3, 0.65):
            sk = S_BACK + (s_front - S_BACK) * k
            zigzag(lambda u, v, sk=sk: (x0 + (x1 - x0) * u, ytop, sk + v * 0.012), n=16)


def soft_box(x0, x1, y_bottom, height, s0, s1, top, front, side, outline=INK):
    """A soft cushion shape (pillow, folded duvet) resting on a surface: rounded front face, top, left side."""
    yt = y_bottom - height
    face([(x0 + 4, yt, s0), (x1 - 4, yt, s0), (x1 - 4, yt, s1), (x0 + 4, yt, s1)], top, outline)
    face([(x0, yt + 4, s0), (x0, yt + 4, s1), (x0, y_bottom, s1), (x0, y_bottom, s0)], side, outline)
    r = min(8, height / 2)
    face([(x0 + r, yt, s1), (x1 - r, yt, s1), (x1, yt + r, s1), (x1, y_bottom - r / 2, s1),
          (x1 - r, y_bottom, s1), (x0 + r, y_bottom, s1), (x0, y_bottom - r / 2, s1), (x0, yt + r, s1)], front, outline)


def pillows():
    """Two white pillows at the ladder (right) end of the lower bunk."""
    soft_box(450, 560, Y_LM, 38, S_BACK + 0.02, S_BACK + 0.12, (236, 233, 224, 255), (210, 206, 196, 255), (188, 184, 174, 255))
    soft_box(462, 572, Y_LM, 32, S_BACK + 0.13, S_BACK + 0.23, (244, 241, 232, 255), (218, 214, 204, 255), (194, 190, 180, 255))


def duvet():
    """The maroon floral duvet, folded on the lower bunk."""
    s0, s1 = S_BACK + 0.03, S_BACK + 0.20
    soft_box(185, 345, Y_LM, 22, s0, s1, (122, 34, 66, 255), (98, 24, 52, 255), (84, 20, 44, 255))
    rng = np.random.default_rng(7)
    for _ in range(26):                                      # pink and violet flowers, one or two grid pixels each
        x = rng.uniform(195, 335)
        if rng.random() < 0.55:
            y, sk = Y_LM - 22, s0 + rng.uniform(0.01, s1 - s0 - 0.01)
        else:
            y, sk = Y_LM - rng.uniform(4, 18), s1
        cx, cy = P(x, y, sk)
        col = [(214, 120, 160, 255), (234, 160, 190, 255), (150, 80, 150, 255)][rng.integers(3)]
        rr = 2 * SS * rng.choice([1, 1.6])
        d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=col)


# Drawing order = what stands in front of what, seen from the camera on the left:
back_post(X1)                                   # right end, against the right wall: behind both mattresses
footboard(X1)
mattress(Y_LM, Y_LMB, S_LOW, Y_LR)
quilt(Y_LM, Y_LMB, S_LOW, top_visible=True)
mattress(Y_TM, Y_TMB, S_TOP, Y_TR)
quilt(Y_TM, Y_TMB, S_TOP, top_visible=False)
end_frame(X1)                                   # right end's loop, middle tube and rungs
duvet()                                         # on the lower bunk, in front of the far end
pillows()
rail = [(300, Y_TMB)] + [(300 + 12 * (1 - np.cos(a * np.pi / 2)), -62 + 12 * (1 - np.sin(a * np.pi / 2))) for a in np.linspace(0, 1, 6)]
rail += [(530 - 12 * (1 - np.sin(a * np.pi / 2)), -62 + 12 * (1 - np.cos(a * np.pi / 2))) for a in np.linspace(0, 1, 6)] + [(530, Y_TMB)]
tube([(x, y, S_TOP) for x, y in rail], TUBE * 0.75)   # guard rail: one tube with rounded corners
tube([(300, -44, S_TOP), (530, -44, S_TOP)], TUBE * 0.65)   # and a second bar inside it
back_post(X0)                                   # the left end is nearest the camera: all of it in front
footboard(X0)
end_frame(X0)

small = im.resize((1672, 941), Image.LANCZOS)
a = np.asarray(small).copy()
a[..., 3] = np.where(a[..., 3] > 110, 255, 0)
small = Image.fromarray(a, "RGBA")
x0, y0, x1, y1 = small.getbbox()
small.crop((x0, y0, x1, y1)).save("parts/bed.png")
layout = json.load(open("layout.json", encoding="utf-8"))
for p in layout["pieces"]:
    if p["name"] == "bed":                      # keep its place in the drawing order
        p.update(file="bed.png", x=x0, y=y0)
json.dump(layout, open("layout.json", "w", encoding="utf-8"), indent=2)
print(f"parts/bed.png {x1 - x0}x{y1 - y0} at {x0},{y0}")
