"""Colours of the shadows on the wall. The dark ones have the hue of --moss in css/style.css,
and the glow a carving leaves as it sinks back has the hue of --leaf.

    python tools/relief/tint.py        both colours, for CARVE in js/relief.js

After a change here, copy those two over, then run wall.py and export.py garden.
"""
import numpy as np

# In OKLCH the two brand colours are at 111.9 and 122.6 themselves. Colour models differ by a few
# degrees on which shadow matches: these are the middle of five, and read as the same hue in HSL.
MOSS = np.radians(110)
LEAF = np.radians(118.5)

TO_LMS = np.array([[.4122214708, .5363325363, .0514459929],
                   [.2119034982, .6806995451, .1073969566],
                   [.0883024619, .2817188376, .6299787005]])
TO_LAB = np.array([[.2104542553, .7936177850, -.0040720468],
                   [1.9779984951, -2.4285922050, .4505937099],
                   [.0259040371, .7827717662, -.8086757660]])


def oklab(rgb):
    rgb = np.asarray(rgb, float)
    lin = np.where(rgb <= .04045, rgb / 12.92, ((rgb + .055) / 1.055) ** 2.4)
    return np.cbrt(lin @ TO_LMS.T) @ TO_LAB.T


def tint(rgb, hue, chroma=None):
    """The same lightness in another hue, 0..1 RGB. Its chroma stays too, unless one is given."""
    lab = oklab(rgb)
    if chroma is None:
        chroma = np.hypot(lab[..., 1], lab[..., 2])
    lab[..., 1:] = np.asarray(chroma)[..., None] * [np.cos(hue), np.sin(hue)]
    lin = (lab @ np.linalg.inv(TO_LAB).T) ** 3 @ np.linalg.inv(TO_LMS).T
    lin = np.clip(lin, 0, 1)
    return np.where(lin <= .0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - .055)


WALL = np.array([240, 240, 228]) / 255                   # the hero's wall where the light falls


def over_wall(rgb, hue, boost=1, strength=.35):
    """A shadow is see-through, so what shows is its colour mixed with the wall. This is
    the colour whose mix has that hue, and boost times the chroma."""
    wall = WALL * (1 - strength)
    shows = wall + np.array(rgb) * strength
    return (tint(shows, hue, boost * np.hypot(*oklab(shows)[1:])) - wall) / strength


SHADE = over_wall([.300, .320, .215], MOSS, boost=2)     # as colourful as the glow: any less looks grey
GLOW = (over_wall([.508, .544, .115], LEAF) - .2 * SHADE) / .8     # at its strongest, 80% of the mix


if __name__ == '__main__':
    for name, c in (('shade', SHADE), ('glow', GLOW)):
        print(f'{name}  vec3({c[0]:.3f}, {c[1]:.3f}, {c[2]:.3f})')
