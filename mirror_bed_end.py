"""Right end of the bed = the left end (S-shaped tube), mirrored, without the ladder rungs.
parts/source/bed_s_left_raw.png -> parts/source/bed_v1angle_raw.png; then run finish_bed.py."""
import numpy as np
from PIL import Image

src = np.asarray(Image.open("parts/source/bed_s_left_raw.png").convert("RGB")).copy()
H, W = src.shape[:2]
magenta = src[4, 4].copy()
lum = src.astype(float).mean(-1)
bg = np.abs(src.astype(int) - magenta.astype(int)).sum(-1) < 80
dark = (lum < 75) & ~bg
Y, X = np.mgrid[0:H, 0:W]

left = dark & (X < 470)
left &= ~((X > 68) & (X < 128) & (Y > 300) & (Y < 650))          # leave out the ladder rungs
left &= ~((Y > 215) & (Y < 270) & (X > 170))                       # the long side rails are already there
left &= ~((Y > 705) & (Y < 770) & (X > 170))
left &= ~((Y < 160) & (X > 290)) & ~((Y < 98) & (X > 140))                                  # the top pillow's outline is not frame

out = src.copy()
old = dark & (X > 1085) & ~((Y > 215) & (Y < 270)) & ~((Y > 705) & (Y < 770))
out[old] = magenta                                                 # remove the old right end posts
out[(X > 1118) & ~((Y > 215) & (Y < 270)) & ~((Y > 705) & (Y < 770))] = magenta   # and their highlights
ys, xs = np.nonzero(left)
out[ys, W - 1 - xs] = src[ys, xs]
Image.fromarray(out).save("parts/source/bed_v1angle_raw.png")
print("right end mirrored from the left")
