"""Draws the bunk bed directly in the room's 3D camera, in pixel style (free) -> parts/bed.png, then compose.py + render.py.

Same camera as make_desk.py: page = (913 + X*s, 410 + Y*s); floor Y = 272; back wall s = 1; ~212 units = 1 m.
Proportions from the photos: thick round tubes, thick mattresses on flat steel side rails, a wide rounded loop over the
top bunk at each end, and a C-shaped tube (down, across, down) to the deeper lower bunk with ladder rungs.
"""
import json
import numpy as np
from PIL import Image, ImageDraw

SS = 3
DROP = 6                                  # lowers the bed on screen, room pixels
FLOOR = 272
X0, X1 = 160, 580                        # bed ends: the near-right corner just fits in the picture
S_BACK, S_TOP, S_LOW = 1.005, 1.16, 1.30  # back edge, front of the twin top bunk, front of the much deeper full lower bunk
TUBE = 14                                # tube thickness, room units
Y_LOOP = -55                             # top of the loops
Y_TM, Y_TMB = -18, 20                     # top mattress: top, bottom
Y_TR = 37                                 # bottom of the top bunk's steel rail
Y_C = 62                                 # height of the C-curve's horizontal run
Y_LM, Y_LMB = 165, 213                   # lower mattress: top, bottom
Y_LR = 221                               # bottom of the lower bunk's steel rail
R_Y, R_S = 22, 0.022                     # corner radius (in height, in depth)

INK, TUBE_C, TUBE_HI = (7, 6, 11, 255), (28, 27, 35, 255), (96, 94, 112, 255)
RAIL_C, RAIL_HI = (22, 21, 28, 255), (58, 56, 70, 255)
MAT_TOP, MAT_FRONT, MAT_SIDE, MAT_SEAM = (142, 142, 148, 255), (118, 118, 124, 255), (98, 98, 105, 255), (90, 90, 97, 255)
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


