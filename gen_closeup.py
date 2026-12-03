"""Pixel-art close-up of the desk, shown when the computer is clicked (about $0.14).

  python gen_closeup.py <photos...>     -> sprites/desk_closeup.png
"""
import base64
import io
import json
import sys
import urllib.request
import winreg
import numpy as np
from PIL import Image

key = winreg.QueryValueEx(winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment"), "OPENAI_API_KEY")[0]
assert key.startswith("sk-or-")


def uri(im, n):
    im = im.convert("RGB")
    im.thumbnail((n, n))
    b = io.BytesIO()
    im.save(b, "PNG")
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()


style = Image.open("out/day_dark.png")
prompt = ("Draw a pixel-art game close-up scene of my computer desk, seen from my chair, like the first photo's view. Use the "
          "photos only for what is on the desk and how it looks. CLEAN UP the desk: show ONLY a curved black ultrawide monitor "
          "on a stand (its screen shows a dark code editor on the left and a browser with a small pink pixel-art room on the "
          "right), a black mechanical keyboard with white key legends, a pink wireless mouse, a white coffee mug, a black "
          "podcast microphone with a green glow on a round stand, and the black PC tower with a tempered-glass side and glowing "
          "pink-purple fans on the right corner of the desk. The desk is a plain clean matte black desktop - no cables, no "
          "tools, no wrappers, no tissue box, no cloth, no clutter, no remote, no power bank, no figures. Behind it: the dark "
          "zebra roller blind on a soft pink-beige wall. Warm evening mood with soft monitor glow. Style: crisp pixel art in "
          "the style of the last image (a pixel-art room from the same game): visible square pixels, clean dark outlines, flat "
          "2-3 tone shading, no blur, no photo texture, no text other than tiny unreadable code lines on screen.")
refs = [(Image.open(p), 900) for p in sys.argv[1:]] + [(style, 900)]
body = {"model": "google/gemini-3-pro-image", "modalities": ["image", "text"],
        "image_config": {"aspect_ratio": "16:9", "image_size": "2K"},
        "messages": [{"role": "user", "content": [{"type": "text", "text": prompt}] +
                      [{"type": "image_url", "image_url": {"url": uri(im, n)}} for im, n in refs]}]}
req = urllib.request.Request("https://openrouter.ai/api/v1/chat/completions", json.dumps(body).encode(),
                             {"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
r = json.load(urllib.request.urlopen(req, timeout=400))
imgs = r["choices"][0]["message"].get("images") or []
if not imgs:
    sys.exit("no image: " + str(r["choices"][0]["message"].get("content"))[:400])
raw = Image.open(io.BytesIO(base64.b64decode(imgs[0]["image_url"]["url"].split(",", 1)[1]))).convert("RGB")
raw.save("parts/source/desk_closeup_raw.png")
# onto the room's pixel grid: 418 x 235 art pixels, 48 colours
small = raw.resize((418, 235), Image.BOX).quantize(48, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
small.convert("RGB").save("sprites/desk_closeup.png")
print("sprites/desk_closeup.png | cost:", r.get("usage", {}).get("cost"))
