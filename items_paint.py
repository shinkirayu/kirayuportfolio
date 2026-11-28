"""Paints the things on the desk in the room's exact perspective, as one piece parts/desk_items.png.

  python items_paint.py paint     grey blocks on your table -> top image model paints them (about $0.14)
  python items_paint.py cut       keeps only the painted objects -> parts/desk_items.png + layout.json
Block positions are in make_desk.py (the `bare` blocks). The table itself is never taken from the painting.
"""
import base64, io, json, shutil, subprocess, sys
import numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation, label

BOX = (16, 332, 600, 480)                            # x, y, w, h in room pixels (5:4)
SRC = "parts/source/"


def blockouts():
    """Table with blocks, and table alone, both on magenta inside BOX."""
    out = []
    for args in (["bare"], ["bare", "table"]):
        subprocess.run([sys.executable, "-I", "make_desk.py", *args], check=True, capture_output=True)
        piece = Image.open(SRC + "desk_blockout.png").convert("RGBA")
        at = json.load(open(SRC + "desk_blockout.json"))
        im = Image.new("RGBA", BOX[2:], (255, 0, 255, 255))
        im.alpha_composite(piece, (at["x"] - BOX[0], at["y"] - BOX[1]))
        out.append(im.convert("RGB"))
    subprocess.run([sys.executable, "-I", "make_desk.py", "table", "final"], check=True, capture_output=True)
    return out


def paint():
    import urllib.request, winreg
    key = winreg.QueryValueEx(winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment"), "OPENAI_API_KEY")[0]
    assert key.startswith("sk-or-")
    guide, _ = blockouts()
    guide.resize((BOX[2] * 2, BOX[3] * 2), Image.NEAREST).save(SRC + "items_guide2.png")

    def uri(im, n):
        im = im.convert("RGB"); im.thumbnail((n, n)); b = io.BytesIO(); im.save(b, "PNG")
        return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()

    prompt = ("Image 1 is an exact geometry guide on a magenta background: a black L-shaped corner desk, with grey placeholder "
      "BLOCKS standing on it and a flat dark-red patch on the desktop. Its perspective is already exactly correct for the game "
      "room. Keep the desk exactly as it is (same position, shape, legs and bars) and keep the same canvas framing. Replace "
      "each placeholder with its object at the same position, size and angle, standing on the desktop in the desk's "
      "perspective (no grey left): the flat dark-red patch is a dark red desk mat; the large tilted flat panel is a wide "
      "curved monitor showing a purple chat app, with a black stand on the small post; the flat block in front of it is a "
      "black mechanical keyboard on the mat; the small flat block to its right is a pink mouse; the thin upright block "
      "behind the mouse is a black podcast microphone on a round stand; the tall block at the back is a black PC tower with "
      "a glass side and glowing purple-pink fans; the small upright block near the front edge is a white mug; the block at "
      "the far left end is a small teal BMO figure (Adventure Time) sitting with its legs hanging. "
      "Image 2 is only a sheet of the objects on their own: copy their design and colours, but NOT their layout or angle - each object must take the exact position, size and perspective of its placeholder in image 1. The desk must be the desk from image 1 with its square posts and two-rail ladder frame, unchanged. Image 3 is the game's art: match "
      "its clean detailed pixel-art style, thin dark outlines and soft cel shading. No chair. Everything else stays one flat "
      "solid pure magenta (#FF00FF): no wall, no floor, no shadow, no fade.")
    sheet = Image.new("RGBA", (900, 420), (255, 0, 255, 255))      # the objects alone, no desk, so they can't be copied in place
    x = 10
    for name in ("monitor", "pc", "keyboard", "mouse", "mug", "bmo"):
        im = Image.open(SRC + f"items_v5/{name}.png").convert("RGBA")
        im = im.resize((im.width * 2, im.height * 2), Image.NEAREST)
        if x + im.width > 890:
            x = 10
        sheet.alpha_composite(im, (x, 10 if name in ("monitor", "pc") else 250)); x += im.width + 15
    refs = [(guide.resize((BOX[2] * 2, BOX[3] * 2), Image.NEAREST), 1200), (sheet, 900),
            (Image.open("v1/room.png").crop((0, 330, 640, 800)), 1000)]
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
    Image.open(io.BytesIO(base64.b64decode(imgs[0]["image_url"]["url"].split(",", 1)[1]))).save(SRC + "items_paint_raw.png")
    print("saved", SRC + "items_paint_raw.png", "| cost:", r.get("usage", {}).get("cost"))


def cut():
    guide, table = blockouts()
    g, t = np.asarray(guide, float) / 255, np.asarray(table, float) / 255
    blocks = np.abs(g - t).sum(-1) > 0.05                       # where the placeholders were
    near = binary_dilation(blocks, iterations=4)
    paint = np.asarray(Image.open(SRC + "items_paint_raw.png").convert("RGB").resize(BOX[2:], Image.LANCZOS), float) / 255
    magenta = np.abs(paint - np.array([1, 0, 1])).sum(-1) < 0.45
    off_table = np.abs(t - np.array([1, 0, 1])).sum(-1) < 0.1      # where the table guide shows background
    diff = np.abs(paint - t).sum(-1)
    keep = ~magenta & (off_table | (near & (blocks | (diff > 0.25))) | (diff > 0.7))   # objects only, never the table
    # objects stand on the tabletop: nothing below its front edge (that would be the painted table again)
    rows = np.arange(t.shape[0])[:, None]
    table_rows = np.where(off_table, t.shape[0], rows)
    first = table_rows.min(0)                                   # top edge of the table in each column
    keep &= (rows <= first[None, :] + 28) & (first[None, :] < t.shape[0])
    pinkish = (paint[..., 0] > 0.55) & (paint[..., 2] > 0.55) & (paint[..., 1] < 0.42)
    keep &= ~(pinkish & binary_dilation(magenta, iterations=2))  # magenta fringe
    blobs, _ = label(keep)
    sizes = np.bincount(blobs.ravel()); sizes[0] = 0
    keep &= sizes[blobs] >= 30
    rgba = np.dstack([paint, keep]).astype(np.float32)
    im = Image.fromarray((rgba * 255).astype(np.uint8), "RGBA")
    x0, y0, x1, y1 = im.getbbox()
    im.crop((x0, y0, x1, y1)).save("parts/desk_items.png")
    layout = json.load(open("layout.json", encoding="utf-8"))
    old = {"mat", "monitor", "pc", "keyboard", "mouse", "mug", "bmo", "mic", "desk_items"}
    pieces = [p for p in layout["pieces"] if p["name"] not in old]
    at = next(i for i, p in enumerate(pieces) if p["name"] == "desk") + 1
    pieces.insert(at, {"name": "desk_items", "file": "desk_items.png", "x": BOX[0] + x0, "y": BOX[1] + y0})
    layout["pieces"] = pieces
    json.dump(layout, open("layout.json", "w", encoding="utf-8"), indent=2)
    print("parts/desk_items.png placed")


if __name__ == "__main__":
    paint() if sys.argv[1] == "paint" else cut()
