"""Bed in the room's real perspective: a 3D blockout in the room camera, painted by a top image model.
  python gen_bed_persp.py guide            -> parts/source/bed_guide.png (free, check it)
  python gen_bed_persp.py paint <photos>   -> parts/source/bed_persp_raw.png (about $0.14)
  python gen_bed_persp.py cut              -> parts/bed.png + layout.json, then compose.py and render.py
Room camera as make_desk.py: page = (913 + X*s, 410 + Y*s); floor Y = 272; back wall s = 1; 212 units ~ 1 m."""
import base64
import io
import json
import sys
import numpy as np
from PIL import Image, ImageDraw

FLOOR = 272
X0, X1 = 180, 600                          # bed length along the back wall (near end close to the right wall)
S_BACK, S_TOP, S_LOW = 1.005, 1.10, 1.18   # back edge, front of the twin top bunk, front of the deeper full lower bunk
Y_LOOP, Y_TOP, Y_TOPB, Y_LOW, Y_LOWB = -100, -58, -14, 150, 205   # loop, top mattress top/bottom, lower mattress top/bottom
SS = 3
BOX_PAD = 30
MAGENTA = (255, 0, 255)


def P(X, Y, s):
    return ((913 + X * s) * SS, (410 + Y * s) * SS)


def draw(d):
    tube_c, mat, mat_side, mat_top = (25, 24, 30), (150, 150, 158), (110, 110, 118), (178, 178, 186)

    def tube(points, w=14):
        pts = [P(*p) for p in points]
        d.line(pts, fill=(0, 0, 0), width=(w + 3) * SS, joint="curve")
        d.line(pts, fill=tube_c, width=w * SS, joint="curve")

    def box(x0, x1, ytop, ybot, s0, s1):
        d.polygon([P(x0, ytop, s0), P(x1, ytop, s0), P(x1, ytop, s1), P(x0, ytop, s1)], fill=mat_top, outline=(0, 0, 0))
        d.polygon([P(x0, ytop, s1), P(x1, ytop, s1), P(x1, ybot, s1), P(x0, ybot, s1)], fill=mat, outline=(0, 0, 0))
        d.polygon([P(x0, ytop, s0), P(x0, ytop, s1), P(x0, ybot, s1), P(x0, ybot, s0)], fill=mat_side, outline=(0, 0, 0))

    def end(X):
        t = np.linspace(0, 1, 8)
        path = [(X, FLOOR, S_BACK), (X, Y_LOOP + 18, S_BACK)]
        path += [(X, Y_LOOP + 18 * (1 - np.sin(a * np.pi / 2)), S_BACK + 0.03 * (1 - np.cos(a * np.pi / 2))) for a in t[1:]]
        path += [(X, Y_LOOP + 18 * (1 - np.cos(a * np.pi / 2)), S_TOP - 0.03 + 0.03 * np.sin(a * np.pi / 2)) for a in t]
        path += [(X, Y_TOPB + 10, S_TOP)]
        path += [(X, Y_TOPB + 10 + 80 * a, S_TOP + (S_LOW - S_TOP) * (1 - np.cos(a * np.pi)) / 2) for a in np.linspace(0, 1, 10)[1:]]
        path += [(X, FLOOR, S_LOW)]
        tube(path)
        for y in (30, 75, 120):                                     # ladder rungs between the back post and the front tube
            tube([(X, y, S_BACK), (X, y, S_TOP + (S_LOW - S_TOP) * min(1, max(0, (y - Y_TOPB - 10) / 80)))], 10)

    end(X0)                                                           # far (left) end first
    box(X0 + 4, X1 - 4, Y_LOW, Y_LOWB, S_BACK + 0.01, S_LOW - 0.01)   # lower full mattress
    d.polygon([P(X0, Y_LOWB, S_LOW), P(X1, Y_LOWB, S_LOW), P(X1, Y_LOWB + 15, S_LOW), P(X0, Y_LOWB + 15, S_LOW)], fill=tube_c, outline=(0, 0, 0))   # lower steel rail
    box(X0 + 4, X1 - 4, Y_TOP, Y_TOPB, S_BACK + 0.01, S_TOP - 0.01)   # top twin mattress
    d.polygon([P(X0, Y_TOPB, S_TOP), P(X1, Y_TOPB, S_TOP), P(X1, Y_TOPB + 14, S_TOP), P(X0, Y_TOPB + 14, S_TOP)], fill=tube_c, outline=(0, 0, 0))   # top steel rail
    tube([(300, Y_TOP, S_TOP), (300, -96, S_TOP), (530, -96, S_TOP), (530, Y_TOP, S_TOP)], 10)   # guard rail
    end(X1)                                                           # near (right) end, against the right wall


