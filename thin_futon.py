"""Slims the bottom mattress in the generated bed (parts/source/bed_grey_thick.png -> bed_v1angle_raw.png).
Everything above the cut (mattress top and pillows) slides down; the metal frame stays where it is."""
import numpy as np
from PIL import Image, ImageDraw

DROP, CUT = 34, 650                                   # source pixels removed from the mattress front, and where
src = np.asarray(Image.open("parts/source/bed_grey_thick.png").convert("RGB")).copy()
H, W = src.shape[:2]
m = Image.new("L", (W, H))
ImageDraw.Draw(m).polygon([(128, 534), (634, 532), (676, 390), (890, 398), (1108, 436), (1122, 606),
                           (1117, CUT + DROP), (128, CUT + DROP)], fill=255)
area = np.asarray(m) > 0
x = np.arange(W)[None, :]
lum = src.astype(float).mean(-1)
frame = ((x >= 127) & (x <= 163)) | (x >= 1118)                                   # front posts stay
magenta = (src[..., 0] > 200) & (src[..., 2] > 200) & (src[..., 1] < 90)
out = src.copy()
bedding = area & ~frame
upper = bedding & (np.arange(H)[:, None] <= CUT) & ~magenta
vacated = bedding & (np.arange(H)[:, None] <= CUT + DROP) & ~magenta
out[vacated] = src[8, 8]
for x0, x1 in ((878, 914), (964, 1002)):              # the back posts continue where a pillow used to cover them
    for yy, xx in zip(*np.nonzero(vacated[:, x0:x1])):
        if yy < 560:
            out[yy, x0 + xx] = src[386, x0 + xx]
ys, xs = np.nonzero(upper)
out[ys + DROP, xs] = src[ys, xs]
# The mattress end seen between the two left posts: just trim its top to the new, lower height (rungs stay).
end = (np.arange(H)[:, None] >= 525) & (np.arange(H)[:, None] < 590) & (x >= 72) & (x < 127) & (lum > 62) & ~magenta
out[end] = src[8, 8]
Image.fromarray(out).save("parts/source/bed_v1angle_raw.png")
print("bottom mattress slimmed")
