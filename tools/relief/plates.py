"""The six carvings. Each function sculpts one and returns it with its height limit.

Positions are in the same units as the CARVINGS table in js/relief.js.
"""
import numpy as np
from clay import Panel, Curve, lerp, smooth
from bloom import rose, camellia, lily
from flora import acanthus, scroll, olive, wheat, rose_leaf, bud, branch
import bird


def ramp(x, a, b):
    return smooth(a, b, x)


def garden(ss=2):
    """Dove rising from a garden of roses. Copy sits at x 210-1155, y 293-807, so that stays bare."""
    p = Panel(1760, 1200, ss=ss)
    # -- foliage, back to front
    with p.layer(fade=lambda x, y: .30 + .70 * ramp(x, 470, 900)):
        olive(p, [(1230, 1000), (1010, 1032), (770, 1012), (500, 930)], leaf=104, seed=5, n=12)
    with p.layer(fade=lambda x, y: .35 + .65 * (1 - ramp(x, 1600, 1790))):
        acanthus(p, [(1500, 930), (1590, 800), (1690, 700), (1830, 640)], 178, seed=4, lobes=5)
    with p.layer(fade=lambda x, y: .25 + .75 * ramp(x, 1090, 1260)):
        acanthus(p, [(1430, 900), (1340, 832), (1240, 800), (1120, 826)], 104, seed=7, lobes=5)
    with p.layer():
        rose_leaf(p, 1640, 990, .30, 176, seed=3)
        rose_leaf(p, 1360, 1022, 2.42, 150, seed=9)
        rose_leaf(p, 1560, 1050, 1.12, 124, seed=4)
    with p.layer():
        bud(p, 1190, 950, 3.45, 112)
    # -- blossoms
    with p.layer(rest=.2):
        camellia(p, 1274, 975, 116, seed=5, pitch=.30, yaw=-.25)
    with p.layer(rest=.25):
        rose(p, 1486, 916, 186, seed=3)
    # -- the dove
    with p.layer(rest=.15):
        bird.rising(p, 1400, 500, 288, ang=.20, lift=5)
    return p, 80


def blade(p, pts, width, z0=4, seed=0, **kw):
    """Long strap leaf, folded along the middle."""
    g = np.random.default_rng(seed)
    o = dict(arch=width * .30, cup=.34, rib=.42, tilt=g.uniform(-.25, .25), tip=.5, wave=.10, wavef=1.1, phase=g.uniform(0, 6),
             shape=lambda t: np.sin(np.pi * np.clip(.10 + t * .90, 0, 1) ** .80) ** .75)
    o.update(kw)
    p.leaf(pts, width, z0=z0, **o)


def scrollwork(ss=2):
    """Rinceau entering from the left: a large acanthus scroll and its smaller counter-scroll."""
    p = Panel(1000, 820, ss=ss)
    with p.layer(fade=lambda x, y: .25 + .75 * ramp(y, 60, 260)):
        scroll(p, 236, 318, 150, start=np.pi * 1.02, turns=1.28, sgn=1, seed=21, foot=1.75, sway=-.55, size=.62, thick=.062)
    with p.layer(rest=.2):
        camellia(p, 236, 322, 56, seed=12, pitch=.15, yaw=.15, layers=1)
    with p.layer(rest=.3, fade=lambda x, y: .30 + .70 * ramp(x, -10, 160)):
        scroll(p, 610, 392, 242, start=np.pi * .52, turns=1.34, sgn=-1, seed=9, foot=2.75, sway=.42, size=.58)
    with p.layer(rest=.2):
        camellia(p, 612, 400, 92, seed=5, pitch=.12, yaw=-.12, layers=2)
    return p, 72


