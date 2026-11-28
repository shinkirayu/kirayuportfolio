"""The things on the desk, each as its own piece: pc, monitor, mic, keyboard, mouse.

  python items.py guide                 draw grey blocks in the room's perspective (free)
  python items.py paint <photos...>     a top image model paints all blocks in one picture (about $0.14)
  python items.py cut                   cut them apart -> parts/<name>.png + layout.json, then compose.py + render.py
Room units as in make_desk.py. The picture covers BOX of the room.
"""
import base64
import io
import json
import sys
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import binary_dilation, distance_transform_edt, label

W, H = 1672, 941
BOX = (110, 330, 400, 320)                          # x, y, w, h (5:4)
TOP = 113
NAMES = ["pc", "monitor", "mic", "keyboard", "mouse"]     # back to front


def P(X, Y, s):
    return (913 + X * s, 410 + Y * s)


def shapes():
    """name -> list of (polygon in room pixels, grey tone)."""
    def block(x0, x1, y0, y1, s0, s1):
        return [([P(x1, y0, s0), P(x1, y0, s1), P(x1, y1, s1), P(x1, y1, s0)], 128),
                ([P(x0, y0, s1), P(x1, y0, s1), P(x1, y1, s1), P(x0, y1, s1)], 150),
                ([P(x0, y0, s0), P(x1, y0, s0), P(x1, y0, s1), P(x0, y0, s1)], 180)]

    def oval(cx, cy, rx, ry, tone):
        t = np.linspace(0, 2 * np.pi, 28)
        return ([(cx + rx * np.cos(a), cy + ry * np.sin(a)) for a in t], tone)

    # curved screen: top and bottom edges bow slightly away in the middle
    u = np.linspace(0, 1, 13)
    left, right = (-602, 1.30), (-532, 1.08)
    def edge(height):
        pts = []
        for t in u:
            X = left[0] + (right[0] - left[0]) * t - 14 * np.sin(np.pi * t)
            s = left[1] + (right[1] - left[1]) * t
            pts.append(P(X, TOP - height, s))
        return pts
    cx, cy = P(-575, TOP - 2, 1.185)
    monitor = [oval(cx, cy, 30, 6, 150), ([(cx - 5, cy), (cx + 5, cy), (cx + 5, cy - 28), (cx - 5, cy - 28)], 128),
               (edge(94) + edge(22)[::-1], 160)]
    mx, my = P(-523, TOP - 1, 1.072)
    mic = [oval(mx, my, 13, 4, 140), ([(mx - 2, my), (mx + 2, my), (mx + 2, my - 16), (mx - 2, my - 16)], 128),
           ([(mx - 9, my - 15), (mx + 9, my - 15), (mx + 9, my - 52), (mx - 9, my - 52)], 165), oval(mx, my - 52, 9, 3, 185)]
    kb_top = [P(-562, TOP - 6, 1.345), P(-521, TOP - 6, 1.345), P(-496, TOP - 6, 1.215), P(-537, TOP - 6, 1.215)]
    keyboard = [(kb_top, 175), ([kb_top[1], kb_top[2], P(-496, TOP, 1.215), P(-521, TOP, 1.345)], 128),
                ([kb_top[0], kb_top[1], P(-521, TOP, 1.345), P(-562, TOP, 1.345)], 150)]
    ox, oy = P(-490, TOP - 4, 1.165)
    mouse = [oval(ox, oy, 12, 6, 160)]
    return {"pc": block(-496, -428, TOP - 96, TOP, 1.015, 1.095), "monitor": monitor, "mic": mic,
            "keyboard": keyboard, "mouse": mouse}


def masks(size):
    """One mask per item, in the painted picture's pixels."""
    k = size[0] / BOX[2]
    out = {}
    for name, polys in shapes().items():
        m = Image.new("L", size)
        d = ImageDraw.Draw(m)
        for pts, _ in polys:
            d.polygon([((x - BOX[0]) * k, (y - BOX[1]) * k) for x, y in pts], fill=255)
        out[name] = np.asarray(m) > 0
    return out