def lean_pillow(cx, by, w, h, lean, base, light, dark):
    """A plump pillow standing on the mattress, leaning back: bulging sides, pinched corner ears (supersampled px)."""
    bl, br = np.array([cx - w / 2, by]), np.array([cx + w / 2, by])
    tl, tr = np.array([cx - w / 2 + lean, by - h]), np.array([cx + w / 2 + lean, by - h])
    def edge(a, b, bulge, n=10):
        mid = (a + b) / 2
        nrm = np.array([-(b - a)[1], (b - a)[0]]); nrm = nrm / np.linalg.norm(nrm)
        return [tuple(a + (b - a) * t + nrm * bulge * 4 * t * (1 - t)) for t in np.linspace(0, 1, n)]
    ear = 0.13 * w
    pts = edge(tl + (-ear, -ear * 0.6), tr + (ear, -ear * 0.6), h * 0.07) + edge(tr + (ear, -ear * 0.6), br + (ear * 0.7, ear * 0.4), w * 0.05)
    pts += edge(br + (ear * 0.7, ear * 0.4), bl + (-ear * 0.7, ear * 0.4), h * 0.05) + edge(bl + (-ear * 0.7, ear * 0.4), tl + (-ear, -ear * 0.6), w * 0.05)
    d.polygon(pts, fill=base, outline=INK, width=2 * SS)
    c = (tl + tr + bl + br) / 4
    d.polygon([tuple(tl + (w * .12, h * .14)), tuple(tr + (-w * .12, h * .14)), tuple(c + (w * .05, -h * .02)), tuple(c + (-w * .30, h * .05))], fill=light)
    d.polygon([tuple(bl + (w * .08, -h * .22)), tuple(br + (-w * .05, -h * .25)), tuple(br + (-w * .10, -h * .05)), tuple(bl + (w * .12, -h * .05))], fill=dark)
    mid = tuple((np.array(base[:3]) + np.array(light[:3])) // 2) + (255,)
    d.ellipse(tuple(c + (-w * .36, -h * .38)) + tuple(c + (w * .30, h * .18)), fill=mid)                       # soft rounded middle
    d.ellipse(tuple(c + (-w * .24, -h * .30)) + tuple(c + (w * .12, h * .02)), fill=light)
    d.arc(tuple(c + (-w * .28, -h * .10)) + tuple(c + (w * .10, h * .22)), 200, 330, fill=dark, width=2 * SS)   # gentle dimple


def pillows():
    """Three white pillows leaning back against the ladder end of the lower bunk, overlapping like in the reference."""
    for x, sk, lean, h in ((466, S_BACK + 0.05, 8, 72), (540, S_BACK + 0.15, 8, 64)):   # two pillows, clearly apart
        cx, by = P(x, Y_LM + 2, sk)
        lean_pillow(cx, by, 108 * sk * SS, h * sk * SS, lean * SS, (226, 224, 220, 255), (246, 245, 242, 255), (176, 174, 176, 255))


def puffy(cx, cy, w, h, base, light, dark, ears=0.35, bumps=0.0, seed=1):
    """A soft cushion outline: a rounded rectangle whose sides bulge and corners pinch out into ears, with a lit top,
    a shaded bottom and a crease. cx, cy, w, h in supersampled pixels."""
    rng = np.random.default_rng(seed)
    pts = []
    for t in np.linspace(0, 2 * np.pi, 72, endpoint=False):
        c, s_ = np.cos(t), np.sin(t)
        ex = np.sign(c) * abs(c) ** 0.45
        ey = np.sign(s_) * abs(s_) ** 0.45
        corner = abs(c * s_) * 2                             # 1 at the corners
        pinch = 1 + ears * corner ** 6                       # ears stick out at the corners
        bulge = 1 + 0.06 * (1 - corner) + bumps * rng.uniform(-1, 1)
        pts.append((cx + w / 2 * ex * pinch * bulge, cy + h / 2 * ey * pinch * bulge))
    d.polygon(pts, fill=base, outline=INK, width=2 * SS)
    d.ellipse((cx - w * 0.38, cy - h * 0.42, cx + w * 0.30, cy + h * 0.02), fill=light)            # lit top
    d.chord((cx - w * 0.46, cy - h * 0.05, cx + w * 0.46, cy + h * 0.48), 20, 160, fill=dark)     # shaded underside
    d.line([(cx - w * 0.25, cy + h * 0.05), (cx, cy + h * 0.12), (cx + w * 0.2, cy + h * 0.02)], fill=dark, width=3 * SS)  # crease
    return pts


def pillows_flat():
    """Two soft white pillows at the ladder (right) end of the lower bunk, the back one leaning a little higher."""
    for x, h, sk, seed in ((505, 40, S_BACK + 0.06, 3), (520, 34, S_BACK + 0.17, 4)):
        cx, cy = P(x, Y_LM - h / 2 + 3, sk)
        puffy(cx, cy, 118 * sk * SS, h * sk * SS, (226, 222, 212, 255), (246, 243, 236, 255), (194, 189, 178, 255), seed=seed)


def duvet():
    """The maroon floral duvet, folded on the lower bunk: a soft lumpy slab with fold lines and flowers."""
    sk = S_BACK + 0.12
    cx, cy = P(265, Y_LM - 12, sk)
    w, h = 170 * sk * SS, 30 * sk * SS
    puffy(cx, cy, w, h, (112, 30, 60, 255), (140, 44, 80, 255), (82, 20, 44, 255), ears=0.12, bumps=0.025, seed=9)
    for f in (0.3, 0.62):                                    # folds
        d.line([(cx - w / 2 + 4 * SS, cy - h / 2 + h * f), (cx + w / 2 - 4 * SS, cy - h / 2 + h * f + 2 * SS)], fill=(82, 20, 44, 255), width=3 * SS)
    rng = np.random.default_rng(7)
    for _ in range(30):                                      # pink and violet flowers
        x, y = cx + rng.uniform(-0.42, 0.42) * w, cy + rng.uniform(-0.38, 0.36) * h
        col = [(214, 120, 160, 255), (236, 164, 194, 255), (160, 86, 156, 255)][rng.integers(3)]
        rr = 2 * SS * rng.choice([1, 1.7])
        d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=col)