def flight(ss=2):
    """A second dove banking past an olive bough."""
    p = Panel(1000, 860, ss=ss)
    with p.layer(fade=lambda x, y: .28 + .72 * ramp(x, 210, 560)):
        olive(p, [(1040, 560), (860, 690), (640, 752), (380, 742), (190, 690)], leaf=118, seed=15, n=12, fruit=.55)
    with p.layer(fade=lambda x, y: .40 + .60 * (1 - ramp(x, 860, 1010))):
        olive(p, [(1050, 470), (960, 330), (900, 200), (880, 70)], leaf=96, seed=18, n=8, fruit=.5)
    with p.layer(rest=.2):
        bird.gliding(p, 560, 395, 292, ang=.30, seed=5, lift=5)
    return p, 78


def lilies(ss=2):
    """Lilies on long stems, growing out of the left-hand edge."""
    p = Panel(900, 900, ss=ss)
    f = lambda x, y: .35 + .65 * (1 - ramp(y, 720, 905))
    with p.layer(fade=f):
        blade(p, [(150, 930), (210, 760), (330, 640), (500, 600)], 34, seed=1)
        blade(p, [(110, 930), (70, 740), (90, 560), (40, 380)], 32, seed=2)
        blade(p, [(230, 930), (360, 820), (540, 780), (700, 820)], 36, seed=3)
    with p.layer(rest=.3, fade=f):
        branch(p, [(150, 930), (205, 700), (300, 520), (372, 420)], r=7.5)
        branch(p, [(130, 930), (150, 660), (170, 420), (196, 300)], r=7)
        branch(p, [(190, 930), (320, 730), (470, 610), (560, 560)], r=6.5, taper=.6)
        branch(p, [(235, 632), (330, 420), (420, 250), (470, 168)], r=5, taper=.6)
        blade(p, [(180, 800), (300, 700), (420, 700), (560, 740)], 26, seed=5, z0=8)
        blade(p, [(160, 640), (250, 560), (270, 450), (240, 340)], 24, seed=7, z0=8)
    with p.layer(rest=.25):
        bud(p, 462, 180, -1.05, 150, fat=.17)
    with p.layer(rest=.25):
        lily(p, 196, 306, -1.72, 215, seed=6, face=.50)
    with p.layer(rest=.25):
        lily(p, 556, 562, -.32, 235, seed=8, face=.46)
    with p.layer(rest=.25):
        lily(p, 366, 428, -.80, 262, seed=4, face=.66)
    return p, 78


def harvest(ss=2):
    """Wheat and camellias, growing out of the right-hand edge."""
    p = Panel(1000, 860, ss=ss)
    f = lambda x, y: .35 + .65 * (1 - ramp(x, 850, 1010))
    with p.layer(fade=f):
        acanthus(p, [(900, 700), (740, 690), (560, 720), (400, 690)], 128, seed=31, lobes=6)
    with p.layer(fade=f):
        wheat(p, [(930, 760), (800, 540), (670, 360), (510, 235)], seed=2, grain=25, ear=.34, awn=3.4)
        wheat(p, [(965, 760), (900, 520), (835, 330), (770, 170)], seed=3, grain=25, ear=.36, awn=3.4)
        blade(p, [(900, 740), (770, 560), (700, 420), (590, 380)], 17, seed=41)
    with p.layer(rest=.3, fade=f):
        wheat(p, [(900, 770), (740, 610), (590, 500), (400, 425)], seed=4, grain=24, ear=.36, awn=3.4)
        wheat(p, [(940, 760), (840, 500), (735, 300), (625, 140)], seed=6, grain=26, ear=.33, awn=3.4)
        blade(p, [(960, 700), (915, 460), (930, 330), (985, 230)], 18, seed=43)
    with p.layer(rest=.2):
        rose_leaf(p, 760, 760, 2.75, 170, seed=12)
        rose_leaf(p, 905, 560, -1.05, 150, seed=14)
    with p.layer(rest=.2):
        camellia(p, 742, 668, 92, seed=17, pitch=.28, yaw=-.30, layers=1)
    with p.layer(rest=.25):
        camellia(p, 890, 716, 138, seed=5, pitch=.22, yaw=.10, layers=2)
    return p, 78


