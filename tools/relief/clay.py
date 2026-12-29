"""Clay: a tiny sculpting kit for bas-relief height fields.

Every form is a parametric surface (x, y, z over u, v) that is stamped into a
height buffer, keeping the highest point, exactly like pressing clay pieces
onto a plaster panel. Units are design pixels; z is height off the wall.
"""
import numpy as np
from scipy import ndimage as ndi

TAU = np.pi * 2


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def rot(x, y, a):
    c, s = np.cos(a), np.sin(a)
    return x * c - y * s, x * s + y * c


class Curve:
    """Catmull-Rom curve through points, resampled by arc length."""

    def __init__(self, pts, n=400):
        p = np.asarray(pts, float)
        if len(p) == 2:
            p = np.array([p[0], (p[0] + p[1]) / 2, p[1]])
        q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
        out = []
        seg = len(p) - 1
        t = np.linspace(0, 1, max(8, n // seg), endpoint=False)[:, None]
        for i in range(seg):
            a, b, c, d = q[i], q[i + 1], q[i + 2], q[i + 3]
            out.append(0.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2
                              + (-a + 3 * b - 3 * c + d) * t ** 3))
        out.append(p[-1:])
        c = np.vstack(out)
        s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(c, axis=0).T))])
        self.length = s[-1]
        u = np.linspace(0, s[-1], n)
        self.x = np.interp(u, s, c[:, 0])
        self.y = np.interp(u, s, c[:, 1])
        self.t = np.linspace(0, 1, n)
        k = max(1.0, n / 90)
        dx = ndi.gaussian_filter1d(np.gradient(self.x), k, mode='nearest')
        dy = ndi.gaussian_filter1d(np.gradient(self.y), k, mode='nearest')
        m = np.hypot(dx, dy) + 1e-9
        self.tx, self.ty = dx / m, dy / m

    def at(self, t):
        t = np.clip(t, 0, 1)
        return np.interp(t, self.t, self.x), np.interp(t, self.t, self.y)

    def tangent(self, t):
        t = np.clip(t, 0, 1)
        tx, ty = np.interp(t, self.t, self.tx), np.interp(t, self.t, self.ty)
        m = np.hypot(tx, ty) + 1e-9
        return tx / m, ty / m

    def angle(self, t):
        tx, ty = self.tangent(t)
        return np.arctan2(ty, tx)


class _Layer:
    """Model something apart, then lay it over what is already on the panel."""

    def __init__(self, panel, rest=.35, fade=None):
        self.p, self.rest, self.fade = panel, rest, fade

    def __enter__(self):
        self.under = self.p.z
        self.p.z = np.zeros_like(self.under)
        return self.p

    def __exit__(self, *exc):
        top, under = self.p.z, self.under
        if self.fade is not None:
            H, W = top.shape
            yy, xx = np.mgrid[0:H, 0:W].astype(np.float32) / self.p.ss
            top = top * np.clip(self.fade(xx, yy), 0, 1).astype(np.float32)
        med = ndi.median_filter(top, 3)
        top = np.where(med - top > 1.5, med, top)
        on = top > .4
        if self.rest:                                     # it leans on whatever lies beneath it
            k = 4
            small = ndi.maximum_filter(under[::k, ::k], 9)
            small = ndi.gaussian_filter(small, 14 * self.p.ss / k)
            bed = ndi.zoom(small, (under.shape[0] / small.shape[0], under.shape[1] / small.shape[1]), order=1)[:under.shape[0], :under.shape[1]]
            top = top + bed * self.rest * on
        self.p.z = np.where(on, top, under)
        return False