def duvet_unmade():
    """A thick, crumpled white duvet just kicked off: one connected piece (the left end of the mattress stays bare),
    heaped into ridges and creases, with a dark outline and a shaded underside along its lower edge for thickness."""
    WHITE, SHADE, DEEP, LIT, UNDER = ((234, 232, 227, 255), (200, 198, 194, 255), (164, 162, 162, 255),
                                      (250, 249, 246, 255), (122, 118, 126, 255))
    sb, sf = S_BACK + 0.04, S_LOW + 0.006
    # outline in room units: (X, Y, s). Back edge heaped up unevenly, front edge draping over the mattress side.
    back = [(215, -4, sb + 0.05), (235, -26, sb), (262, -18, sb), (285, -40, sb + 0.02), (318, -24, sb), (345, -46, sb + 0.03),
            (372, -28, sb), (398, -36, sb + 0.02), (428, -16, sb + 0.06), (462, -22, sb + 0.12)]
    right = [(448, -6, S_LOW - 0.05), (468, 2, sf)]
    hem = [(458, 30, sf), (428, 22, sf), (405, 40, sf), (370, 28, sf), (338, 44, sf), (300, 26, sf), (268, 38, sf),
           (240, 20, sf), (212, 28, sf)]
    shape = back + right + hem + [(200, 6, sf), (202, -4, S_LOW - 0.08)]
    pt = lambda X, dy, s: P(X, Y_LM + dy, s)

    def poly(points, fill, outline=None, width=0):
        q = [pt(*p) for p in points]
        d.polygon(q, fill=fill)
        if outline:
            d.line(q + [q[0]], fill=outline, width=width, joint="curve")

    GREY = (66, 65, 74, 255)                               # outline: a deeper grey than the mattress, so the edge reads
    poly(shape, WHITE, GREY, 5 * SS)
    # shaded front drape under the crest line
    crest = [(202, 2, S_LOW - 0.03), (250, -8, sf), (300, 4, sf), (350, -10, sf), (405, 6, sf), (466, -2, sf)]
    poly(crest + hem + [(200, 6, sf)], SHADE)
    # crumpled heaps: angular folds, each a dark crease with a bright ridge beside it
    folds = [[(228, -20, sb + .03), (258, -4, sb + .12), (246, 8, S_LOW - .03)],
             [(286, -36, sb + .04), (300, -14, sb + .08), (338, -6, sb + .15)],
             [(346, -42, sb + .05), (332, -24, sb + .10), (368, -8, S_LOW - .06), (398, -4, S_LOW - .02)],
             [(398, -32, sb + .04), (420, -18, sb + .12), (452, -14, sb + .15)],
             [(262, -14, sb + .10), (296, -2, S_LOW - .07), (284, 14, sf)],
             [(236, 2, sf), (250, 20, sf)], [(322, -2, sf), (342, 20, sf), (334, 34, sf)],
             [(384, 0, sf), (372, 22, sf)], [(436, 0, sf), (448, 20, sf)]]
    for f in folds:
        d.line([pt(*p) for p in f], fill=DEEP, width=5 * SS, joint="curve")
        d.line([pt(x + 7, y - 6, s) for x, y, s in f], fill=LIT, width=4 * SS, joint="curve")
    for tri in ([(286, -38, sb + .03), (312, -22, sb + .05), (292, -18, sb + .09)],     # bright raised peaks
                [(346, -44, sb + .04), (368, -26, sb + .06), (344, -22, sb + .10)],
                [(400, -34, sb + .03), (422, -18, sb + .08), (396, -14, sb + .10)]):
        poly(tri, LIT)
    d.line([pt(*p) for p in [(468, 2, sf)] + hem + [(200, 6, sf)]], fill=GREY, width=7 * SS, joint="curve")  # the lower edge, outlined again


