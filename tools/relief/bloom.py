"""Blossoms modelled in 3D (petal profiles swept round an axis), then viewed at a tilt."""
import numpy as np
from clay import TAU, smooth, lerp

D = np.pi / 180


def view(pitch, yaw, roll):
    """Rotation taking the flower axis (+z, towards the viewer) to a tilted pose."""
    cp, sp, cy, sy, cr, sr = np.cos(pitch), np.sin(pitch), np.cos(yaw), np.sin(yaw), np.cos(roll), np.sin(roll)
    rx = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]])
    ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    rz = np.array([[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]])
    return ry @ rx @ rz


class Bloom:
    def __init__(self, panel, cx, cy, R, pitch=0.0, yaw=0.0, roll=0.0, press=0.55, sink=0.0, seed=1, lift=0.0):
        self.p, self.cx, self.cy, self.R = panel, cx, cy, R
        self.M = view(pitch, yaw, roll)
        self.press, self.sink, self.lift = press, sink, lift
        self.g = np.random.default_rng(seed)

    def put(self, x, y, z):
        M = self.M
        X = M[0, 0] * x + M[0, 1] * y + M[0, 2] * z
        Y = M[1, 0] * x + M[1, 1] * y + M[1, 2] * z
        Z = M[2, 0] * x + M[2, 1] * y + M[2, 2] * z
        return self.cx + X * self.R, self.cy + Y * self.R, np.maximum((Z - self.sink) * self.R * self.press + self.lift, 0)

    def petal(self, th0, L, W, phi, r0=.03, z0=0.0, lip=0.0, lipw=.14, ruffle=0.0, notch=0.0, edge=0.0,
              vein=0.0, crease=0.0, twist=0.0, wrapmax=1.45, tipround=2.4, claw=.30, broad=.62, side=0.0, fat=.0):
        g = self.g
        ph = g.uniform(0, TAU, 5)
        n = 260
        S = np.linspace(0, 1, n)
        a, b, c = [q * D for q in phi]
        ang = (1 - S) ** 2 * a + 2 * S * (1 - S) * (2 * b - .5 * (a + c)) + S ** 2 * c
        ang = ang + lip * smooth(1 - lipw, 1, S) ** 1.3 * 2.2
        ds = L / (n - 1)
        rho = r0 + np.concatenate([[0], np.cumsum(np.sin(ang[:-1]) * ds)])
        zet = z0 + np.concatenate([[0], np.cumsum(np.cos(ang[:-1]) * ds)])

        def f(s, t):
            t = t * 2 - 1
            at = np.abs(t)
            rim = 1 - .30 * at ** tipround - notch * np.exp(-(t / .16) ** 2)
            rim = rim + .020 * np.sin(4.2 * t + ph[0]) + .012 * np.sin(9.1 * t + ph[1])
            q = np.clip(s * rim, 0, 1)
            r_, z_, a_ = np.interp(q, S, rho), np.interp(q, S, zet), np.interp(q, S, ang)
            wide = lerp(claw, 1, smooth(0, broad, s) ** .85)
            wrap = np.minimum(W * wide / np.maximum(r_, .16 * L), wrapmax)
            th = th0 + twist * s + side * t ** 2 + t * wrap
            nrm = edge * at ** 2.2 * s
            nrm = nrm + ruffle * s ** 3 * (np.sin(5.3 * t + ph[2]) + .55 * np.sin(11.7 * t + ph[3])) * L
            nrm = nrm + vein * L * np.sin(t * 24 + 2.2 * np.sin(s * 3 + ph[4])) * s * smooth(1.0, .7, s)
            nrm = nrm - crease * L * np.exp(-(t / .11) ** 2) * smooth(0, .2, s) * smooth(1.05, .6, s)
            nrm = nrm + fat * L * np.sin(np.pi * np.clip(s, 0, 1)) * (1 - at ** 2)
            r2 = r_ - nrm * np.cos(a_)
            z2 = z_ + nrm * np.sin(a_)
            return self.put(r2 * np.cos(th), r2 * np.sin(th), z2)
        self.p.param(f)

    def dot(self, x, y, z, r, rz=None):
        rz = r if rz is None else rz

        def f(u, v):
            a, b = u * np.pi, v * TAU
            return self.put(x + r * np.sin(a) * np.cos(b), y + r * np.sin(a) * np.sin(b), z + rz * np.cos(a))
        self.p.param(f)

    def thread(self, pts, r):
        pts = np.array(pts, float)
        t = np.linspace(0, 1, len(pts))

        def f(u, v):
            x, y, z = (np.interp(u, t, pts[:, i]) for i in range(3))
            a = v * np.pi * 2
            d = np.array([np.interp(np.clip(u + .02, 0, 1), t, pts[:, i]) - np.interp(np.clip(u - .02, 0, 1), t, pts[:, i]) for i in range(2)])
            m = np.hypot(*d) + 1e-9
            return self.put(x - d[1] / m * r * np.cos(a), y + d[0] / m * r * np.cos(a), z + r * np.sin(a))
        self.p.param(f)


