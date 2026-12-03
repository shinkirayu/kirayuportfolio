"""Generates the bunk bed with the same model as the rack (about $0.07).

  python gen_bed.py <bedsheet photo>
  python finish_bed.py      then compose.py and render.py
"""
import base64
import io
import json
import sys
import urllib.request
import winreg
from PIL import Image

key = winreg.QueryValueEx(winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment"), "OPENAI_API_KEY")[0]
assert key.startswith("sk-or-")


def uri(im, n):
    im = im.convert("RGB")
    im.thumbnail((n, n))
    b = io.BytesIO()
    im.save(b, "PNG")
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()


shape = Image.open("parts/source/bed_mirrored_raw.png")           # size, framing and style to keep
front = Image.open("parts/source/bed_photo_front.png")              # the real bed from the room's own angle
photos = [Image.open(p) for p in sys.argv[1:]]                      # other angles, for the tube shapes
rack = Image.open("parts/rack.png").convert("RGBA")
style = Image.new("RGBA", (rack.width + 40, rack.height + 40), (255, 0, 255, 255))
style.alpha_composite(rack, (20, 20))
prompt = ("Image 1 is a real photo of my bunk bed taken straight from the front. Redraw EXACTLY this bed - its frame design, "
          "proportions and layout - as a pixel-art game sprite in the style of image 2 (a clothes rack from the same game): "
          "visible square pixels, hard dark outlines, flat 2-3 tone colour blocks, no blur. Same front-on camera as the photo. "
          "Copy it faithfully: a twin-over-full bunk - the top bunk shorter, the lower bunk longer and sticking out past it on "
          "both sides. Each end: a rounded black tube loop above the top mattress; below the top bunk the tube bends OUTWARD in "
          "a smooth curve and runs down to the outer corner of the longer lower bunk, then a straight leg to the floor; short "
          "ladder rungs between the posts at each end. On the top bunk a guard rail: one long horizontal bar with short posts "
          "at its ends, in the middle of the front. Plain grey mattresses, no pillows, no bedding, no cables. "
          "Draw only the bed. Background: one flat solid pure magenta (#FF00FF) everywhere around and between the frame. "
          "No floor, no wall, no shadow, no text, no labels. The bed fills the image edge to edge.")
refs = [(front, 1000), (style, 800)]
body = {"model": "google/gemini-3.1-flash-image", "modalities": ["image", "text"], "image_config": {"aspect_ratio": "4:3"},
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
out.save("parts/source/bed_v1angle_raw.png")
print("saved", out.size, "| cost:", r.get("usage", {}).get("cost"))
