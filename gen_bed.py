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


shape = Image.open("parts/source/bed_clean_ends_raw.png")         # angle, size and style to keep
photo = Image.open(sys.argv[1])                                     # the real bed, from another angle
rack = Image.open("parts/rack.png").convert("RGBA")
style = Image.new("RGBA", (rack.width + 40, rack.height + 40), (255, 0, 255, 255))
style.alpha_composite(rack, (20, 20))
prompt = ("Image 1 is my bunk bed game sprite: keep its exact camera angle (straight from the front, long side facing us), its "
          "size and framing on the canvas, its grey bedding and pillows and its crisp pixel-art style matching image 3. "
          "Image 2 is a real photo of the same bed from another angle: copy the FRAME DESIGN from it. Each end frame is made of "
          "round black tubes: two straight vertical posts, a rounded hoop arch on top above the upper bunk, and a second lower "
          "rounded tube that curves down from the post to the lower bunk like a small headboard; the upper bunk has a guard rail "
          "of a few vertical bars; thin flat black side rails hold each mattress. Both ends are seen edge-on and look the same, "
          "mirrored. No ladder sloping away, no hanging handle, no brass brackets. "
          "Background: one flat solid pure magenta (#FF00FF) everywhere around and between the frame. No floor, no shadow.")
refs = [(shape, 1200), (photo, 700), (style, 900)]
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
