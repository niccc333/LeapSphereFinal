"""Bakes the carvings in the site's background into assets/relief.

    pip install numpy scipy pillow
    python tools/relief/export.py                   every carving
    python tools/relief/export.py garden lilies     just these
    python tools/relief/export.py garden --draft    quick look, saved to the temp folder

The carvings themselves are composed in plates.py. Each one becomes a greyscale
image of 2 x 2 tiles that js/relief.js relights in the browser:

    normal x  | normal y                    square-root coded round 128
    occlusion | sun horizon, then height    both at half size, one above the other
"""
import os
import sys
import tempfile
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
from clay import bake, down, finish, light
from plates import PLATES

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'assets', 'relief')


def code(n):
    return 128 + 127 * np.sign(n) * np.sqrt(np.abs(n))


def atlas(m):
    H, W = (n // 4 * 4 for n in m['h'].shape)
    m = {k: v[:H, :W] for k, v in m.items()}
    on = np.clip(m['h'] / .35, 0, 1)                       # the bare wall is exactly flat
    A = np.zeros((2 * H, 2 * W), np.float32)
    A[:H, :W] = code(m['nx'] * on)
    A[:H, W:] = code(m['ny'] * on)
    A[H:, :W] = 255 * np.clip(m['ao'] / .985, 0, 1)
    hz = np.where(m['hz'] < .03, 0, m['hz'])
    A[H:H + H // 2, W:W + W // 2] = 255 * down(hz / (hz + 1.2), 2)
    A[H + H // 2:, W:W + W // 2] = 255 * np.sqrt(np.clip(down(m['h'], 2) / 64, 0, 1))
    return Image.fromarray(np.clip(A + .5, 0, 255).astype(np.uint8))


def picture(rgb):
    return Image.fromarray((np.clip(rgb, 0, 1) * 255 + .5).astype(np.uint8))


def still(m, rest=.34, left=400):
    """The hero carving at rest, for browsers that can't run the live version. Stored
    for `mix-blend-mode: hard-light`, so mid grey leaves the wall as it is."""
    wall = np.array([240, 240, 228]) / 255
    lit = light(m, rest)[:, left:]
    layer = np.where(lit <= wall, lit / (2 * wall), 1 - (1 - lit) / (2 * (1 - wall)))
    bright = (lit > wall).any(-1, keepdims=True)
    layer = np.where(bright, layer.mean(-1, keepdims=True), layer)
    im = picture(layer)
    return im.resize((round(im.width * .8), round(im.height * .8)), Image.LANCZOS)


def build(name, draft=False):
    panel, zmax = PLATES[name](1 if draft else 2)
    m = bake(finish(panel, zmax=zmax, melt=7))
    if draft:
        path = os.path.join(tempfile.gettempdir(), f'relief-{name}.png')
        picture(light(m)).save(path)
        print(path)
        return
    # Saved as colour: some browsers are less sure of single-channel AVIF.
    atlas(m).convert('RGB').save(os.path.join(OUT, f'{name}.avif'), quality=66, speed=2, subsampling='4:2:0')
    if name == 'garden':
        still(m).save(os.path.join(OUT, 'garden-still.webp'), quality=92, method=6)
    print(name)


if __name__ == '__main__':
    names = [a for a in sys.argv[1:] if not a.startswith('--')]
    for n in names or PLATES:
        build(n, '--draft' in sys.argv)
