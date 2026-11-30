"""Puts the whole room on one pixel grid, so every piece has the same pixel size.

1 art pixel = 4 room pixels = 2 page pixels (grid 418 x 235). compose.py calls:
  piece(im)        each furniture piece: snapped to the grid with its own small palette, stray pixels removed
  background(im)   the empty room: same, with its own palette -> parts/background_px.png
  grid(im)         the finished room: snapped to the grid (shadows and edges included)
"""
import numpy as np
from PIL import Image

CELL, PIECE_COLOURS, ROOM_COLOURS = 4, 24, 32


def tidy(a, keep=None):
    """A pixel unlike all 8 neighbours takes the colour most of them share (no stray specks)."""
    h, w = a.shape
    p = np.pad(a, 1, mode="edge")
    nb = np.stack([p[1 + dy:1 + dy + h, 1 + dx:1 + dx + w] for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx])
    out = a.copy()
    for y, x in zip(*np.nonzero((nb != a).all(0) & (True if keep is None else keep))):
        vals, counts = np.unique(nb[:, y, x], return_counts=True)
        out[y, x] = vals[counts.argmax()]
    return out


def flat(rgb, colours, mask=None):
    """Quantize to `colours` with no dithering, tidy, back to RGB (same size)."""
    q = rgb.quantize(colours, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)   # keeps small distinct hues
    idx = tidy(np.asarray(q), mask)
    q2 = Image.fromarray(idx.astype(np.uint8), "P")
    q2.putpalette(q.getpalette())
    return q2.convert("RGB")


def piece(im, x, y):
    """Returns (snapped piece, x, y) with its top-left on the grid."""
    im = im.convert("RGBA")
    gx, gy = round(x / CELL), round(y / CELL)
    w, h = -(-im.width // CELL), -(-im.height // CELL)
    pad = Image.new("RGBA", (w * CELL, h * CELL))
    pad.paste(im, (0, 0))
    small = pad.resize((w, h), Image.BOX)
    a = np.asarray(small).astype(float)
    alpha = a[..., 3] > 110
    rgb = np.clip(a[..., :3] * 255 / np.maximum(a[..., 3:], 1), 0, 255).astype(np.uint8)   # undo edge darkening
    rgb[~alpha] = np.median(rgb[alpha], 0) if alpha.any() else 0                             # keep the palette for the object
    colours = min(48, PIECE_COLOURS + int(alpha.sum()) // 400)              # big pieces get a few more
    out = np.asarray(flat(Image.fromarray(rgb), colours, alpha))
    snapped = Image.fromarray(np.dstack([out, alpha * 255]).astype(np.uint8), "RGBA")
    return snapped.resize((w * CELL, h * CELL), Image.NEAREST), gx * CELL, gy * CELL


def grid(im):
    w, h = im.width // CELL, im.height // CELL
    big = im.crop((0, 0, w * CELL, h * CELL)).resize((w, h), Image.BOX).resize((w * CELL, h * CELL), Image.NEAREST)
    out = im.copy()
    out.paste(big)
    out.paste(big.crop((0, big.height - 1, big.width, big.height)).resize((big.width, im.height - big.height)), (0, big.height))
    return out


def background(im):
    im = im.convert("RGB")
    w, h = im.width // CELL, im.height // CELL
    small = flat(im.crop((0, 0, w * CELL, h * CELL)).resize((w, h), Image.BOX), ROOM_COLOURS)
    big = small.resize((w * CELL, h * CELL), Image.NEAREST)
    out = im.copy()
    out.paste(big)
    out.paste(big.crop((0, big.height - 1, big.width, big.height)).resize((big.width, im.height - big.height)), (0, big.height))
    return out