def guide():
    im = Image.new("RGB", (1672 * SS, 941 * SS), MAGENTA)
    draw(ImageDraw.Draw(im))
    small = im.resize((1672, 941), Image.LANCZOS)
    mask = (np.abs(np.asarray(small).astype(int) - MAGENTA).sum(-1) > 30).astype(np.uint8) * 255
    x0, y0, x1, y1 = Image.fromarray(mask).getbbox()
    x0, y0, x1, y1 = x0 - BOX_PAD, y0 - BOX_PAD, x1 + BOX_PAD, y1 + BOX_PAD
    w, h = x1 - x0, y1 - y0
    if w / h < 4 / 3:
        w = round(h * 4 / 3)
    else:
        h = round(w * 3 / 4)
    small.crop((x0, y0, x0 + w, y0 + h)).resize((w * 2, h * 2), Image.LANCZOS).save("parts/source/bed_guide.png")
    json.dump({"box": [x0, y0, w, h]}, open("parts/source/bed_persp_box.json", "w"))
    print("guide box", x0, y0, w, h)


def paint(photos):
    import urllib.request
    import winreg
    key = winreg.QueryValueEx(winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment"), "OPENAI_API_KEY")[0]
    assert key.startswith("sk-or-")

    def uri(im, n):
        im = im.convert("RGB")
        im.thumbnail((n, n))
        b = io.BytesIO()
        im.save(b, "PNG")
        return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()

    rack = Image.open("parts/rack.png").convert("RGBA")
    style = Image.new("RGBA", (rack.width + 40, rack.height + 40), MAGENTA + (255,))
    style.alpha_composite(rack, (20, 20))
    prompt = ("Image 1 is an exact 3D geometry guide of my bunk bed on a magenta background, already in the correct camera "
              "perspective for the game room. Paint the finished game sprite directly over it, keeping the same canvas framing: "
              "every tube, mattress edge, rail and rung stays at the same pixel position, angle and size - do not move, rotate, "
              "rescale or flatten it; keep the depth (the mattress tops and the end frames recede toward the upper left). "
              "Images 2 and 3 are real photos of the bed: copy its look - round matte-black tubes with smooth bends, each end a "
              "rounded loop above the top mattress, then the tube curving out toward the viewer to the deeper lower bunk and down "
              "to the floor; short ladder rungs at each end; a guard rail on the top bunk; thick padded mid-grey mattresses on flat "
              "black steel side rails. The tubes are THICK like in the photos - keep the full tube thickness of the guide, do not "
              "thin them. Style: match "
              "image 4 (a clothes rack from the same game): crisp pixel art, visible square pixels, hard dark outlines, flat 2-3 "
              "tone colour blocks, no blur. Everything else stays one flat solid pure magenta (#FF00FF): no wall, no floor, no "
              "shadow, no text.")
    refs = [(Image.open("parts/source/bed_guide.png"), 1400)] + [(Image.open(p), 900) for p in photos] + [(style, 800)]
    body = {"model": "google/gemini-3-pro-image", "modalities": ["image", "text"],
            "image_config": {"aspect_ratio": "4:3", "image_size": "2K"},
            "messages": [{"role": "user", "content": [{"type": "text", "text": prompt}] +
                          [{"type": "image_url", "image_url": {"url": uri(im, n)}} for im, n in refs]}]}
    req = urllib.request.Request("https://openrouter.ai/api/v1/chat/completions", json.dumps(body).encode(),
                                 {"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    r = json.load(urllib.request.urlopen(req, timeout=400))
    imgs = r["choices"][0]["message"].get("images") or []
    if not imgs:
        sys.exit("no image: " + str(r["choices"][0]["message"].get("content"))[:400])
    Image.open(io.BytesIO(base64.b64decode(imgs[0]["image_url"]["url"].split(",", 1)[1]))).save("parts/source/bed_persp_raw.png")
    print("saved | cost:", r.get("usage", {}).get("cost"))


def cut():
    import subprocess
    subprocess.run([sys.executable, "cutout.py", "parts/source/bed_persp_raw.png", "bed", "--box",
                    "parts/source/bed_persp_box.json", "--strip-magenta"], check=True)
    im = np.asarray(Image.open("parts/bed.png").convert("RGBA"), float)
    rgb = im[..., :3]
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    frame = (rgb.mean(-1) < 52) & (abs(r - g) < 14) & (abs(b - g) < 18)
    rgb[frame] *= np.array([28, 26, 32]) / np.array([37, 36, 40])     # the rack's black
    cloth = (im[..., 3] > 127) & ~frame
    rgb[cloth] = rgb[cloth] * np.array([0.8, 0.8, 0.82])            # mattresses: the mid grey of the photos
    im[..., :3] = rgb
    Image.fromarray(im.clip(0, 255).astype(np.uint8), "RGBA").save("parts/bed.png")
    print("bed finished")


if __name__ == "__main__":
    {"guide": guide, "paint": lambda: paint(sys.argv[2:]), "cut": cut}[sys.argv[1]]()