def guide():
    k = 3
    im = Image.new("RGB", (BOX[2] * k, BOX[3] * k), (0, 255, 0))
    d = ImageDraw.Draw(im)
    every = shapes()
    for name in NAMES:
        for pts, tone in every[name]:
            d.polygon([((x - BOX[0]) * k, (y - BOX[1]) * k) for x, y in pts], fill=(tone, tone, tone + 6), outline=(20, 18, 24))
    im.save("parts/source/items_guide.png")
    print("wrote parts/source/items_guide.png")


def paint(photos):
    import urllib.request
    import winreg
    key = winreg.QueryValueEx(winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment"), "OPENAI_API_KEY")[0]
    assert key.startswith("sk-or-")

    def uri(im, longest):
        im = im.convert("RGB")
        im.thumbnail((longest, longest))
        b = io.BytesIO()
        im.save(b, "PNG")
        return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()

    prompt = (
        "Image 1 is an exact geometry guide on a pure green background: five separate grey placeholder shapes standing on an "
        "(invisible) desk, already in the correct perspective for a game room. Paint a finished game sprite over each shape, "
        "keeping each one at the same position, size and angle in the same canvas framing; keep the green gaps between them so "
        "they stay five separate objects. Do not draw a desk, table, wall, floor, shadow, cable or any extra object. "
        "The five shapes: (a) the wide curved panel with a stand = my curved ultrawide monitor: thin black bezel, black "
        "stand; on screen, a dark code editor on the left half and a browser window showing a small pink pixel-art room on the "
        "right half. (b) the tall box on the right = my black PC tower with a tempered-glass side facing the viewer: inside, "
        "three glowing pink fans along the bottom with purple light bars, two pink fans on the inner right side, a round pump "
        "with a small green logo, rainbow-lit RAM sticks, black tubes and a graphics card. (c) the small upright cylinder = my "
        "black microphone: cylindrical mesh body with a blue-teal glow, black shock-mount ring, round base. (d) the flat slab "
        "= my compact black mechanical keyboard with small white key legends. (e) the small oval = my pink wireless mouse "
        "(raspberry pink). Images 2 to 4 are real photos of these objects. "
        "Style: clean detailed pixel art with thin dark outlines and soft cel shading like image 5, crisp edges, no blur, no "
        "glow spilling into the background. Everything that is not one of the five objects must be exactly flat pure green "
        "(#00FF00).")
    refs = [(Image.open("parts/source/items_guide.png"), 1200)] + [(Image.open(p), 1100) for p in photos] + \
           [(Image.open("v1/room.png").crop((100, 412, 365, 545)), 800)]
    body = {"model": "google/gemini-3-pro-image", "modalities": ["image", "text"],
            "image_config": {"aspect_ratio": "5:4", "image_size": "2K"},
            "messages": [{"role": "user", "content": [{"type": "text", "text": prompt}] +
                          [{"type": "image_url", "image_url": {"url": uri(im, n)}} for im, n in refs]}]}
    req = urllib.request.Request("https://openrouter.ai/api/v1/chat/completions", json.dumps(body).encode(),
                                 {"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    try:
        r = json.load(urllib.request.urlopen(req, timeout=400))
    except urllib.error.HTTPError as e:
        sys.exit(f"HTTP {e.code}: {e.read()[:500]}")
    imgs = r["choices"][0]["message"].get("images") or []
    if not imgs:
        sys.exit("no image: " + str(r["choices"][0]["message"].get("content"))[:500])
    out = Image.open(io.BytesIO(base64.b64decode(imgs[0]["image_url"]["url"].split(",", 1)[1])))
    out.save("parts/source/items_raw.png")
    print("saved parts/source/items_raw.png", out.size, "| cost:", r.get("usage", {}).get("cost"))


# Outline of each item in the painted picture (2155-wide preview pixels).
CUTS = {
    "pc": [(1390, 505), (2065, 505), (2065, 1205), (1390, 1205)],
    "monitor": [(92, 566), (1232, 541), (1232, 969), (92, 1076)],              # screen and bezel only
    "mic": [(1230, 778), (1388, 778), (1388, 1112), (1230, 1112)],
    "keyboard": [(545, 1300), (600, 1284), (1030, 1210), (1092, 1208), (1228, 1297), (1228, 1325), (678, 1462), (545, 1360)],
    "mouse": [(1170, 1140), (1390, 1140), (1390, 1266), (1170, 1266)],
}
INK, DARK, MID, GLINT = (16, 13, 20, 255), (27, 24, 32, 255), (44, 40, 52, 255), (92, 84, 108, 255)
SS = 3                                                            # drawn large, scaled down: clean edges


def art_of(name):
    """The item cut out of the painted picture (full painted resolution, transparent around it)."""
    art = Image.open("parts/source/items_raw.png").convert("RGB")
    a = np.asarray(art, float) / 255
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    green = np.abs(a - a[3, 3]).sum(-1) < 0.35
    green |= binary_dilation(green, iterations=3) & (g > r * 1.3) & (g > b * 1.3) & (g > 0.25)      # green fringe
    k = art.width / 2155
    m = Image.new("L", art.size)
    ImageDraw.Draw(m).polygon([(x * k, y * k) for x, y in CUTS[name]], fill=255)
    keep = ~green & (np.asarray(m) > 0)
    blobs, _ = label(keep)
    sizes = np.bincount(blobs.ravel())
    sizes[0] = 0
    keep = sizes[blobs] >= sizes.max() * 0.04                    # drop stray specks
    return Image.fromarray((np.dstack([np.where(keep[..., None], a, 0), keep]) * 255).astype(np.uint8), "RGBA")


def room_layer():
    return Image.new("RGBA", (W * SS, H * SS))


def flat(layer, points, colour):
    pts = [(x * SS, y * SS) for x, y in points]
    d = ImageDraw.Draw(layer)
    d.polygon(pts, fill=colour)
    d.line(pts + [pts[0]], fill=INK, width=SS + 1, joint="curve")


def warp(layer, art, source, target):
    """Maps the quad `source` (preview pixels of the painted picture) onto the quad `target` (room pixels)."""
    k = art.width / 2155
    rows, rhs = [], []
    for (u, v), (x, y) in zip(source, target):
        u, v, x, y = u * k, v * k, x * SS, y * SS
        rows += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]
        rhs += [u, v]
    coeffs = np.linalg.solve(rows, rhs)
    layer.alpha_composite(art.transform(layer.size, Image.PERSPECTIVE, tuple(coeffs), Image.BICUBIC))


def stand_on(layer, art, centre, bottom, width):
    """Scales an upright cut-out to `width` and stands it with its bottom centre at (centre, bottom)."""
    art = art.crop(art.getbbox())
    size = (round(width * SS), round(art.height * width * SS / art.width))
    small = art.resize(size, Image.LANCZOS)
    at = Image.new("RGBA", layer.size)
    at.paste(small, (round(centre * SS - size[0] / 2), round(bottom * SS - size[1])))
    layer.alpha_composite(at)


def save(name, layer, layout):
    im = layer.resize((W, H), Image.LANCZOS)
    a = np.asarray(im).copy()
    a[..., 3] = np.where(a[..., 3] > 110, 255, 0)
    im = Image.fromarray(a, "RGBA")
    x0, y0, x1, y1 = im.getbbox()
    im.crop((x0, y0, x1, y1)).save(f"parts/{name}.png")
    layout["pieces"].append({"name": name, "file": f"{name}.png", "x": x0, "y": y0})
    print(f"parts/{name}.png {x1 - x0}x{y1 - y0} at {x0},{y0}")


def lerp(a, b, t):
    return a + (b - a) * t


def part_of(art, quad):
    """Only the pixels of `art` inside `quad` (preview pixels of the painted picture)."""
    k = art.width / 2155
    m = Image.new("L", art.size)
    ImageDraw.Draw(m).polygon([(x * k, y * k) for x, y in quad], fill=255)
    out = art.copy()
    out.putalpha(Image.composite(art.getchannel("A"), m, m))
    return out


def cut():
    """Lays the things out like the photo of the real desk: the curved monitor stands diagonally across the corner
    facing the chair, the keyboard parallel in front of it, mouse and mic to its right, and the PC in the corner
    turned so we see its rear panel (left) and its glass side (right). Plan positions are (X, s) on the table."""
    layout = json.load(open("layout.json", encoding="utf-8"))
    layout["pieces"] = [p for p in layout["pieces"] if p.get("name") not in NAMES]

    # ------------------------------------------------------------ PC
    pc = room_layer()
    P0, P1, P2, P3 = (-516, 1.014), (-455, 1.08), (-402, 1.036), (-460, 1.002)     # rear-left, near, right, back
    tall = 96
    at = lambda p, h: P(p[0], TOP - h, p[1])
    flat(pc, [at(P0, tall), at(P1, tall), at(P2, tall), at(P3, tall)], MID)          # top

    def rear(u, v):
        top = lerp(np.array(at(P0, tall)), np.array(at(P1, tall)), u)
        bottom = lerp(np.array(at(P0, 0)), np.array(at(P1, 0)), u)
        return tuple(lerp(top, bottom, v))

    flat(pc, [rear(0, 0), rear(1, 0), rear(1, 1), rear(0, 1)], DARK)
    d = ImageDraw.Draw(pc)

    def dot(u, v, r, colour):
        x, y = rear(u, v)
        d.ellipse((x * SS - r, y * SS - r, x * SS + r, y * SS + r), fill=colour)

    def panel(u0, v0, u1, v1, colour):
        d.polygon([(x * SS, y * SS) for x, y in (rear(u0, v0), rear(u1, v0), rear(u1, v1), rear(u0, v1))], fill=colour)

    for i in range(7):                                           # mesh with the glowing rear fan behind it
        for j in range(11):
            u, v = 0.34 + i * 0.095, 0.08 + j * 0.043
            glow = max(0.0, 1 - ((u - 0.63) / 0.34) ** 2 - ((v - 0.29) / 0.24) ** 2)
            dot(u, v, 4, (int(52 + 203 * glow), int(32 + 50 * glow), int(64 + 168 * glow), 255))
    dot(0.63, 0.29, 7, (28, 18, 34, 255))                        # fan hub
    panel(0.07, 0.07, 0.25, 0.52, (14, 12, 18, 255))             # port column
    ports = [(120, 116, 130, 255)] * 3 + [(230, 150, 90, 255), (110, 200, 130, 255), (110, 160, 230, 255)]
    for j, colour in enumerate(ports):
        panel(0.11, 0.11 + j * 0.065, 0.21, 0.145 + j * 0.065, colour)
    for j in range(5):                                           # expansion slots
        panel(0.1, 0.6 + j * 0.066, 0.78, 0.635 + j * 0.066, (58, 50, 70, 255))
    panel(0.84, 0.62, 0.92, 0.9, (150, 60, 170, 255))
    glass = [(1405, 537), (1806, 521), (1806, 1156), (1405, 1086)]                   # glass face in the painted picture
    warp(pc, part_of(art_of("pc"), glass), glass, [at(P1, tall), at(P2, tall), at(P2, 0), at(P1, 0)])
    d = ImageDraw.Draw(pc)
    for edge in ([at(P0, tall), at(P1, tall), at(P2, tall)], [at(P1, tall), at(P1, 0)], [at(P2, tall), at(P2, 0)],
                 [at(P0, 0), at(P1, 0), at(P2, 0)]):
        d.line([(x * SS, y * SS) for x, y in edge], fill=INK, width=SS + 2, joint="curve")
    d.line([((x + 1.4) * SS, y * SS) for x, y in (at(P1, tall - 3), at(P1, 3))], fill=GLINT, width=SS)
    save("pc", pc, layout)

    # ------------------------------------------------------------ curved monitor across the corner
    mon = room_layer()
    A, B = (-574, 1.245), (-489, 1.055)                          # left (near) and right (far) ends of the screen

    def on_arc(u, h, back=0.0):
        return P(lerp(A[0], B[0], u) - (12 * np.sin(np.pi * u) + back), TOP - h,
                 lerp(A[1], B[1], u) - (0.007 * np.sin(np.pi * u) + back * 0.0006))

    low, high = 24, 101
    foot = [(-566 + 24 * np.cos(t), 1.14 + 0.028 * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 20)]
    flat(mon, [P(x, TOP - 2, s) for x, s in foot], MID)                              # stand foot
    flat(mon, [P(-560, TOP - 55, 1.15), P(-546, TOP - 55, 1.137), P(-546, TOP - 2, 1.137), P(-560, TOP - 2, 1.15)], DARK)
    steps = np.linspace(0, 1, 17)

    def rim(back):
        return [on_arc(u, high, back) for u in steps] + [on_arc(u, low, back) for u in steps[::-1]]

    flat(mon, rim(7), DARK)                                                          # panel thickness
    flat(mon, [on_arc(0, high, 7), on_arc(0, high), on_arc(0, low), on_arc(0, low, 7)], MID)
    screen = art_of("monitor")
    tl, tr, br, bl = np.array([(94, 568), (1230, 543), (1230, 967), (94, 1074)], float)
    for u0, u1 in zip(steps[:-1], steps[1:]):                    # warped in vertical strips, so it really curves
        u2 = min(1, u1 + 0.006)
        src = [tuple(lerp(tl, tr, u0)), tuple(lerp(tl, tr, u2)), tuple(lerp(bl, br, u2)), tuple(lerp(bl, br, u0))]
        warp(mon, part_of(screen, src), src, [on_arc(u0, high), on_arc(u2, high), on_arc(u2, low), on_arc(u0, low)])
    outline = rim(0)
    ImageDraw.Draw(mon).line([(x * SS, y * SS) for x, y in outline + [outline[0]]], fill=INK, width=SS + 2, joint="curve")
    save("monitor", mon, layout)

    # ------------------------------------------------------------ mic
    mic = room_layer()
    mx, my = P(-462, TOP, 1.095)
    stand_on(mic, art_of("mic"), mx, my + 2, 25)
    save("mic", mic, layout)

    # ------------------------------------------------------------ keyboard, parallel to the monitor
    kb = room_layer()
    back_left, back_right, front_right, front_left = [np.array(c) for c in
                                                      [(-552, 1.245), (-507, 1.113), (-461, 1.134), (-500, 1.285)]]
    lift = 6

    def spot(u, v, y=None):
        X, s = lerp(lerp(back_left, back_right, u), lerp(front_left, front_right, u), v)
        return P(X, TOP - lerp(13, 5, v) if y is None else y, s)      # tilted: the back edge sits higher

    top = [spot(0, 0), spot(1, 0), spot(1, 1), spot(0, 1)]
    flat(kb, [spot(0, 1), spot(1, 1), spot(1, 1, TOP), spot(0, 1, TOP)], DARK)       # front side
    flat(kb, [spot(0, 0), spot(0, 1), spot(0, 1, TOP), spot(0, 0, TOP)], MID)        # left end
    flat(kb, top, (38, 34, 46, 255))
    d = ImageDraw.Draw(kb)
    rows = [[1] * 12 + [2], [1.5] + [1] * 11 + [1.5], [1.8] + [1] * 10 + [2.2], [2.3] + [1] * 9 + [2.7],
            [1.3, 1.3, 1.3, 6.2, 1.3, 1.3, 1.3]]
    for j, widths in enumerate(rows):
        v0, v1 = 0.07 + 0.177 * j, 0.07 + 0.177 * j + 0.13
        u = 0.025
        for width in widths:
            du = 0.95 * width / sum(widths)
            key = [spot(u + 0.007, v0), spot(u + du - 0.007, v0), spot(u + du - 0.007, v1), spot(u + 0.007, v1)]
            d.polygon([(x * SS, y * SS) for x, y in key], fill=(86, 80, 100, 255))
            if width < 3:                                        # white legend
                x, y = spot(u + du / 2, (v0 + v1) / 2)
                d.ellipse((x * SS - 2, y * SS - 1, x * SS + 2, y * SS + 1), fill=(176, 170, 190, 255))
            u += du
    d.line([(x * SS, y * SS) for x, y in (top[3], top[2])], fill=GLINT, width=SS)
    save("keyboard", kb, layout)

    # ------------------------------------------------------------ mouse
    mouse = room_layer()
    ox, oy = P(-424, TOP, 1.122)
    stand_on(mouse, art_of("mouse"), ox, oy + 3, 26)
    save("mouse", mouse, layout)
    json.dump(layout, open("layout.json", "w", encoding="utf-8"), indent=2)


if sys.argv[1] == "guide":
    guide()
elif sys.argv[1] == "paint":
    paint(sys.argv[2:])
else:
    cut()
