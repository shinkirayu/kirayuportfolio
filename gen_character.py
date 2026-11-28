"""The character's sprite sheet (idle + walk), drawn by an image model over a pose guide.

  python gen_character.py paint      about $0.14 -> parts/source/character_raw.png
  python gen_character.py cut        -> sprites/character.png (4 rows x 6 frames) for walk.js
Rows: 0 idle (2 front, 2 side, 2 back) - 1 walk right - 2 walk toward the viewer - 3 walk away.
Walking left is walking right mirrored.
"""
import base64
import io
import json
import math
import os
import sys
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import binary_dilation, label

CW, CH, COLS, ROWS = 256, 512, 6, 4
FW, FH, TALL = 64, 112, 100                        # sheet cell and character height in art pixels
IDLE = ["front", "front", "right", "right", "back", "back"]
LOOK = ("a young adult with messy black hair, fair-tan skin, a dark teal zip hoodie over a light grey t-shirt, "
        "black slim trousers and white sneakers")


def guide():
    """Mannequins showing the exact pose in every cell. Orange = the character's right leg/arm, blue = left."""
    im = Image.new("RGB", (CW * COLS, CH * ROWS), (255, 0, 255))
    d = ImageDraw.Draw(im)
    ORANGE, BLUE, BODY = (240, 140, 40), (50, 110, 230), (150, 150, 158)

    def limb(points, colour, width):
        d.line(points, fill=(20, 20, 24), width=width + 8, joint="curve")
        d.line(points, fill=colour, width=width, joint="curve")

    for row in range(ROWS):
        for col in range(COLS):
            x, y = col * CW + CW // 2, row * CH
            view = IDLE[col] if row == 0 else ["", "right", "front", "back"][row]
            phase = col / COLS * 2 * math.pi
            walking = row > 0
            bob = (-8 if walking and col % 3 == 1 else 0) + (4 if not walking and col % 2 else 0)
            hip, neck = (x, y + 280 + bob), (x, y + 150 + bob)
            for side, colour in ((-1, BLUE), (1, ORANGE)):
                swing = math.sin(phase + (0 if side > 0 else math.pi)) if walking else 0
                if view == "right":
                    a = 0.48 * swing
                    knee = (hip[0] + 95 * math.sin(a), hip[1] + 95 * math.cos(a))
                    bend = a - (0.65 * max(0, math.cos(phase + (0 if side > 0 else math.pi))) if walking else 0)
                    foot = (knee[0] + 100 * math.sin(bend), knee[1] + 100 * math.cos(bend))
                    limb([hip, knee, foot, (foot[0] + 28, foot[1] + 4)], colour, 26)
                    hand = (neck[0] - 70 * math.sin(a), neck[1] + 125)
                    limb([(neck[0], neck[1] + 15), hand], colour, 18)
                else:
                    mirror = side if view == "back" else -side                 # seen from the front, left/right swap
                    lift = 38 * max(0, swing)
                    foot = (x + mirror * 34, y + 475 - lift + bob * 0.3)
                    limb([(x + mirror * 28, hip[1]), (x + mirror * 33, y + 378 - lift * 0.6), foot], colour, 28)
                    limb([(x + mirror * 52, neck[1] + 18), (x + mirror * 68, neck[1] + 130 - 22 * swing * side)], colour, 18)
            limb([neck, hip], BODY, 58 if view == "right" else 86)
            d.ellipse((x - 44, neck[1] - 100, x + 44, neck[1] - 8), fill=BODY, outline=(20, 20, 24), width=5)
            if view == "right":
                d.polygon([(x + 40, neck[1] - 66), (x + 62, neck[1] - 52), (x + 40, neck[1] - 40)], fill=BODY, outline=(20, 20, 24))
            if view == "front":
                for ex in (-18, 18):
                    d.ellipse((x + ex - 6, neck[1] - 60, x + ex + 6, neck[1] - 48), fill=(20, 20, 24))
    return im


