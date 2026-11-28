"""Puts the room together: parts/background.png + every piece in layout.json -> room.png. Then run render.py."""
import json
from PIL import Image, ImageFilter

room = Image.open("parts/background.png").convert("RGBA")
for p in json.load(open("layout.json", encoding="utf-8"))["pieces"]:
    if p.get("hidden"):
        continue
    piece = Image.open(f"parts/{p['file']}").convert("RGBA")
    if p.get("flip"):
        piece = piece.transpose(Image.FLIP_LEFT_RIGHT)
    # Soft shadow falling down-right onto whatever is behind the piece.
    shadow = Image.new("RGBA", room.size, (36, 18, 30, 0))
    alpha = Image.new("L", room.size)
    alpha.paste(piece.getchannel("A"), (p["x"] + 9, p["y"] + 5))
    shadow.putalpha(alpha.filter(ImageFilter.GaussianBlur(4)).point(lambda v: v * 22 // 100))
    room.alpha_composite(shadow)
    layer = Image.new("RGBA", room.size)
    layer.paste(piece, (p["x"], p["y"]))              # paste, not alpha_composite: allows pieces partly off-screen
    room.alpha_composite(layer)
room.convert("RGB").save("room.png")
print("wrote room.png")