def ribbon(p, pts, width, seed=0, z0=4, turns=2.2):
    """Fluttering fillet that twists as it falls."""
    g = np.random.default_rng(seed)
    c = Curve(pts)
    ph = g.uniform(0, 6)

    def f(t, v):
        v = v * 2 - 1
        x, y = c.at(t)
        tx, ty = c.tangent(t)
        tw = np.cos(t * np.pi * turns + ph)
        w = width * (.30 + .70 * np.abs(tw)) * (1 + .10 * np.sin(t * 9))
        z = z0 + width * (.30 + .28 * np.sin(t * np.pi * turns + ph) * v + .10 * np.sin(v * 5 + t * 6))
        return x - ty * w * v, y + tx * w * v, np.maximum(z, .3)
    p.param(f)


def garland(ss=2):
    """Roman festoon: laurel and roses slung between two rosettes, with fillets."""
    p = Panel(1600, 620, ss=ss)
    L, R = (150, 110), (1450, 110)
    swag = Curve([L, (330, 300), (560, 408), (800, 440), (1040, 408), (1270, 300), R], n=600)
    with p.layer(fade=lambda x, y: .30 + .70 * (1 - ramp(y, 330, 600))):
        ribbon(p, [(150, 120), (120, 250), (165, 380), (110, 560)], 20, seed=1)
        ribbon(p, [(160, 120), (215, 240), (205, 360), (262, 500)], 17, seed=2)
        ribbon(p, [(1450, 120), (1480, 250), (1435, 380), (1490, 560)], 20, seed=3)
        ribbon(p, [(1440, 120), (1385, 240), (1395, 360), (1338, 500)], 17, seed=4)
    g = np.random.default_rng(40)
    # leaves lap from both ends towards the middle, thickest at the centre
    for row, (off, z) in enumerate(((-1, 0), (1, 0), (-.45, 5), (.45, 5), (0, 9))):
        for side in (0, 1):
            with p.layer(rest=.12):
                n = 15
                for i in range(n):
                    u = (i + .3 * (row % 2)) / n * .5
                    t = u if side == 0 else 1 - u
                    x, y = swag.at(t)
                    a = swag.angle(t) + (0 if side == 0 else np.pi)
                    s = 1 if side == 0 else -1
                    ln = lerp(64, 112, smooth(0, .42, u)) * g.uniform(.92, 1.08)
                    aa = a + off * s * .55 + g.uniform(-.10, .10)
                    ox = -np.sin(a) * off * s * ln * .20
                    oy = np.cos(a) * off * s * ln * .20
                    q = [(x + ox, y + oy)] + [(x + ox + np.cos(aa - off * s * .25 * k) * ln * k, y + oy + np.sin(aa - off * s * .25 * k) * ln * k) for k in (.4, .75, 1)]
                    p.leaf(q, ln * .21, z0=z + 3, arch=ln * .10, cup=.34, rib=.24, veins=7, vein_amp=ln * .012, slant=1.5, wave=.06, wavef=2.2,
                           phase=g.uniform(0, 6), tilt=off * .15, tip=.35)
    for x, y, r, sd, kind in ((560, 408, 78, 17, 'c'), (1046, 404, 80, 8, 'c'), (676, 446, 92, 11, 'r'), (930, 446, 94, 23, 'r'), (800, 452, 128, 3, 'r')):
        with p.layer(rest=.3):
            (rose if kind == 'r' else camellia)(p, x, y, r, seed=sd, pitch=.25, yaw=(800 - x) / 900)
    for x, y in (L, R):
        with p.layer(rest=.2):
            camellia(p, x, y, 62, seed=5, pitch=.10, yaw=0, layers=2)
    return p, 78


PLATES = dict(garden=garden, scroll=scrollwork, flight=flight, lilies=lilies, harvest=harvest, garland=garland)
