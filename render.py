"""Lights room.png -> out/day.png and out/night.png (lighting only, the art is untouched). The lighting is v1's.
Coordinates are room.png pixels (halved by q())."""
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter

W, H = 836, 470
Y, X = np.mgrid[0:H, 0:W].astype(float)


def q(points):
    return [(x / 2, y / 2) for x, y in points]


def poly(points, soft=0.0):
    im = Image.new("L", (W, H))
    ImageDraw.Draw(im).polygon(q(points), fill=255)
    m = np.asarray(im, float) / 255
    return gaussian_filter(m, soft) if soft else m


def stripes(quad, n, soft=1.5):
    """Blind-slat light: n bands running along the quad's top edge, in perspective."""
    a, b = [], []
    for (u, v), (x, y) in zip([(0, 0), (1, 0), (1, 1), (0, 1)], q(quad)):
        a += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]
        b += [u, v]
    h = np.append(np.linalg.solve(a, b), 1).reshape(3, 3)
    v = (h[1, 0] * X + h[1, 1] * Y + h[1, 2]) / (h[2, 0] * X + h[2, 1] * Y + h[2, 2])
    return gaussian_filter(poly(quad) * ((v * n) % 1 < 0.55), soft)


def point(x, y, r, color, power):
    d = np.hypot(X - x / 2, Y - y / 2) / (r / 2)
    return (np.clip(1 - d, 0, 1) ** 2 * power)[..., None] * np.array(color)


def screen(a, b):
    return 1 - (1 - a) * (1 - np.clip(b, 0, 1))


def half(path, mode="RGB"):
    return np.asarray(Image.open(path).convert(mode).resize((W, H), Image.BOX), float) / 255


img = half("room.png")
# Sky shows through the blind's sheer bands, except where a furniture piece stands in front.
bare = np.abs(img - half("parts/background_px.png")).sum(-1) < 0.03
gaps = (half("parts/sheer.png", "L") * bare)[..., None]

# Screens and PC lights: the bright blue/violet pixels of the desk piece (not covered by the chair). They follow it.
import json


import pixelate
import sunlight


def footprint(name):
    full = Image.new("RGBA", (W * 2, H * 2))
    for p in json.load(open("layout.json", encoding="utf-8"))["pieces"]:
        if p.get("name") == name and not p.get("hidden"):
            art, gx, gy = pixelate.piece(Image.open(f"parts/{p['file']}").convert("RGBA"), p["x"], p["y"])
            full.paste(art, (gx, gy))                                          # same grid position compose.py uses
    return np.asarray(full.resize((W, H), Image.BOX), float)[..., 3] / 255


# Keep enhancement inside the desk sprites so outlines don't gain a halo.
desk_pixels = np.maximum.reduce([
    footprint(name) for name in ("desk", "monitor_display", "pc", "keyboard", "mouse", "desk_microphone")
])[..., None]
r, g, b = img[..., 0], img[..., 1], img[..., 2]
lit = (b > g + 0.13) & (b > 0.35) & (np.maximum(footprint("monitor_display"), footprint("pc")) > 0.5) & (footprint("chair") < 0.2)
lit = (gaussian_filter(lit.astype(float), 0.6) * lit)[..., None]

floor_quad = [(500, 720), (860, 704), (1440, 941), (840, 941)]     # sun patch past the desk (page = /2)
beam = poly([(60, 130), (268, 200), (1440, 941), (840, 941)], 22)[..., None]


def finish(c, glow, tint_shadow, name):
    bloom = gaussian_filter(glow, (5, 5, 0)) * 0.9 + gaussian_filter(glow, (16, 16, 0)) * 0.7
    c = screen(c, bloom * (1 - 0.55 * desk_pixels))
    detail = c - gaussian_filter(c, (0.65, 0.65, 0))
    c = np.clip(c + np.clip(detail * 0.5, -0.055, 0.055) * desk_pixels, 0, 1)
    c += np.array(tint_shadow) * (1 - c) ** 3                                   # coloured shadows
    c = np.clip((c - 0.5) * 1.06 + 0.5, 0, 1)
    vig = np.clip(((X / W - 0.5) ** 2 * 1.3 + (Y / H - 0.5) ** 2 * 1.6), 0, 1)
    c *= (1 - 0.6 * vig)[..., None]
    dof = np.clip((Y - 405) / 60, 0, 1)[..., None]                               # soft foreground, like a camera
    c = c * (1 - dof) + gaussian_filter(c, (1.3, 1.3, 0)) * dof
    return np.clip(c, 0, 1)


