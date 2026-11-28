"""Cuts the generated bed into parts/bed.png and matches its frame to the rack's black."""
import subprocess
import sys
import numpy as np
from PIL import Image
from scipy.ndimage import binary_erosion

subprocess.run([sys.executable, "cutout.py", "parts/source/bed_v1angle_raw.png", "bed", "510", "1116", "724", "--strip-magenta"], check=True)
im = np.asarray(Image.open("parts/bed.png").convert("RGBA"), float)
alpha = im[..., 3] > 127
rgb = im[..., :3]
r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
edge = alpha & ~binary_erosion(alpha, iterations=2)
rgb[edge & (r - g > 12) & (b - g > 12)] = (9, 7, 13)                          # leftover pink fringe
frame = (rgb.mean(-1) < 52) & (abs(r - g) < 14) & (abs(b - g) < 18)           # the black metal, not the grey fabric
rgb[frame] *= np.array([28, 26, 32]) / np.array([37, 36, 40])                 # the rack's black
rgb[alpha & ~binary_erosion(alpha)] = (9, 7, 13)                              # crisp outline
im[..., :3] = rgb
Image.fromarray(im.clip(0, 255).astype(np.uint8), "RGBA").save("parts/bed.png")
print("parts/bed.png finished")