def paint():
    import urllib.request
    import winreg
    key = winreg.QueryValueEx(winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment"), "OPENAI_API_KEY")[0]
    assert key.startswith("sk-or-")
    pose = guide()
    pose.save("parts/source/character_guide.png")

    def uri(im, n):
        im = im.convert("RGB")
        im.thumbnail((n, n))
        b = io.BytesIO()
        im.save(b, "PNG")
        return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()

    prompt = (f"Image 1 is a pose guide: a grid of 4 rows x 6 columns of mannequins on a magenta background. Produce a game sprite "
        f"sheet with the SAME grid, the same canvas and exactly one character in every cell, replacing each mannequin in the "
        f"same pose, same position and same size. The character, identical in all 24 cells: {LOOK}. Art style: the pixel art of "
        "a narrative coming-of-age adventure game - slim, semi-realistic anime proportions about 6 heads tall, small clean "
        "face, crisp visible pixels, thin dark outline, soft 3-tone cel shading, muted warm colours - matching the room in "
        "image 2. Follow each pose precisely: row 1 is standing still (cells 1-2 facing the viewer, cells 3-4 facing right in "
        "profile, cells 5-6 seen from behind; the second of each pair is a slight breath: shoulders 1-2 pixels lower). Row 2 is "
        "a six-frame walk cycle facing right in profile. Row 3 is a six-frame walk cycle toward the viewer. Row 4 is a "
        "six-frame walk cycle away from the viewer. The orange and blue colours in the guide only tell which leg and arm is "
        "which - draw normal clothes, not those colours. Keep every character fully inside its cell with magenta space between "
        "them. Flat solid pure magenta (#FF00FF) background, no ground, no shadows, no text, no grid lines.")
    refs = [(pose, 2048), (Image.open("v1/room.png"), 900)]
    body = {"model": "google/gemini-3-pro-image", "modalities": ["image", "text"],
            "image_config": {"aspect_ratio": "3:4", "image_size": "2K"},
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
    out.save("parts/source/character_raw.png")
    print("saved", out.size, "| cost:", r.get("usage", {}).get("cost"))


def cut():
    art = np.asarray(Image.open("parts/source/character_raw.png").convert("RGB"), float) / 255
    r, g, b = art[..., 0], art[..., 1], art[..., 2]
    back = np.abs(art - art[4, 4]).sum(-1) < 0.4
    back |= binary_dilation(back, iterations=3) & (r - g > 0.25) & (b - g > 0.25)          # magenta fringe
    blobs, n = label(~back, structure=np.ones((3, 3)))
    sizes = np.bincount(blobs.ravel())
    sizes[0] = 0
    big = [i for i in range(1, n + 1) if sizes[i] > sizes.max() * 0.35]                     # one blob per figure
    boxes = []
    for i in big:
        ys, xs = np.nonzero(blobs == i)
        boxes.append((i, xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    print("figures found:", len(boxes))
    if len(boxes) != ROWS * COLS:
        sys.exit("expected 24 separate figures; check parts/source/character_raw.png")
    boxes.sort(key=lambda t: (t[2] + t[4]) / 2)
    grid = [sorted(boxes[row * COLS:(row + 1) * COLS], key=lambda t: t[1]) for row in range(ROWS)]
    sheet = Image.new("RGBA", (FW * COLS, FH * ROWS))
    for row, line in enumerate(grid):
        scale = TALL / np.median([y1 - y0 for _, _, y0, _, y1 in line])                      # one scale per row: no pulsing
        floor = None
        for col, (i, x0, y0, x1, y1) in enumerate(line):
            mine = blobs[y0:y1, x0:x1] == i
            rgba = np.dstack([np.where(mine[..., None], art[y0:y1, x0:x1], 0), mine])
            size = (max(1, round((x1 - x0) * scale)), max(1, round((y1 - y0) * scale)))
            small = np.asarray(Image.fromarray((rgba * 255).astype(np.uint8), "RGBA").resize(size, Image.BOX), float)
            alpha = small[..., 3] > 120
            colour = np.clip(small[..., :3] * (255 / np.maximum(small[..., 3:], 1)), 0, 255)
            frame = Image.fromarray(np.dstack([colour, alpha * 255]).astype(np.uint8), "RGBA")
            head = alpha[:max(1, size[1] // 3)]                                              # centre on the head: no jitter
            centre = np.nonzero(head)[1].mean()
            sheet.alpha_composite(frame, (int(round(col * FW + FW / 2 - centre)), row * FH + FH - 4 - size[1]))
    flat = sheet.convert("RGB").quantize(48, method=Image.MEDIANCUT, dither=Image.NONE).convert("RGB")   # one palette
    out = flat.convert("RGBA")
    out.putalpha(sheet.getchannel("A"))
    os.makedirs("sprites", exist_ok=True)
    out.save("sprites/character.png")
    print("sprites/character.png", out.size)


if __name__ == "__main__":
    paint() if sys.argv[1] == "paint" else cut()
