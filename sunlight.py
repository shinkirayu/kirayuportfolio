"""Furniture shadows and the sunlight that lands on furniture. Used by render.py; page coordinates are 836 x 470.

  floor_shadow(masks)  how much each floor / wall pixel is shaded by furniture (0..1)
  sun_on(masks, img)   additive light on the rack, chair and monitor top; the page stripes it through the blind
Knobs are at the top: SHADOW_*, and LIT for how strongly each piece catches the sun.
"""
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import binary_erosion, gaussian_filter, shift

W, H = 836, 470
Y, X = np.mgrid[0:H, 0:W].astype(float)

SHADOW_LEAN, SHADOW_SQUASH = 0.9, 0.34     # floor shadow: how far it slides right, how flat it lies
SHADOW_WALL = (7, 3)                       # wall shadow offset (right, down), page pixels
STANDING = ("desk", "chair", "rack", "bed")   # pieces that stand on the floor
LIT = {"rack": 1.0, "shelf": 0.8, "chair": 0.75, "monitor_display": 0.0}      # sun on the faces toward the window
RIM = {"rack": 1.0, "shelf": 0.5, "chair": 1.0, "monitor_display": 1.0}       # bright edge on the window side / top


def floor_area():
    m = Image.new("L", (W, H))
    ImageDraw.Draw(m).polygon([(0, 401), (141, 341), (772, 341), (836, 373), (836, 470), (0, 470)], fill=255)
    return np.asarray(m) > 0


def floor_shadow(masks, lamp_x=None):
    """Each standing piece laid flat on the floor, away from the light, plus a soft shadow on the wall.
    lamp_x None = the window (shadows lean right); otherwise a ceiling lamp at that x: shadows point away from it,
    longer the further the piece stands from it."""
    floor = floor_area()
    on_floor = np.zeros((H, W))
    for name in STANDING:
        m = masks.get(name)
        if m is None or not (m > 0.5).any():
            continue
        ys, xs = np.nonzero(m > 0.5)
        base = ys.max()
        flat = Image.new("L", (W, H))
        src = Image.fromarray((m * 255).astype(np.uint8))
        # output (x, y) samples the piece at height h above its base, where y = base - h * squash, x = x0 + h * lean
        lean, squash = SHADOW_LEAN, SHADOW_SQUASH
        if lamp_x is not None:
            away = float(np.clip(((xs.min() + xs.max()) / 2 - lamp_x) / 260, -1.3, 1.3))
            lean, squash = away * 1.1, 0.20 + 0.14 * abs(away)
        k = 1 / squash
        data = (1, lean * k, -lean * k * base, 0, k, base - k * base)
        flat = src.transform((W, H), Image.AFFINE, data, resample=Image.BILINEAR)
        shape = np.asarray(flat, float) / 255
        shape *= (Y <= base + 4)
        on_floor = np.maximum(on_floor, shape)
        contact = np.zeros((H, W))                                            # dark line where it touches the floor
        for x in np.unique(xs):
            col = ys[xs == x]
            if col.max() > base - 14:
                contact[col.max() - 1:col.max() + 4, x] = 1
        on_floor = np.maximum(on_floor, gaussian_filter(contact, 2.5) * 1.1)
    everything = np.clip(sum(masks.values()), 0, 1)
    if lamp_x is None:
        wall = shift(everything, (SHADOW_WALL[1], SHADOW_WALL[0]), order=1)
    else:                                                       # under a lamp the wall shadow drops down and away
        wall = np.zeros((H, W))
        for m in masks.values():
            if (m > 0.5).any():
                xs = np.nonzero(m > 0.5)[1]
                dx = float(np.clip(((xs.min() + xs.max()) / 2 - lamp_x) * 0.05, -18, 18))
                wall = np.maximum(wall, shift(m, (9, dx), order=1))
    wall = wall * (~floor)
    shade = gaussian_filter(np.clip(on_floor, 0, 1) * floor, 4) * 0.8 + gaussian_filter(wall, 6) * 0.3   # soft, like real shadows
    shade = np.maximum(shade, under_bed(masks))
    return np.clip(shade, 0, 1) * (1 - np.clip(everything, 0, 1))


UNDER_PIECES = ("bed", "desk", "chair", "rack")


def under_bed(masks):
    """Ambient shade on the floor beneath each standing piece, only between its own legs: deepest at the back where
    little light gets in, fading toward the front edge, soft at the sides. Scaled by the room's light in render.py."""
    floor = floor_area()
    out = np.zeros((H, W))
    for name in UNDER_PIECES:
        m = masks.get(name)
        if m is None or not (m > 0.5).any():
            continue
        ys, xs = np.nonzero(m > 0.5)
        base = ys.max()
        top = 341.0
        if name == "chair":                              # a round soft pool under the chair's base
            legs = xs[ys > base - 10]
            cx, rx = (legs.min() + legs.max()) / 2, (legs.max() - legs.min()) / 2 + 4
            pool = np.clip(1 - ((X - cx) / rx) ** 2 - ((Y - (base - 4)) / 9) ** 2, 0, 1) ** 0.6
            out = np.maximum(out, floor * pool * 0.8)
            continue
        lx, rx = (xs.min(), xs.max()) if name != "bed" else (xs[ys > base - 10].min(), xs[ys > base - 10].max())
        t = np.clip((Y - top) / max(1.0, base - top), 0, 1)   # 0 at the wall, 1 at the front legs
        depth = {"bed": 1.0, "desk": 0.8, "rack": 0.9}[name]
        region = floor & (X >= lx) & (X <= rx) & (Y <= base + 2)
        out = np.maximum(out, region * depth * (1 - 0.5 * t))
    return gaussian_filter(out, 3) * (1 - np.clip(sum(masks.values()), 0, 1))


def sun_on(masks, img, colour, order):
    """Additive light: a gradient across the window side of each piece and a rim along its upper-left edge."""
    out = np.zeros((H, W, 3))
    for i, name in enumerate(order):
        if name not in RIM:
            continue
        m = masks[name] > 0.5
        for other in order[i + 1:]:                                           # pieces in front hide it
            m &= ~(masks[other] > 0.5)
        if not m.any():
            continue
        xs = np.nonzero(m)[1]
        across = np.clip(1 - (X - xs.min()) / max(1, (xs.max() - xs.min()) * 0.85), 0, 1) ** 0.8
        face = m * across * LIT.get(name, 0)
        open_side = shift(m.astype(float), (4, 0 if name == "monitor_display" else 4), order=0) < 0.5
        rim = (m & open_side) * RIM[name] * (0.45 + 0.55 * across)
        if name == "monitor_display":                                         # only the top edge of the screen
            top = np.nonzero(m)[0].min()
            rim = rim * (Y < top + 12)
        lit = img * face[..., None] * np.array(colour) * 0.55 + rim[..., None] * np.array(colour) * 0.22
        out = np.where(m[..., None], lit, out)
    # only where the beam from the window actually reaches: above the line from the window's bottom to the floor patch
    beam = Image.new("L", (W, H))
    ImageDraw.Draw(beam).polygon([(138, 60), (138, 232), (430, 470), (836, 470), (836, 300)], fill=255)
    beam = gaussian_filter(np.asarray(beam, float) / 255, 8)
    return np.clip(out * beam[..., None], 0, 1)
