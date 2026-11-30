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


def despeckle(idx, alpha, smallest=3):
    """Merge tiny same-colour specks (up to `smallest` pixels) into the colour around them: fabric reads as shapes."""
    from scipy.ndimage import label
    idx = idx.copy()
    for _ in range(2):
        for c in np.unique(idx[alpha]):
            blobs, n = label((idx == c) & alpha)
            if not n:
                continue
            sizes = np.bincount(blobs.ravel())
            for b in np.nonzero(sizes[1:] <= smallest)[0] + 1:
                ys, xs = np.nonzero(blobs == b)
                ring = [idx[yy, xx] for y, x in zip(ys, xs) for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1))
                        if 0 <= yy < idx.shape[0] and 0 <= xx < idx.shape[1] and alpha[yy, xx] and blobs[yy, xx] != b]
                if ring:
                    vals, counts = np.unique(ring, return_counts=True)
                    idx[ys, xs] = vals[counts.argmax()]
    return idx


def merge_close(pal, idx, alpha, limit=34):
    """Colours closer than `limit` become one: fewer, flatter tones per material."""
    used = sorted(np.unique(idx[alpha]), key=lambda c: -np.sum(idx == c))
    keep = []
    for c in used:
        near = [k for k in keep if np.abs(pal[k] - pal[c]).sum() < limit]
        if near:
            idx[idx == c] = near[0]
        else:
            keep.append(c)
    return idx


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
    q = Image.fromarray(rgb).quantize(colours, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
    pal = np.array(q.getpalette()[:768], float).reshape(-1, 3)
    idx = np.asarray(q).copy()
    idx = merge_close(pal, idx, alpha, limit=24)
    if alpha.sum() > 4000:                                     # big pieces only: small ones are all detail
        idx = despeckle(idx, alpha, smallest=2)
    out = pal[idx]
    # one outline rule for every piece: the silhouette edge is the piece's own darkest tone, darkened
    from scipy.ndimage import binary_erosion
    edge = alpha & ~binary_erosion(alpha)
    darkest = pal[np.unique(idx[alpha])][pal[np.unique(idx[alpha])].sum(1).argmin()]
    out[edge] = np.minimum(out[edge], darkest * 0.55 + np.array([4, 2, 8]))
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
