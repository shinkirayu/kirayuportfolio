"""Isolates pieces of your picture (room_orig.png) onto pure green with a top image model (about $0.14 each).

  python isolate.py desk chair      -> parts/source/<name>_ref_raw.png, covering the room box in <name>_ref_box.json
Then: python cutout.py parts/source/<name>_ref_raw.png <name> --box parts/source/<name>_ref_box.json
"""
import base64
import io
import json
import sys
import urllib.request
import winreg
from PIL import Image

BOX = (0, 380, 540, 432)                             # x, y, w, h in room_orig.png (5:4)
KEEP = ("Output the same picture as image 1 with exactly the same framing: every kept pixel stays at the same position and "
        "size, in the same pixel-art style, colours, shapes and outlines. Do not move, rescale, restyle or add anything. "
        "Crisp clean edges. No shadows, no glow, no smears, no ghost copies. Everything that is not part of the kept subject "
        "(wall, window blinds, light switches, hanging jackets, floor) must be completely replaced with one flat solid pure "
        "green (#00FF00). ")
ASK = {
    "desk": "The kept subject is ONLY the black corner desk with its legs and crossbars, and everything standing on it (the "
            "teal BMO figure, the mug, the monitor, the keyboard and desk mat, the red mouse, the microphone, the purple PC). "
            "Remove the blue gaming chair completely and redraw the desk legs, bars and desktop that the chair was covering. "
            "Remove the grey dining chair at the right edge too.",
    "chair": "The kept subject is ONLY the blue and black gaming chair with its armrests and wheeled base. Remove the desk and "
             "everything on it completely, so that the whole chair is surrounded by pure green, including the gaps between "
             "its armrests and base.",
}

key = winreg.QueryValueEx(winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment"), "OPENAI_API_KEY")[0]
assert key.startswith("sk-or-")
crop = Image.open("room_orig.png").convert("RGB").crop((BOX[0], BOX[1], BOX[0] + BOX[2], BOX[1] + BOX[3]))
big = crop.resize((BOX[2] * 2, BOX[3] * 2), Image.LANCZOS)
b = io.BytesIO()
big.save(b, "PNG")
picture = "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()

for name in sys.argv[1:]:
    body = {"model": "google/gemini-3-pro-image", "modalities": ["image", "text"],
            "image_config": {"aspect_ratio": "5:4", "image_size": "2K"},
            "messages": [{"role": "user", "content": [{"type": "text", "text": KEEP + ASK[name]},
                                                     {"type": "image_url", "image_url": {"url": picture}}]}]}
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
    out.save(f"parts/source/{name}_ref_raw.png")
    json.dump({"box": list(BOX)}, open(f"parts/source/{name}_ref_box.json", "w"))
    print(name, "saved", out.size, "| cost:", r.get("usage", {}).get("cost"))