class Panel:
    def __init__(self, w, h, ss=2, seed=7):
        self.w, self.h, self.ss = w, h, ss
        self.W, self.H = int(w * ss), int(h * ss)
        self.z = np.zeros((self.H, self.W), np.float32)
        self.rng = np.random.default_rng(seed)

    def layer(self, rest=.35, fade=None):
        return _Layer(self, rest, fade)

    def settle(self, before, width, height=7.0):
        """Lay fine parts added since `before` down onto the surface behind them, as a
        carver would, instead of leaving them floating in front. `width` is how wide
        they are; it keeps them rounded."""
        added = self.z - before
        ridge = ndi.maximum_filter(added, int(width * self.ss) | 1)
        top = height * self.ss * (1 - np.exp(-ridge / (height * self.ss)))
        self.z = np.where(added > .4, before + np.maximum(top + added - ridge, top * .4), before)

    # -- stamping ---------------------------------------------------------
    def surf(self, X, Y, Z, over=False):
        s = self.ss
        x, y, z = X * s, Y * s, Z * s
        xu, xv = np.gradient(x)
        yu, yv = np.gradient(y)
        zu, zv = np.gradient(z)
        J = xu * yv - xv * yu
        J = np.where(np.abs(J) < 1e-5, np.inf, J)
        gx = np.clip((zu * yv - zv * yu) / J, -3, 3)
        gy = np.clip((zv * xu - zu * xv) / J, -3, 3)
        ix = np.floor(x).astype(np.int64)
        iy = np.floor(y).astype(np.int64)
        zc = (z + gx * (ix + 0.5 - x) + gy * (iy + 0.5 - y)).astype(np.float32)
        ok = (ix >= 0) & (iy >= 0) & (ix < self.W) & (iy < self.H) & np.isfinite(zc)
        if not over:
            np.maximum.at(self.z.ravel(), (iy[ok] * self.W + ix[ok]), zc[ok])
            return
        if not ok.any():
            return
        ix, iy, zc = ix[ok], iy[ok], zc[ok]
        x0, x1, y0, y1 = ix.min(), ix.max() + 1, iy.min(), iy.max() + 1
        w = x1 - x0
        loc = np.full((y1 - y0) * w, -1.0, np.float32)
        np.maximum.at(loc, (iy - y0) * w + (ix - x0), zc)
        loc = loc.reshape(y1 - y0, w)
        hole = loc < 0
        if hole.any():
            fill = ndi.maximum_filter(loc, 3)
            loc = np.where(hole & (ndi.minimum_filter(fill, 3) >= 0), fill, loc)
        view = self.z[y0:y1, x0:x1]
        m = loc >= 0
        view[m] = loc[m]

    def param(self, f, u=(0, 1), v=(0, 1), dens=1.45, cap=2600, over=False):
        """Evaluate f(u, v) coarsely, then finely enough to leave no holes."""
        n0 = 20
        U, V = np.meshgrid(np.linspace(*u, n0), np.linspace(*v, n0), indexing='ij')
        X, Y, _ = f(U, V)
        du = np.hypot(np.diff(X, axis=0), np.diff(Y, axis=0)).max() * self.ss
        dv = np.hypot(np.diff(X, axis=1), np.diff(Y, axis=1)).max() * self.ss
        nu = int(np.clip(du * (n0 - 1) * dens, 12, cap))
        nv = int(np.clip(dv * (n0 - 1) * dens, 12, cap))
        x0, x1, y0, y1 = X.min(), X.max(), Y.min(), Y.max()
        if x1 < -20 or y1 < -20 or x0 > self.w + 20 or y0 > self.h + 20:
            return
        U, V = np.meshgrid(np.linspace(*u, nu), np.linspace(*v, nv), indexing='ij')
        self.surf(*f(U, V), over=over)

    # -- primitives -------------------------------------------------------
    def tube(self, curve, r, z0=0.0, flat=0.85):
        """Rounded stem. r and z0 may be numbers or functions of t."""
        c = curve if isinstance(curve, Curve) else Curve(curve)
        rf = r if callable(r) else (lambda t: np.full_like(t, r, dtype=float))
        zf = z0 if callable(z0) else (lambda t: np.full_like(t, z0, dtype=float))

        def f(t, a):
            x, y = c.at(t)
            tx, ty = c.tangent(t)
            rr = rf(t)
            ca, sa = np.cos(a * np.pi), np.sin(a * np.pi)
            return x - ty * rr * ca, y + tx * rr * ca, zf(t) + rr * sa * flat
        self.param(f)

    def ball(self, x, y, rx, ry=None, a=0.0, z0=0.0, flat=0.85):
        ry = rx if ry is None else ry

        def f(u, v):
            r = np.sin(u * np.pi / 2)
            th = v * TAU
            px, py = rot(rx * r * np.cos(th), ry * r * np.sin(th), a)
            z = np.cos(u * np.pi / 2) * min(rx, ry) * flat
            return x + px, y + py, z0 + z
        self.param(f)

    def leaf(self, spine, width, z0=4.0, arch=10.0, cup=0.35, rib=0.12, veins=0, vein_amp=0.0,
             slant=0.9, tilt=0.0, shape=None, wave=0.0, wavef=3.0, phase=0.0, tip=0.0):
        """Blade along a spine. cup > 0 is convex, cup < 0 is gouged hollow."""
        c = spine if isinstance(spine, Curve) else Curve(spine)
        shp = shape or (lambda t: np.sin(np.pi * np.clip(t, 0, 1) ** 0.72) ** 0.85)

        def f(t, v):
            v = v * 2 - 1
            x, y = c.at(t)
            tx, ty = c.tangent(t)
            w = width * shp(t)
            av = np.abs(v)
            wob = 1 + wave * np.sin(t * TAU * wavef + phase + (v > 0) * 1.7) * av ** 2
            ox, oy = -ty * w * v * wob, tx * w * v * wob
            z = z0 + arch * np.sin(np.pi * np.clip(t, 0, 1) ** 0.8)
            z = z + cup * w * (1 - v ** 2)
            z = z - rib * width * np.exp(-(v / 0.10) ** 2) * (1 - t) ** 0.4 * smooth(0, .08, t)
            if veins:
                ph = (t * veins - av * slant)
                z = z + vein_amp * (np.abs(np.sin(np.pi * ph)) ** 0.7 - 0.6) * smooth(0, .25, av) * (1 - smooth(.86, 1, t))
            z = z + tilt * w * v
            z = z + wave * w * 0.9 * np.sin(t * TAU * wavef + phase + (v > 0) * 1.7) * av ** 2
            z = z - tip * width * smooth(.72, 1, t) ** 2
            return x + ox, y + oy, np.maximum(z, 0.0)
        self.param(f)


