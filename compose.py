"""Puts the room together on one pixel grid (see pixelate.py):
parts/background.png + every piece in layout.json -> room.png (and parts/background_px.png). Then run render.py."""
import json
from PIL import Image, ImageFilter
import pixelate

bg = pixelate.background(Image.open("parts/background.png"))
SWITCH = Image.open("parts/background.png").convert("RGB").crop((0, 360, 40, 416))
sw = SWITCH.resize((10, 14), Image.BOX).quantize(6, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
import numpy as np
_a = np.asarray(sw.convert("RGB"), float)
_wall = np.median(_a[[0, -1]].reshape(-1, 3), 0)
_a = np.clip(_wall + (_a - _wall) * 1.9, 0, 255)                        # stronger contrast so the button reads
SWITCH = Image.fromarray(_a.astype(np.uint8)).resize((40, 56), Image.NEAREST)   # the light switch: on the grid, crisp
bg.paste(SWITCH, (0, 360))
bg.save("parts/background_px.png")
room = bg.convert("RGBA")
for p in json.load(open("layout.json", encoding="utf-8"))["pieces"]:
    if p.get("hidden"):
        continue
    piece = Image.open(f"parts/{p['file']}").convert("RGBA")
    if p.get("flip"):
        piece = piece.transpose(Image.FLIP_LEFT_RIGHT)
    piece, x, y = pixelate.piece(piece, p["x"], p["y"])
    # Soft shadow falling down-right onto whatever is behind the piece.
    shadow = Image.new("RGBA", room.size, (36, 18, 30, 0))
    alpha = Image.new("L", room.size)
    alpha.paste(piece.getchannel("A"), (x + 8, y + 4))
    shadow.putalpha(alpha.filter(ImageFilter.GaussianBlur(4)).point(lambda v: v * 22 // 100))
    room.alpha_composite(shadow)
    layer = Image.new("RGBA", room.size)
    layer.paste(piece, (x, y))                        # paste, not alpha_composite: allows pieces partly off-screen
    room.alpha_composite(layer)
final = pixelate.grid(room.convert("RGB"))
final.paste(SWITCH, (0, 360))                                          # the switch again, after the grid pass
final.save("room.png")
print("wrote room.png on a", room.width // pixelate.CELL, "x", room.height // pixelate.CELL, "grid")
