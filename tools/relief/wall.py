"""The bare wall behind the hero: morning light, taken from the brand's linen photo, and
a seamless plaster grain. Writes daylight.webp and plaster.webp to assets/relief.

    python tools/relief/wall.py
"""
import os
import sys
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageFilter
from tint import MOSS, oklab, tint

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'assets')
OUT = os.path.join(ASSETS, 'relief')
LINEN = np.array([246, 246, 238], float)


def daylight(w=240, h=150):
    im = Image.open(os.path.join(ASSETS, 'Sunlight Through Woven Linen.png')).convert('RGB')
    im = im.resize((960, 540), Image.LANCZOS)
    k = np.asarray(im, float)
    pad = 90
    k = np.pad(k, ((pad, pad), (pad, pad), (0, 0)), mode='reflect').astype('uint8')
    k = Image.fromarray(k).filter(ImageFilter.GaussianBlur(26)).crop((pad, pad, pad + 960, pad + 540))
    light = np.asarray(k.resize((w, h), Image.BICUBIC), float)
    x = np.linspace(0, 1, w)[None, :, None]
    veil = np.interp(x, [0, .45, .72, 1], [.97, .95, .80, .62])   # clearest behind the copy
    out = (LINEN * veil + light * (1 - veil)) / 255
    linen = oklab(LINEN / 255)
    depth = linen[0] - oklab(out)[..., 0]
    out = tint(out, MOSS, np.hypot(*linen[1:]) + .18 * depth) * 255     # colours as it darkens, like SHADE
    rng = np.random.default_rng(1)
    out = out + rng.uniform(-.5, .5, out.shape)              # dither away the 8-bit steps
    return np.clip(out + .5, 0, 255).astype('uint8')


def field(n, beta, seed, lo=0, hi=1e9):
    """Seamless random field with a power-law spectrum."""
    rng = np.random.default_rng(seed)
    f = np.fft.fftfreq(n) * n
    r = np.hypot(*np.meshgrid(f, f))
    r[0, 0] = 1
    amp = r ** (-beta / 2) * (r >= lo) * (r <= hi)
    amp[0, 0] = 0
    z = np.fft.ifft2(np.fft.fft2(rng.standard_normal((n, n))) * amp).real
    return z / z.std()


def plaster(n=512):
    """Trowelled plaster lit from the upper left, as a faint dark film. No slow
    variation, so the repeat never shows."""
    height = field(n, 2.2, 3, 7, 70) + .30 * field(n, 1.4, 5, 28, 170) + .08 * field(n, .6, 9, 90)
    gy = np.roll(height, -1, 0) - np.roll(height, 1, 0)
    gx = np.roll(height, -1, 1) - np.roll(height, 1, 1)
    rake = gx * -.62 + gy * -.78
    rake /= rake.std()
    mottle = field(n, 1.6, 12, 8, 40)
    v = np.tanh((.72 * rake + .30 * mottle) * .75)
    return np.clip(.5 - .5 * v, 0, 1)                        # 0 = clear, 1 = darkest


if __name__ == '__main__':
    # Lossless: colours this faint turn blotchy in a lossy image.
    Image.fromarray(daylight()).save(os.path.join(OUT, 'daylight.webp'), lossless=True, quality=100, method=6)
    a = plaster()
    rgba = np.zeros(a.shape + (4,), 'uint8')
    rgba[..., :3] = np.round(tint(np.array([96, 98, 62]) / 255, MOSS) * 255)
    rgba[..., 3] = np.round(a * 11).astype('uint8')
    Image.fromarray(rgba, 'RGBA').save(os.path.join(OUT, 'plaster.webp'), lossless=True, quality=100, method=6)
