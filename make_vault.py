"""Builds the Obsidian vault of reference images and notes: vault/ (open it in Obsidian with "Open folder as vault").

  python make_vault.py <folder with the chat's reference images>
The photos are personal, so vault/ is git-ignored. Generation scripts can read references from vault/refs/.
"""
import json
import os
import shutil
import sys

SRC = sys.argv[1]
V = "vault"
REFS = {
    "style": [("2", "until-then-1"), ("3", "until-then-2"), ("1", "first-ai-room")],
    "room": [("4", "room-layout"), ("5", "room-art-orig"), ("58", "room-photo-front"), ("14", "wall-ridge-issue")],
    "desk": [("11", "desk-photo"), ("12", "desk-legs"), ("19", "table-1"), ("20", "table-2"), ("21", "table-3"),
             ("28", "desk-layout-photo"), ("29", "desk-art-target")],
    "pc-and-items": [("22", "monitor"), ("23", "pc"), ("24", "mic"), ("25", "keyboard-mouse")],
    "rack": [("7", "closet-rack"), ("16", "pegboard-and-parts")],
    "shelf": [("8", "display-shelf-1"), ("9", "display-shelf-2")],
    "bed": [("59", "bed-front-and-angle"), ("60", "bed-top"), ("58", "bed-in-room"), ("54", "bed-end-ladder"),
            ("55", "bed-end-curve"), ("50", "bed-ends"), ("48", "bed-other-angle"), ("36", "bedsheet-colour"),
            ("34", "bed-photo")],
    "blinds": [("45", "bead-chain"), ("31", "blind-1"), ("32", "blind-2")],
    "switch-and-lights": [("18", "switch"), ("51", "ceiling-light")],
}
NOTES = {
    "style": "Until Then look and the room's first versions. **The rack is the style master** for every sprite.",
    "room": "Layout, the room picture the scene is built on, and a photo from the same angle as the game.",
    "desk": "Black L-shaped corner desk: square steel legs, ladder-style frame of two rails with struts.",
    "pc-and-items": "Curved monitor, glass-side PC with pink fans, black mic, compact keyboard, pink mouse.",
    "rack": "Two-part black rack: jacket rail left, pegboard + display shelf and jeans rail right.",
    "shelf": "Light-blue display shelf with Jollibee toy kitchen, lucky cat and Chiikawa figures.",
    "bed": "Black tube twin-over-full bunk. Each end: rounded loop over the top bunk, tube curving out (C-curve) "
           "to the deeper lower bunk, ladder rungs. Guard rail on the top bunk. Grey mattresses. "
           "**Use the front view for the game's angle; the top view shows the lower bunk is deeper.**",
    "blinds": "Zebra (day-and-night) roller blind with a clear bead-chain loop.",
    "switch-and-lights": "Two-gang light switch; flush round ceiling lights.",
}

os.makedirs(f"{V}/.obsidian", exist_ok=True)
json.dump({"attachmentFolderPath": "refs", "showUnsupportedFiles": False}, open(f"{V}/.obsidian/app.json", "w"), indent=2)
index = ["# Kirayu's room - references", "",
         "Reference images for generating the room's pixel art. Open a note, pick the images, and pass their paths to the",
         "generation scripts (they read `vault/refs/...`).", "", "- [[Style guide]]", "- [[Prompt rules]]", ""]
for topic, files in REFS.items():
    os.makedirs(f"{V}/refs/{topic}", exist_ok=True)
    lines = [f"# {topic.replace('-', ' ').title()}", "", NOTES[topic], ""]
    for num, name in files:
        src = os.path.join(SRC, f"{num}.png")
        if not os.path.exists(src):
            continue
        dst = f"refs/{topic}/{name}.png"
        shutil.copy(src, f"{V}/{dst}")
        lines += [f"## {name}", f"![[{dst}]]", f"`vault/{dst}`", ""]
    open(f"{V}/{topic}.md", "w", encoding="utf-8").write("\n".join(lines))
    index.append(f"- [[{topic}]]")
open(f"{V}/Home.md", "w", encoding="utf-8").write("\n".join(index) + "\n")

open(f"{V}/Style guide.md", "w", encoding="utf-8").write("""# Style guide

What makes the sprites look hand-made instead of AI:

- **One pixel grid.** Room picture 1672 x 941; art grid 418 x 235 (1 art pixel = 4 room pixels = 2 page pixels).
  `pixelate.py` snaps every piece to it.
- **Style master: the rack** (`parts/rack.png`). Crisp square pixels, hard dark 1-pixel outlines, flat 2-3 tones per
  material, no blur, no gradients, no texture noise.
- **Black frames** use the rack's black (#1c1a20, highlight #2c2c30), not shiny grey.
- **Same light everywhere:** window on the left, so highlights sit on the upper-left edges.
- **Proportions from real photos**, not from earlier sprites: tubes, legs and mattresses keep their real thickness.
- Small things (BMO, mug, mouse, toys) keep their faces and detail; big things lose speckle.
""")
open(f"{V}/Prompt rules.md", "w", encoding="utf-8").write("""# Prompt rules (what worked)

- **Sprite alone on flat magenta (#FF00FF)** or green when the object has pink in it; cut out with `cutout.py`.
- **Angle problems: build a 3D guide in the room camera first** (`make_desk.py`, `gen_bed_persp.py guide`), then have
  `google/gemini-3-pro-image` paint over it. Check the direction it recedes in: mirror if it comes out flipped.
- **Do not send an old sprite as a reference** when the shape must change - the model copies it.
- Style reference = the rack on magenta. Shape references = photos from this vault.
- Cheap model (`gemini-3.1-flash-image`, ~$0.07) for single props; Pro (~$0.14) when it must follow a guide.
- After painting: match black to the rack, check thickness against the photos, run `compose.py` + `render.py`.
""")
print("vault ready:", sum(len(f) for f in REFS.values()), "reference slots")
