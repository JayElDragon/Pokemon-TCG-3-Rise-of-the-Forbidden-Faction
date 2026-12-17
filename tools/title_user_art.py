"""Cuts the user's own title pieces out of their pictures and puts them on the game's pixel grid:

    reference/user_sprites/title/placa_tcg_usuario.png  ->  game/assets/title/logo_tcg.png
    reference/user_sprites/title/logo_usuario.jpg       ->  game/assets/title/logo_pokemon.png
    reference/user_sprites/title/pokebola_usuario.jpg   ->  game/assets/title/pokeball.png

The pictures are pixel art blown up by a non-whole factor (6.65 to 13 screen pixels per art
pixel, some saved as JPEG) on a flat background. For each one: find the art's bounding box, search the pixel pitch
and grid offset that make every cell one solid colour, read the colour at the centre of each
cell, make the background around the art transparent (the same colour inside the art stays), and snap the rest to the picture's own few
colours. No pixel is redrawn or moved.

    python tools/title_user_art.py
"""
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REF = os.path.join(ROOT, "reference", "user_sprites", "title")
OUT = os.path.join(ROOT, "game", "assets", "title")

JOBS = [  # source, output, how many colours the art has, range of the pixel size to search,
          # and whether background-coloured holes inside the art are see-through too
    ("placa_tcg_usuario.png", "logo_tcg.png", 4, (5.5, 8.5), False),     # cream letters stay
    ("logo_usuario.jpg", "logo_pokemon.png", 4, (8.0, 14.0), True),      # the P and e holes
    ("pokebola_usuario.jpg", "pokeball.png", 6, (8.0, 16.0), False),     # cream shell stays
    ("pokebola_menu_usuario_transparente.webp", "pokeball_menu.png", 7, (14.0, 17.0), False),  # the start menu's empty card
]


def grid_score(a, box, p, ox, oy):
    """How much the colour changes inside the cells of this grid (lower = a better fit)."""
    x0, y0, x1, y1 = box
    k = max(1, int(p * 0.3))
    nx, ny = int((x1 - x0 - ox) / p), int((y1 - y0 - oy) / p)
    xs = (x0 + ox + (np.arange(nx) + 0.5) * p).astype(int)
    ys = (y0 + oy + (np.arange(ny) + 0.5) * p).astype(int)
    if nx < 8 or xs.min() - k < 0 or ys.min() - k < 0 or xs.max() + k >= a.shape[1] or ys.max() + k >= a.shape[0]:
        return None
    c = a[np.ix_(ys, xs)]
    d = sum(np.abs(c - a[np.ix_(ys + dy, xs + dx)]).sum() for dx, dy in ((k, 0), (-k, 0), (0, k), (0, -k)))
    return d / (nx * ny)


def fit_grid(a, box, prange):
    """Coarse search over pitch and offset, then a fine one around the best."""
    best = None
    for p in np.arange(prange[0], prange[1], 0.02):
        for o in np.arange(-p / 2, p / 2, max(0.5, p / 12)):
            d = grid_score(a, box, p, o, o)
            if d is not None and (best is None or d < best[0]):
                best = (d, p, o, o)
    _, p0, o0, _ = best
    for p in np.arange(p0 - 0.04, p0 + 0.04, 0.002):
        for ox in np.arange(o0 - 1.5, o0 + 1.5, 0.25):
            for oy in np.arange(o0 - 1.5, o0 + 1.5, 0.25):
                d = grid_score(a, box, p, ox, oy)
                if d is not None and d < best[0]:
                    best = (d, p, ox, oy)
    return best


def kmeans(px, k, seed=1):
    # start from colours far apart (the most common one, then each next farthest from those)
    u, n = np.unique(px, axis=0, return_counts=True)
    c = [u[n.argmax()].astype(float)]
    while len(c) < k:
        d = np.min([((u - x) ** 2).sum(1) for x in c], axis=0) * np.sqrt(n)
        c.append(u[d.argmax()].astype(float))
    c = np.array(c)
    for _ in range(60):
        lab = ((px[:, None] - c[None]) ** 2).sum(2).argmin(1)
        c = np.array([px[lab == i].mean(0) if (lab == i).any() else c[i] for i in range(k)])
    return np.round(c).astype(int)


def cut(src, dst, ncol, prange, holes):
    im = Image.open(os.path.join(REF, src)).convert("RGBA")
    flat = Image.new("RGBA", im.size, (255, 0, 255, 255))     # a transparent picture: its clear
    flat.alpha_composite(im)                                 # parts become a colour the art lacks
    a = np.asarray(flat.convert("RGB")).astype(int)
    bg = np.median(np.concatenate([a[:8].reshape(-1, 3), a[-8:].reshape(-1, 3)]), axis=0)
    ink = np.abs(a - bg).sum(2) > 60
    ys, xs = np.where(ink)
    box = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
    d, p, ox, oy = fit_grid(a, box, prange)
    x0, y0, x1, y1 = box
    # widen the grid by a cell each side so nothing at the edge is lost
    gx0, gy0 = x0 + ox - p, y0 + oy - p
    nx, ny = int((x1 - gx0) / p) + 2, int((y1 - gy0) / p) + 2
    xs = np.clip((gx0 + (np.arange(nx) + 0.5) * p).astype(int), 0, a.shape[1] - 1)
    ys = np.clip((gy0 + (np.arange(ny) + 0.5) * p).astype(int), 0, a.shape[0] - 1)
    cells = a[np.ix_(ys, xs)]
    # a JPEG cell is noisy: take the middle colour of a small patch round the centre
    r = max(1, int(p * 0.2))
    cells = np.median(np.stack([a[np.ix_(np.clip(ys + dy, 0, a.shape[0] - 1), np.clip(xs + dx, 0, a.shape[1] - 1))]
                                for dy in range(-r, r + 1) for dx in range(-r, r + 1)]), axis=0)
    # the background is the bg-coloured area joined to the edge (cream inside the art stays)
    near = np.abs(cells - bg).sum(2) < 40
    is_bg = np.zeros_like(near)
    todo = [(y, x) for y in range(ny) for x in (0, nx - 1)] + [(y, x) for x in range(nx) for y in (0, ny - 1)]
    while todo:
        y, x = todo.pop()
        if 0 <= y < ny and 0 <= x < nx and near[y, x] and not is_bg[y, x]:
            is_bg[y, x] = True
            todo += [(y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)]
    if holes:
        is_bg = near
    alpha = np.asarray(im)[..., 3]
    if alpha.min() < 255:                                    # it has real transparency: trust it
        is_bg = alpha[np.ix_(ys, xs)] < 128
    pal = kmeans(cells[~is_bg].reshape(-1, 3), ncol)
    lab = ((cells[..., None, :] - pal[None, None]) ** 2).sum(3).argmin(2)
    rgba = np.zeros((ny, nx, 4), np.uint8)
    rgba[..., :3] = pal[lab]
    rgba[..., 3] = np.where(is_bg, 0, 255)
    img = Image.fromarray(rgba, "RGBA")
    img = img.crop(img.getbbox())
    img.save(os.path.join(OUT, dst))
    print("%s: pitch %.3f, %dx%d pixels, colours %s" % (src, p, img.width, img.height, [tuple(int(v) for v in c) for c in pal]))
    return img


def main(names):
    for src, dst, n, prange, holes in JOBS:
        if names and src not in names:
            continue
        if not os.path.exists(os.path.join(REF, src)):
            print("missing", src)
            continue
        cut(src, dst, n, prange, holes)


if __name__ == "__main__":
    main(sys.argv[1:])