# The window and its zebra blind (room pixels, from make_room.py). The page rolls the blind up and down:
# *_open = blind rolled up, full sun/moon patch;  *_closed = blind down, no light comes in;
# *_blind = the blind alone (it slides);  *_front = furniture standing in front of the window (stays on top of it).
FABRIC = [(50, 104), (269, 188), (269, 443), (50, 460)]
RAIL = [(39, 462), (48, 459), (269, 442), (275, 443), (275, 453), (50, 473), (39, 471)]
MULLION = [(167, 150), (180, 155), (180, 450), (167, 451)]
glass = (poly(FABRIC) * bare)[..., None]
rail = (poly(RAIL) * bare)[..., None]
window = np.maximum(poly(FABRIC), poly(RAIL))[..., None]
empty = half("parts/background_px.png")
ORDER = [p["name"] for p in json.load(open("layout.json", encoding="utf-8"))["pieces"] if not p.get("hidden")]
MASKS = {n: footprint(n) for n in ORDER}
SHADOW = sunlight.floor_shadow(MASKS)[..., None]    # already excludes the furniture itself
SHADE_TINT = np.array([0.30, 0.24, 0.30])           # shadows are darker and a touch cooler
SHADOW_DAY, SHADOW_NIGHT = 0.85, 0.6
UNDER = sunlight.under_bed(MASKS)[..., None]      # under the bed: deep shade in every light


sheer = (half("parts/sheer.png", "L") * bare)[..., None]          # see-through bands of the blind


def light_shape(mode):
    """Sun or moon patch on the floor and back wall: solid with the blind up, striped through the sheer bands, none closed."""
    if mode == "open":
        return poly(floor_quad, 1.5)[..., None]              # floor only: the rack blocks the light from the back wall
    if mode == "striped":
        return stripes(floor_quad, 6)[..., None]
    return np.zeros((H, W, 1))