# Drawing order = what stands in front of what, seen from the camera on the left:
back_post(X1)                                   # right end, against the right wall: behind both mattresses
footboard(X1)
mattress(Y_LM, Y_LMB, S_LOW, Y_LR)
mattress(Y_TM, Y_TMB, S_TOP, Y_TR)
end_frame(X1)                                   # right end's loop, middle tube and rungs
pillows()
duvet_unmade()
G0, G1, G_TOP, G_MID, R = 265, 478, -68, (-68 + Y_TMB) // 2, 12   # guard rail: stops short of the far end, so the bars never overlap
G_FOOT = Y_TR - 7                                  # its posts run down into the black support bar
rail = [(G0, G_FOOT)] + [(G0 + R * (1 - np.cos(a * np.pi / 2)), G_TOP + R * (1 - np.sin(a * np.pi / 2))) for a in np.linspace(0, 1, 6)]
rail += [(G1 - R * (1 - np.sin(a * np.pi / 2)), G_TOP + R * (1 - np.cos(a * np.pi / 2))) for a in np.linspace(0, 1, 6)] + [(G1, G_FOOT)]
tube([(x, y, S_TOP) for x, y in rail], TUBE * 0.75)        # one tube with rounded corners
tube([(G0, G_MID, S_TOP), (G1, G_MID, S_TOP)], TUBE * 0.65)   # and the middle bar, with a clear gap
back_post(X0)                                   # the left end is nearest the camera: all of it in front
footboard(X0)
end_frame(X0)

small = im.resize((1672, 941), Image.LANCZOS)

# ---- soft bedding from the room's original art: the mattress's soft folds and the three leaning pillows -----------
orig = np.asarray(Image.open("room_orig.png").convert("RGB"), float)
sm = np.asarray(small).astype(float)
mat_px = (sm[..., 3] > 0) & (np.abs(sm[..., 0] - sm[..., 1]) < 8) & (sm[..., 2] - sm[..., 1] < 12) & (sm[..., :3].mean(-1) > 85) & (sm[..., 0] < 160)
for (ya, yb), src, soft in (((Y_TM - 2, Y_TR), (1080, 600, 1555, 640), 0.35), ((Y_LM - 40, Y_LR), (1080, 555, 1555, 640), 1.0)):
    x0r, y0r = P(X0, ya, S_BACK)[0] / SS, P(X0, ya, S_LOW)[1] / SS
    x1r, y1r = P(X1, yb, S_LOW)[0] / SS, P(X1, yb, S_LOW)[1] / SS
    x0r, y0r, x1r, y1r = int(x0r), int(min(y0r, P(X0, ya, S_BACK)[1] / SS)), int(x1r) + 1, int(y1r) + 1
    tex = orig[src[1]:src[3], src[0]:src[2]].mean(-1)
    tex = np.asarray(Image.fromarray(tex.astype(np.uint8)).resize((x1r - x0r, y1r - y0r), Image.BICUBIC), float)
    from scipy.ndimage import gaussian_filter
    tex = gaussian_filter(tex, 1.5)
    shade = 1 + (np.clip(tex / np.median(tex), 0.78, 1.2) - 1) * soft                # soft folds, relative to the average
    box = mat_px[y0r:y1r, x0r:x1r]
    sm[y0r:y1r, x0r:x1r, :3][box] *= shade[box][:, None]
base = Image.fromarray(np.clip(sm, 0, 255).astype(np.uint8), "RGBA")
small = base
a = np.asarray(small).copy()
a[..., 3] = np.where(a[..., 3] > 110, 255, 0)
small = Image.fromarray(a, "RGBA")
x0, y0, x1, y1 = small.getbbox()
small.crop((x0, y0, x1, y1)).save("parts/bed.png")
layout = json.load(open("layout.json", encoding="utf-8"))
for p in layout["pieces"]:
    if p["name"] == "bed":                      # keep its place in the drawing order
        p.update(file="bed.png", x=x0, y=y0 + DROP)
json.dump(layout, open("layout.json", "w", encoding="utf-8"), indent=2)
print(f"parts/bed.png {x1 - x0}x{y1 - y0} at {x0},{y0}")