# -- finishing -------------------------------------------------------------

def value_noise(h, w, cell, rng, octaves=4, gain=0.5):
    out = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        c = max(2.0, cell / 2 ** o)
        gh, gw = int(h / c) + 4, int(w / c) + 4
        g = rng.standard_normal((gh, gw)).astype(np.float32)
        yy = np.arange(h, dtype=np.float32) / c + 1
        xx = np.arange(w, dtype=np.float32) / c + 1
        layer = ndi.map_coordinates(g, np.meshgrid(yy, xx, indexing='ij'), order=3, mode='reflect')
        out += amp * layer
        tot += amp
        amp *= gain
    return out / tot


def down(a, k):
    h, w = a.shape[0] // k * k, a.shape[1] // k * k
    return a[:h, :w].reshape(h // k, k, w // k, k).mean((1, 3))


def shift(a, dy, dx):
    """Sample a at (y + dy, x + dx) with bilinear weights, edge clamped."""
    y0, x0 = int(np.floor(dy)), int(np.floor(dx))
    fy, fx = dy - y0, dx - x0
    H, W = a.shape
    pad = max(abs(y0), abs(x0)) + 2
    p = np.pad(a, pad, mode='edge')

    def g(oy, ox):
        return p[pad + oy:pad + oy + H, pad + ox:pad + ox + W]
    return ((1 - fy) * ((1 - fx) * g(y0, x0) + fx * g(y0, x0 + 1))
            + fy * ((1 - fx) * g(y0 + 1, x0) + fx * g(y0 + 1, x0 + 1)))


def horizon(h, ang, reach, steps):
    """Largest slope seen looking along ang (screen radians, y down)."""
    best = np.zeros_like(h)
    dx, dy = np.cos(ang), np.sin(ang)
    for i in range(1, steps + 1):
        d = 1.0 + (reach - 1.0) * (i / steps) ** 1.7
        best = np.maximum(best, (shift(h, dy * d, dx * d) - h) / d)
    return best


LIGHT_AZ = np.radians(-128)  # towards the light: up and to the left


def finish(panel, zmax=70.0, soften=0.75, hand=0.16, seed=3, melt=5.0):
    """Height buffer -> finished relief at 1x: edges eased into the wall, surface hand-worked."""
    z = panel.z
    med = ndi.median_filter(z, 3)                          # close stray pinholes
    z = np.where(med - z > 1.5, med, z)
    zm = zmax * panel.ss                                   # soft ceiling, in supersampled units
    z = zm * (1 - np.exp(-z / zm))
    # Ease silhouettes down to the wall instead of ending in a cliff.
    inside = z > 0.6
    d = ndi.distance_transform_edt(inside) - ndi.distance_transform_edt(~inside)
    d = np.maximum(ndi.gaussian_filter(d.astype(np.float32), .8 * panel.ss) / panel.ss, 0)   # sub-pixel smooth outline
    thick = ndi.maximum_filter(ndi.zoom(d, .25, order=1), 9)
    thick = ndi.zoom(thick, (z.shape[0] / thick.shape[0], z.shape[1] / thick.shape[1]), order=1)[:z.shape[0], :z.shape[1]]
    r = np.clip(thick * .55, 1.2, melt)                    # thin stems keep their height
    q = np.clip((d + .15) / r, 0, 1)
    z = z * np.sqrt(np.clip(1 - (1 - q) ** 2, 0, 1)) ** .9
    h = down(z, panel.ss) / panel.ss
    rng = np.random.default_rng(seed)
    H, W = h.shape
    h = ndi.gaussian_filter(h, soften)
    foot = ndi.gaussian_filter(h, 3.0)
    k = 1 - smooth(0.0, 5.0, h)
    h = lerp(h, np.maximum(h, foot * 0.42), k)
    body = smooth(1.0, 10.0, h)
    h = h + hand * body * value_noise(H, W, 44, rng, 3) * 2.2
    return np.maximum(h, 0).astype(np.float32)


def bake(h, slope=1.0):
    gy, gx = np.gradient(h * slope)
    g = np.sqrt(gx * gx + gy * gy)
    lim = 1 / np.sqrt(1 + (g / 2.4) ** 2)
    gx, gy = gx * lim, gy * lim
    inv = 1 / np.sqrt(1 + gx * gx + gy * gy)
    nx, ny, nz = -gx * inv, -gy * inv, inv
    # ambient occlusion: close contact from horizons, broad falloff from blurs
    occ = 0
    N = 20
    hs = h * slope
    for i in range(N):
        t = horizon(hs, TAU * i / N, 26, 8)
        occ = occ + t / np.sqrt(1 + t * t)
    ao = 1 - occ / N
    wide = 0
    for sg, w in ((12, .5), (26, .3), (52, .2)):
        d = np.maximum(ndi.gaussian_filter(hs, sg) - hs, 0) / sg
        wide = wide + w * d / (d + .55)
    ao = ao * (1 - .42 * wide)
    # sun horizon, averaged over a small arc so shadows have a soft edge
    hz = 0
    A = (-9, -4.5, 0, 4.5, 9)
    for d in A:
        hz = hz + horizon(hs, LIGHT_AZ + np.radians(d), 150, 40)
    hz = hz / len(A)
    return dict(h=h, nx=nx, ny=ny, nz=nz, ao=ao.astype(np.float32), hz=hz.astype(np.float32))


def light(m, s=1.0, shine=0.7, wall=(240, 240, 228)):
    """The shader's lighting (CARVE in js/relief.js) on a flat wall, as 0..1 RGB.
    s is how far the carving stands out: 0 is flush, 1 is fully carved."""
    up = np.maximum(m['nz'], .12)
    gx, gy = -m['nx'] / up * s, -m['ny'] / up * s
    inv = 1 / np.sqrt(1 + gx * gx + gy * gy)
    sun = (-.4429, -.5668, .6947)
    ndl = (-gx * sun[0] - gy * sun[1] + sun[2]) * inv / sun[2]
    ndl = np.where(ndl > .25, ndl, .25 / (1 + (.25 - ndl) * 1.6))
    lit = 1 - smooth(.386, 1.400, m['hz'] * s) * smooth(0, .3, s)
    ao = lerp(1.0, m['ao'], min(1, s * 1.05))
    key = ndl * (.34 + .66 * lit)
    sky = (.36 + .64 * ao ** 1.15) * (.74 + .26 * inv)
    L = (.60 * key + .40 * sky) * (1 - .055 * smooth(.4, 7.0, m['h'] * s))
    dark = np.maximum(1 - L, 0)
    dark = np.clip(dark / (1 + .85 * dark) / .68, 0, .92)[..., None]
    glow = np.maximum(L - 1, 0)
    glow = ((1 - np.exp(-glow * glow / (glow + .03) * 7)) * shine)[..., None]
    shaded = lerp(np.array(wall) / 255, np.array([.300, .320, .215]), dark)
    return lerp(shaded, 1.0, glow)
