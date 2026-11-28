"""Asks a top image model to repaint parts/source/desk_blockout.png (the perspective-correct blockout) in the room's art style,
keeping every edge where it is. Saves parts/source/desk_pro_raw.png and prints the crop box it covers."""
import base64, io, json, sys, urllib.request, winreg
from PIL import Image

key = winreg.QueryValueEx(winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment"), "OPENAI_API_KEY")[0]
assert key.startswith("sk-or-")
piece = Image.open("parts/source/desk_blockout.png").convert("RGBA")
p = json.load(open("parts/source/desk_blockout.json"))
x0, y0, w, h = 20, 420, 520, 416                    # 5:4 window around the table
guide = Image.new("RGBA", (w, h), (255, 0, 255, 255))
guide.alpha_composite(piece, (p["x"] - x0, p["y"] - y0))
guide.convert("RGB").resize((w * 2, h * 2), Image.LANCZOS).save("parts/source/desk_guide.png")


def uri(im, longest):
    im = im.convert("RGB"); im.thumbnail((longest, longest)); b = io.BytesIO(); im.save(b, "PNG")
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()


prompt = ("Image 1 is an exact geometry guide on a magenta background: an EMPTY black L-shaped corner desk with a black steel "
  "frame. Its perspective and structure are already correct for the game room and for my real desk. Paint the finished game "
  "sprite directly over it, keeping the same canvas framing: every tabletop edge, post, rail, rung, floor bar and strut stays "
  "at the same pixel position, angle, length and thickness - do not move, rotate, rescale, add or remove any part of the frame. "
  "Style: match image 2, the game's art, exactly (detailed clean pixel art, thin dark outlines, soft cel shading, bevelled "
  "highlights and subtle reflections on the black tabletop and square steel tubes). Images 3 to 5 are real photos of my desk: "
  "use them only for the material and joints of the table (matte black top, square tube frame, small bolts at the joints). "
  "The table is completely EMPTY: no monitor, no computer, no keyboard, no objects, no cables, no chair. Everything else stays "
  "one flat solid pure magenta (#FF00FF), including between all the bars and along the whole bottom: no wall, no floor, "
  "no shadow, no fade.")
body = {"model": "google/gemini-3-pro-image", "modalities": ["image", "text"],
        "image_config": {"aspect_ratio": "5:4", "image_size": "2K"},
        "messages": [{"role": "user", "content": [{"type": "text", "text": prompt},
          {"type": "image_url", "image_url": {"url": uri(guide.resize((w * 2, h * 2), Image.LANCZOS), 1200)}},
          {"type": "image_url", "image_url": {"url": uri(Image.open("v1/room.png").crop((0, 330, 640, 800)), 1280)}},
          *[{"type": "image_url", "image_url": {"url": uri(Image.open(p), 1000)}} for p in sys.argv[1:]]]}]}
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
out.save("parts/source/desk_pro_raw.png")
json.dump({"box": [x0, y0, w, h]}, open("parts/source/desk_pro_box.json", "w"))
print("saved", out.size, "covers room box", (x0, y0, w, h), "| cost:", r.get("usage", {}).get("cost"))