def rose(p, cx, cy, R, seed=1, pitch=.42, yaw=-.30, roll=0.0, press=.62, full=1.0):
    """Cabbage rose: a furled heart, cupped middle petals, and an open, rolled skirt."""
    b = Bloom(p, cx, cy, R, pitch, yaw, roll, press, sink=-.02, seed=seed)
    g = b.g
    whorls = [
        # n, len, half width, profile angles from the axis (base, mid, tip), r0, z0, lip, ruffle
        (6, .98, .47, (76, 80, 104), .10, -.02, .55, .020),
        (6, .86, .44, (68, 66, 78), .08, .04, .62, .020),
        (5, .74, .42, (60, 48, 46), .07, .09, .58, .018),
        (5, .64, .37, (52, 32, 22), .05, .13, .50, .014),
        (4, .57, .31, (44, 16, 2), .035, .16, .40, .010),
        (3, .52, .24, (34, 6, -10), .02, .19, .28, .006),
        (3, .48, .15, (22, 0, -12), .01, .23, .15, .003),
    ]
    a = roll
    for n, L, W, phi, r0, z0, lip, ruf in whorls:
        a += 0.62 + g.uniform(-.1, .1)
        for k in range(n):
            j = g.uniform(-1, 1, 6)
            b.petal(a + TAU * k / n + j[0] * .13, L * (1 + .05 * j[1]) * full, W * (1 + .07 * j[2]),
                    tuple(q + 6 * j[3] for q in phi), r0, z0 + .012 * j[4] + (k % 2) * .018,
                    lip=lip * (1 + .35 * j[5]), ruffle=ruf, notch=.05 * max(0, j[1]), edge=.02, vein=.0022,
                    crease=.010, wrapmax=1.7)
    return b


def camellia(p, cx, cy, R, seed=2, pitch=.30, yaw=.25, roll=0.0, press=.58, layers=2, n=5, notch=.12):
    """Open blossom with broad notched petals and a beaded heart."""
    b = Bloom(p, cx, cy, R, pitch, yaw, roll, press, sink=-.02, seed=seed)
    g = b.g
    for L_ in range(layers):
        ln = .98 - .26 * L_
        for k in range(n):
            j = g.uniform(-1, 1, 6)
            b.petal(roll + TAU * (k + .5 * L_) / n + .10 * j[0], ln * (1 + .05 * j[1]), .56 * ln * (1 + .06 * j[2]) * 5 / n * (1.0 if n < 7 else 1.15),
                    (62 - 14 * L_ + 5 * j[3], 78 - 20 * L_ + 5 * j[3], 100 - 34 * L_ + 8 * j[4]), .06, .02 + .06 * L_ + (k % 2) * .022,
                    lip=.42, lipw=.12, ruffle=.022, notch=notch * (1 + .5 * j[5]), vein=.0030, crease=.030, wrapmax=.95 if n < 7 else .7, tipround=2.8, claw=.22)
    zc = .16 + .05 * (layers - 1)
    b.dot(0, 0, zc, .085, .10)
    for ring, (m, rr, sz, dz) in enumerate(((8, .115, .030, .03), (15, .20, .026, .05), (19, .275, .023, .045))):
        for i in range(m):
            th = TAU * (i + .5 * ring) / m + g.uniform(-.08, .08)
            r1 = rr * g.uniform(.94, 1.08)
            x, y = r1 * np.cos(th), r1 * np.sin(th)
            if ring:
                b.thread([(x * .4, y * .4, zc - .02), (x * .75, y * .75, zc + dz * .7), (x, y, zc + dz)], .0085)
            b.dot(x, y, zc + dz, sz, sz * .9)
    return b


def lily(p, x, y, ang, L, seed=3, press=.50, face=.62, open_=1.0, lift=2.0):
    """Trumpet lily. (x, y) is the base of the trumpet, ang the way it points, face how far it turns to us."""
    b = Bloom(p, x, y, L, 0, 0, 0, press, sink=-.05, seed=seed, lift=lift)
    # axis tilted from the viewer into the wall plane, pointing along ang
    t = np.pi / 2 - face
    ax = np.array([np.sin(t) * np.cos(ang), np.sin(t) * np.sin(ang), np.cos(t)])
    u = np.array([-np.sin(ang), np.cos(ang), 0.0])
    w = np.cross(ax, u)
    b.M = np.stack([u, w, ax], axis=1)
    g = b.g
    for layer, (W, ln, off) in enumerate(((.150, 1.0, 0.0), (.205, .97, .5))):
        for k in range(3):
            j = g.uniform(-1, 1, 4)
            b.petal(TAU * (k + off) / 3 + .5 + .05 * j[0], ln * (1 + .04 * j[1]), W * 1.15,
                    (10, 20 + 4 * j[2], (118 + 14 * j[3]) * open_), .035 + .012 * layer, 0,
                    lip=.25, lipw=.22, ruffle=.010 + .010 * layer, vein=.0016, crease=.020 * (1 if layer else 1.4), wrapmax=1.12,
                    tipround=1.35, claw=.42, broad=.70, edge=.012)

    def filament(pts, r):
        """Drawn as it is seen, so it keeps its width whichever way it points."""
        q = np.linspace(0, 1, 40)
        x, y, z = b.put(*(np.interp(q, np.linspace(0, 1, len(pts)), c) for c in np.transpose(pts)))
        s = np.append(0, np.cumsum(np.hypot(np.diff(x), np.diff(y))))
        p.tube(np.stack([x, y], 1), r * L, lambda t: np.interp(t, s / s[-1], z))

    tips = [((.035, .012, .93), .024, .018)]
    behind = p.z.copy()
    for k in range(6):
        a = TAU * k / 6 + .2 + g.uniform(-.12, .12)
        r = .13 * g.uniform(.85, 1.25)
        tip = (r * np.cos(a), r * np.sin(a) + .02, .80 * g.uniform(.95, 1.05))
        filament([(0, 0, .15), (tip[0] * .35, tip[1] * .35, .5), tip], .0085)
        tips.append((tip, .024, .015))
    filament([(0, 0, .2), (.02, .0, .6), (.035, .012, .92)], .011)
    p.settle(behind, L * .022)
    behind = p.z.copy()
    for at, r, rz in tips:
        b.dot(*at, r, rz)
    p.settle(behind, L * .055, 9)
    b.dot(0, 0, 0, .055, .05)
    return b
