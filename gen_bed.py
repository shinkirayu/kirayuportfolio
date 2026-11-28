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


shape = Image.open("parts/source/bed_v1angle_olive.png")           # the olive-sheet bed: shape and style to keep
sheets = Image.open(sys.argv[1])                                    # photo of the bedsheet colour

prompt = ("Image 1 is my bunk bed game sprite. Keep it exactly as it is - same black metal frame, camera angle, proportions, "
          "framing, size on the canvas, guard rail, ladder, hanging handle, same crisp pixel-art style with hard outlines and "
          "flat 2-3 tone colour blocks - and change only two things: (1) All bedding on BOTH bunks gets the colour of the bed "
          "set in image 2: a plain medium charcoal grey bedsheet on both mattresses, matching charcoal grey pillowcases for "
          "every pillow, and a grey folded sheet on the top bunk. No olive, cream or blue fabric remains. Use clearly "
          "distinct grey tones (lit top surface lighter, front side darker) so the shapes read. (2) The BOTTOM bunk's "
          "mattress is a thin futon: make it noticeably thinner (about two thirds of its current front height), its top "
          "surface staying where the pillows rest on it and the black frame rail below it staying exactly where it is, so "
          "the bottom of the futon sits on the rail. Background: one flat solid pure magenta (#FF00FF) everywhere around and "
          "between the frame. No floor, no shadow.")
refs = [(shape, 1200), (sheets, 600)]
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
