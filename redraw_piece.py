"""Redraws one piece in the rack's crisp pixel style through OpenRouter (the same model that made the rack),
keeping its place, size and angle. If parts/source/<name>_guide.png exists it is used as the shape reference.

  python redraw_piece.py paint <name> <aspect> "<description>"    about $0.14, saves parts/source/<name>_crisp_raw.png
  python redraw_piece.py cut <name>                               snaps it to the page's pixel grid -> parts/<file>
Then: python compose.py && python render.py
"""
import base64
import io
import json
import sys
import numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation, label

GREEN = (0, 255, 0, 255)
name = sys.argv[2]
layout = json.load(open("layout.json", encoding="utf-8"))
piece = next(p for p in layout["pieces"] if p["name"] == name)
backup = f"parts/source/{name}_before_flash.png"


def paint(aspect, what):
    import urllib.request
    import winreg
    key = winreg.QueryValueEx(winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment"), "OPENAI_API_KEY")[0]
    assert key.startswith("sk-or-")
    old = Image.open(f"parts/{piece['file']}").convert("RGBA")
    old.save(backup)
    k = max(1, 1000 // max(old.size))
    big = old.resize((old.width * k, old.height * k), Image.NEAREST)
    ratio = eval(aspect.replace(":", "/"))
    w = max(big.width + 60, round((big.height + 60) * ratio))
    ref = Image.new("RGBA", (w, round(w / ratio)), GREEN)
    ref.alpha_composite(big, ((ref.width - big.width) // 2, (ref.height - big.height) // 2))
    import os
    if os.path.exists(f"parts/source/{name}_guide.png"):          # a large hand-made outline gives the model the angle
        ref = Image.open(f"parts/source/{name}_guide.png").convert("RGBA")
    rack = Image.open("parts/rack.png").convert("RGBA")
    style = Image.new("RGBA", (rack.width + 40, rack.height + 40), GREEN)
    style.alpha_composite(rack, (20, 20))

    def uri(im, n):
        im = im.convert("RGB")
        im.thumbnail((n, n))
        b = io.BytesIO()
        im.save(b, "PNG")
        return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()

    prompt = (f"Image 1 is a game sprite of {what} on a pure green background. Redraw it as a CRISP pixel-art sprite in exactly "
              "the style of image 2 (the clothes rack from the same game): clearly visible square pixels on one even grid, "
              "hard-edged 1-pixel dark outlines, flat colour blocks with 2-3 shades per material, strong contrast, small bright "
              "highlight pixels, no blur, no soft gradients, no anti-aliasing, no glow, no noise. Keep the SAME object, the same "
              "camera angle, perspective, proportions, position and size in the same canvas framing as image 1 - only make it "
              "cleaner and sharper. Everything that is not the object stays one flat solid pure green (#00FF00): no floor, no "
              "shadow, no text.")
    body = {"model": "google/gemini-3.1-flash-image", "modalities": ["image", "text"],
            "image_config": {"aspect_ratio": aspect},
            "messages": [{"role": "user", "content": [{"type": "text", "text": prompt},
                          {"type": "image_url", "image_url": {"url": uri(ref, 1200)}},
                          {"type": "image_url", "image_url": {"url": uri(style, 900)}}]}]}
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
    out.save(f"parts/source/{name}_crisp_raw.png")
    print(name, "saved", out.size, "| cost:", r.get("usage", {}).get("cost"))


def cut():
    art = np.asarray(Image.open(f"parts/source/{name}_crisp_raw.png").convert("RGB"), float) / 255
    r, g, b = art[..., 0], art[..., 1], art[..., 2]
    green = np.abs(art - art[3, 3]).sum(-1) < 0.35
    green |= binary_dilation(green, iterations=4) & (g > r * 1.25) & (g > b * 1.25) & (g > 0.2)      # fringe
    keep = ~green
    blobs, _ = label(keep)
    sizes = np.bincount(blobs.ravel())
    sizes[0] = 0
    keep = sizes[blobs] >= sizes.max() * 0.01
    ys, xs = np.nonzero(keep)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    rgba = np.dstack([np.where(keep[..., None], art, 0), keep])[y0:y1, x0:x1]
    old = Image.open(backup).convert("RGBA")
    bx0, by0, bx1, by1 = old.getbbox()
    # one art pixel = 2 room pixels = 1 pixel on the page
    w = max(1, round((bx1 - bx0) / 2))
    h = max(1, round(rgba.shape[0] * w / rgba.shape[1]))
    small = np.asarray(Image.fromarray((rgba * 255).astype(np.uint8), "RGBA").resize((w, h), Image.BOX)).astype(float)
    alpha = small[..., 3] > 110
    colour = np.clip(small[..., :3] * (255 / np.maximum(small[..., 3:], 1)), 0, 255)       # undo darkening at edges
    flat = Image.fromarray(colour.astype(np.uint8), "RGB").quantize(40, method=Image.MEDIANCUT, dither=Image.NONE).convert("RGB")
    out = Image.fromarray(np.dstack([np.asarray(flat), alpha * 255]).astype(np.uint8), "RGBA")
    out = out.resize((w * 2, h * 2), Image.NEAREST)
    out.save(f"parts/{piece['file']}")
    cx = piece["x"] + (bx0 + bx1) / 2                                                      # same centre, same floor line
    bottom = piece["y"] + by1
    piece.update(x=int(round((cx - out.width / 2) / 2)) * 2, y=int(round((bottom - out.height) / 2)) * 2)
    json.dump(layout, open("layout.json", "w", encoding="utf-8"), indent=2)
    print(name, out.size, "at", piece["x"], piece["y"])


if sys.argv[1] == "paint":
    paint(sys.argv[3], sys.argv[4])
else:
    cut()