def view(at_night):
    """Outside the window: sky, clouds or stars and moon, two rows of buildings, power lines, a treetop (half-size px)."""
    rng = np.random.default_rng(3)
    t = np.clip((Y - 50) / 180, 0, 1)[..., None]
    if at_night:
        v = np.array([0.03, 0.05, 0.13]) * (1 - t) + np.array([0.10, 0.16, 0.32]) * t
    else:
        v = np.array([0.50, 0.70, 0.93]) * (1 - t) + np.array([1.0, 0.86, 0.64]) * t
    v = v.copy()

    def disc(cx, cy, r, colour):
        v[(X - cx) ** 2 + (Y - cy) ** 2 <= r * r] = colour

    if at_night:
        for _ in range(28):
            x, y = rng.integers(25, 136), rng.integers(52, 140)
            v[y, x] = np.array([0.9, 0.9, 1.0]) * rng.uniform(0.5, 1)
        disc(110, 76, 6, (0.98, 0.95, 0.82))
        disc(113, 74, 5, tuple(v[74, 125]))                                          # crescent moon
    else:
        for cx, cy, w in ((48, 80, 9), (100, 68, 13), (126, 104, 7)):                # clouds
            parts = ((-w * 0.6, 1, w * 0.45), (0, -1, w * 0.6), (w * 0.6, 1, w * 0.45))
            for dx, dy, r in parts:
                disc(cx + dx, cy + dy + 1.5, r, (0.93, 0.83, 0.80))
            for dx, dy, r in parts:
                disc(cx + dx, cy + dy, r * 0.92, (1.0, 0.97, 0.92))

    def buildings(step, low, high, body, edge, lit_share, seed):
        r2 = np.random.default_rng(seed)
        x = 18
        while x < 142:
            w = int(r2.integers(*step))
            top = int(r2.integers(low, high))
            v[top:240, x:x + w] = body
            v[top:240, x + w - 1:x + w] = edge
            for wy in range(top + 3, 238, 4):                                         # windows
                for wx in range(x + 2, x + w - 2, 3):
                    if r2.random() < lit_share:
                        if at_night:
                            v[wy:wy + 2, wx] = (1.0, 0.82, 0.45) if r2.random() < 0.75 else (0.45, 0.85, 0.9)
                        else:
                            v[wy:wy + 2, wx] = (0.58, 0.70, 0.86)
            if r2.random() < 0.3:                                                    # antenna or water tank
                if r2.random() < 0.5:
                    v[top - 6:top, x + w // 2] = edge
                else:
                    v[top - 4:top, x + 2:x + 6] = edge
                    v[top - 5, x + 2:x + 6] = body
            x += w + int(r2.integers(0, 3))

    if at_night:
        buildings((6, 12), 128, 160, (0.08, 0.11, 0.21), (0.11, 0.15, 0.27), 0.18, 11)
        buildings((10, 18), 150, 192, (0.04, 0.06, 0.12), (0.07, 0.09, 0.17), 0.35, 12)
    else:
        buildings((6, 12), 128, 160, (0.66, 0.70, 0.82), (0.74, 0.78, 0.88), 0.0, 11)
        buildings((10, 18), 150, 192, (0.40, 0.42, 0.54), (0.55, 0.56, 0.66), 0.45, 12)
    ink = (0.02, 0.02, 0.05) if at_night else (0.16, 0.13, 0.18)
    for sag, lift in ((9, 0), (7, 4)):                                                # power lines
        for x in range(18, 142):
            u = (x - 18) / 124
            v[int(round(146 + lift - 6 * u + sag * 4 * u * (1 - u))), x] = ink
    v[120:240, 30:32] = ink                                                           # power pole
    v[124, 26:37] = ink
    for cx, cy, r in ((34, 222, 14), (52, 214, 13), (70, 226, 12), (90, 232, 10)):    # treetop
        disc(cx, cy + 2, r, (0.04, 0.09, 0.10) if at_night else (0.20, 0.38, 0.24))
        disc(cx - 2, cy, r - 2, (0.06, 0.12, 0.12) if at_night else (0.32, 0.55, 0.32))
    return v


def through_window(c, outside, light, frame):
    """Blind rolled up: the view fills the window, the rail is gone and the window frame shows."""
    c = c * (1 - glass) + outside * glass
    c = c * (1 - rail) + np.array([0.80, 0.71, 0.70]) * light * rail
    m = (poly(MULLION) * bare)[..., None]
    return c * (1 - m) + np.array(frame) * m


def through_sheer(c, outside, fabric):
    """Blind down with its sheer bands lined up: the view shows softly through them."""
    return c * (1 - sheer) + (outside * 0.78 + np.array(fabric) * 0.22) * sheer


FAB = poly(FABRIC)[..., None]                                                   # the whole fabric area


def veil(c, outside, fabric, frame):
    """The view seen through one sheer layer, over the whole fabric area (the page shows it where both layers are sheer)."""
    c = c * (1 - FAB) + (outside * 0.78 + np.array(fabric) * 0.22) * FAB
    m = poly(MULLION)[..., None]
    return c * (1 - m) + (np.array(frame) * 0.78 + np.array(fabric) * 0.22) * m


def on_grid(v):
    """The outside view on the room's pixel grid (2 page pixels per art pixel), like everything else."""
    h, w = v.shape[0] // 2 * 2, v.shape[1] // 2 * 2
    small = v[:h, :w].reshape(h // 2, 2, w // 2, 2, 3).mean((1, 3))
    out = v.copy()
    out[:h, :w] = small.repeat(2, 0).repeat(2, 1)
    return out


DAY_VIEW, NIGHT_VIEW = on_grid(view(False)), on_grid(view(True))


def day(source, mode):
    sun = light_shape({"lit": "open", "veil": "closed"}.get(mode, mode))
    dim = {"open": 1, "striped": 0.94, "lit": 0.94, "closed": 0.86, "veil": 0.86}[mode]
    light = (np.array([0.82, 0.74, 0.74]) * dim + sun * np.array([0.75, 0.52, 0.20])
             + point(160, 290, 1000, (1.0, 0.72, 0.4),
                     {"open": 0.5, "striped": 0.38, "lit": 0.38, "closed": 0.12, "veil": 0.12}[mode]))
    if source is img:
        source = source * (1 - 0.55 * UNDER)
    if source is img:                      # window shadows: crisp with the blind open, soft when it is shut
        source = source * (1 - SHADOW * SHADOW_DAY * (0.45 if mode in ("closed", "veil") else 1) * (1 - SHADE_TINT))
    c = source * light
    glow = sun * np.array([0.10, 0.06, 0.01])
    if mode == "open":
        c = through_window(c, DAY_VIEW, light, (0.55, 0.45, 0.42))
        c = screen(c, beam * np.array([1.0, 0.75, 0.42]) * 0.17)
        glow = glow + DAY_VIEW * glass * 0.5
    elif mode == "striped":
        c = through_sheer(c, DAY_VIEW, (0.95, 0.85, 0.70))
        c = screen(c, beam * np.array([1.0, 0.75, 0.42]) * 0.09)
        glow = glow + DAY_VIEW * sheer * 0.45
    elif mode == "lit":
        c = screen(c, beam * np.array([1.0, 0.75, 0.42]) * 0.09)
    elif mode == "veil":
        c = veil(c, DAY_VIEW, (0.95, 0.85, 0.70), (0.55, 0.45, 0.42))
    return finish(c, glow, (0.01, 0.04, 0.07), "")


def night(source, mode):
    moon = light_shape({"lit": "open", "veil": "closed"}.get(mode, mode))
    dim = {"open": 1, "striped": 0.96, "lit": 0.96, "closed": 0.9, "veil": 0.9}[mode]
    light = (np.array([0.30, 0.38, 0.56]) * dim
             + point(160, 290, 620, (0.45, 0.50, 1.0),
                     {"open": 0.45, "striped": 0.3, "lit": 0.3, "closed": 0.1, "veil": 0.1}[mode])
              + moon * np.array([0.10, 0.20, 0.36]))
    soft = 0.45 if mode in ("closed", "veil") else 1
    room = source is img                                  # the furnished room (not the empty blind layer)
    source = source * (1 - 0.55 * UNDER) if room else source
    shaded = source * (1 - SHADOW * SHADOW_NIGHT * soft * (1 - SHADE_TINT)) if room else source
    c = shaded * light
    glow = np.zeros_like(c)
    screen_light = 0
    if room and lit.sum() > 20:                                                 # screens and PC lights
        cy, cx = (np.array([Y, X]) * lit[..., 0]).sum((1, 2)) / lit.sum()
        screen_light = (point(cx * 2, cy * 2, 520, (0.45, 0.38, 1.0), 0.9)
                        + point(cx * 2 + 90, cy * 2 - 20, 300, (0.9, 0.25, 1.0), 0.6))
        c = c + source * screen_light
        c = c * (1 - lit) + np.clip(source * 1.15, 0, 1) * lit
        glow = glow + source * lit * 0.7
    if mode == "open":                                                          # last, so no blind shows through
        c = through_window(c, NIGHT_VIEW, light + screen_light * 0.25, (0.10, 0.12, 0.20))
        glow = glow + NIGHT_VIEW * glass * 0.4
    elif mode == "striped":
        c = through_sheer(c, NIGHT_VIEW, (0.20, 0.24, 0.36))
        glow = glow + NIGHT_VIEW * sheer * 0.35
    elif mode == "veil":
        c = veil(c, NIGHT_VIEW, (0.20, 0.24, 0.36), (0.10, 0.12, 0.20))
    return finish(c, glow, (0.0, 0.025, 0.06), "")


def save(name, rgb, alpha=None):
    a = (np.clip(rgb, 0, 1) * 255).round().astype(np.uint8)
    if alpha is not None:
        a = np.dstack([a, (np.clip(alpha[..., 0], 0, 1) * 255).round().astype(np.uint8)])
    Image.fromarray(a).save(f"out/{name}.png")


# Everything the page redraws for the window (view, blind, rail), a little wider: furniture there goes back on top.
WINDOW_PAGE = [(50, 104), (270, 188), (276, 452), (276, 464), (50, 482), (38, 480), (38, 462)]
front_area = (gaussian_filter(np.maximum(window[..., 0], poly(WINDOW_PAGE)), 1.0) > 0.01).astype(float)[..., None]

colours = {}
# sunlight / moonlight landing on the furniture (the page stripes it through the blind)
save("day_sun", sunlight.sun_on(MASKS, img, (1.0, 0.66, 0.32), ORDER))
save("night_sun", sunlight.sun_on(MASKS, img, (0.12, 0.17, 0.34), ORDER))

for mood, scene in (("day", day), ("night", night)):
    dark = scene(img, "closed")
    save(f"{mood}_dark", dark)                                                       # blind blocking everything
    save(f"{mood}_open", scene(img, "open"))                                         # blind rolled up: clear window
    save(f"{mood}_lit", scene(img, "lit"))                                           # full light patch (page clips to rays)
    save(f"{mood}_veil", scene(empty, "veil"), FAB)                                  # view through the sheer
    save(f"{mood}_front", dark, front_area * (1 - bare[..., None]))                  # furniture in front of the window
    blind = scene(empty, "closed")
    solid = blind[(FAB[..., 0] > 0) & (blind.mean(-1) < np.percentile(blind[FAB[..., 0] > 0].mean(-1), 35))]
    front = np.median(solid, 0)
    seen = np.median(scene(empty, "veil")[FAB[..., 0] > 0], 0)
    rail_px = blind[poly(RAIL) > 0]
    rail_px = rail_px[rail_px.mean(-1) > np.percentile(rail_px.mean(-1), 40)]
    colours[mood] = {"front": [round(v * 255) for v in front], "back": [round(v * 255) for v in front * 0.82 + seen * 0.18],
                     "rail": [round(v * 255) for v in np.median(rail_px, 0)], "edge": [round(v * 255) for v in front * 0.8]}
import json as _json
open("out/blind.js", "w").write("const BLIND_COLOURS = " + _json.dumps(colours) + ";\n")
print("wrote out/{day,night}_{dark,open,lit,veil,front}.png and out/blind.js")

# ---------------------------------------------------------------- what the walking character needs (walk.js)
def furniture(name, *pieces):
    """Mask of these pieces (drawn over the character when it is behind them) and their box on the page."""
    mask = np.maximum.reduce([footprint(p) for p in pieces])
    ys, xs = np.nonzero(mask > 0.5)
    if not len(xs):
        return None
    rgba = np.dstack([np.ones((H, W, 3)), mask])
    Image.fromarray((rgba * 255).round().astype(np.uint8), "RGBA").save(f"out/occ_{name}.png")
    return {"name": name, "x0": int(xs.min()), "x1": int(xs.max()), "bottom": int(ys.max())}


blocks, occluders = [], []
desk = furniture("desk", "desk", "pc", "monitor_display", "keyboard", "mouse", "desk_microphone", "mug", "bmo")
if desk:      # the L-shaped footprint, from the room's camera (see make_desk.py)
    blocks.append([[145, 341], [257, 341], [230, 359], [181, 359], [116, 395], [21, 395]])
    occluders.append({"file": "out/occ_desk.png", "base": 350})
chair = furniture("chair", "chair")
if chair:
    x0, x1, y = chair["x0"] + 8, chair["x1"] - 8, chair["bottom"]
    blocks.append([[x0, y - 17], [x1, y - 17], [x1, y], [x0, y]])
    occluders.append({"file": "out/occ_chair.png", "base": y - 4})
for name, pieces in (("rack", ("rack", "shelf")), ("bed", ("bed",))):
    box = furniture(name, *pieces)
    if box:
        x0, x1, y = box["x0"], box["x1"], box["bottom"]
        blocks.append([[x0 + 2, 338], [x1 - (10 if name == "bed" else 2), 338], [x1 - 2, y], [x0 + 2, y]])
        occluders.append({"file": f"out/occ_{name}.png", "base": y})
open("out/world.js", "w").write("const WORLD = " + _json.dumps({"blocks": blocks, "occluders": occluders}) + ";" + chr(10))
print("wrote out/world.js")

# ---------------------------------------------------------------- ceiling lamps: light the page adds on top (additive)
LAMPS = {"left": (270, 40), "right": (665, 40)}                    # page pixels; the page draws the fixtures here
for side, (lx, ly) in LAMPS.items():
    halo = np.clip(1 - np.hypot((X - lx) / 120, (Y - ly) / 34), 0, 1) ** 1.5 * 0.55          # on the ceiling
    spread = 55 + np.clip(Y - ly, 0, None) * 0.75                                              # widening cone downward
    cone = np.clip(1 - np.abs(X - lx) / spread, 0, 1) ** 0.8 * np.clip((Y - 58) / 40, 0, 1) * np.clip(1 - (Y - ly) / 520, 0, 1)
    pool = np.clip(1 - np.hypot((X - lx) / 230, (Y - 400) / 95), 0, 1) ** 1.1                   # on the floor
    fill = np.clip(1 - np.hypot((X - lx) / 520, (Y - 200) / 380), 0, 1)                         # soft bounce light
    field = halo + cone * 0.55 + pool * 0.55 + fill * 0.38
    glow = img * field[..., None] * np.array([1.0, 0.84, 0.60])
    glow *= 1 - front_area * bare[..., None]                       # the window view is outside: lamps don't light it
    vig = np.clip((X / W - 0.5) ** 2 * 1.3 + (Y / H - 0.5) ** 2 * 1.6, 0, 1)
    glow *= (1 - 0.4 * vig)[..., None]
    blocked = sunlight.floor_shadow(MASKS, lamp_x=lx)                      # furniture blocks this lamp's light
    glow *= (1 - 0.8 * blocked)[..., None]
    save(f"lamp_{side}", gaussian_filter(glow, (0.4, 0.4, 0)))
print("wrote out/lamp_left.png out/lamp_right.png")


# ---------------------------------------------------------------- hover areas for the page (mask per clickable thing)
furniture("hover_computer", "desk", "monitor_display", "keyboard", "mouse", "desk_microphone", "mug", "bmo")
furniture("hover_pc", "pc")
print("wrote out/occ_hover_computer.png out/occ_hover_pc.png")

# ---------------------------------------------------------------- hover areas as data (local files can't be read back by the page)
from scipy.ndimage import binary_fill_holes, binary_dilation


def runs_of(m):
    out = []
    for y in range(H):
        xs = np.nonzero(m[y])[0]
        if len(xs):
            cut = np.nonzero(np.diff(xs) > 1)[0]
            for a, b in zip(np.r_[0, cut + 1], np.r_[cut, len(xs) - 1]):
                out.append([int(y), int(xs[a]), int(xs[b]) + 1])
    return out


hover = {}
chair = footprint("chair") > 0.5
for name, pieces in (("computer", ("desk", "pc", "monitor_display", "keyboard", "mouse", "desk_microphone", "mug", "bmo")),):
    m = binary_fill_holes(np.maximum.reduce([footprint(p) for p in pieces]) > 0.5)        # outer silhouette only
    edge = binary_dilation(m, iterations=2) & ~m & ~chair                                 # 1 art-pixel line, behind the chair
    ys, xs = np.nonzero(m)
    hover[name] = {"runs": runs_of(m & ~chair), "edge": runs_of(edge), "label": [int((xs.min() + xs.max()) / 2), int(ys.min()) - 8]}
open("out/hover.js", "w").write("const HOVER = " + _json.dumps(hover) + ";" + chr(10))
print("wrote out/hover.js")
