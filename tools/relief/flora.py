"""Foliage built from clay.py primitives."""
import numpy as np
from clay import Curve, TAU, smooth, lerp, rot


def bud(p, x, y, ang, L, z0=5.0, fat=.24):
    def place(u, v):
        a, b = rot(u, v, ang)
        return x + a * L, y + b * L
    c = Curve([place(0, 0), place(.5, .015), place(1, 0)])
    shp = lambda t: np.sin(np.pi * np.clip(t, 0, 1) ** .72) ** .9
    for off, w, zz in ((-.07, .8, 0), (.07, .8, .02), (0, .78, .09)):
        cc = Curve([place(0, 0), place(.5, off), place(1, off * .2)])
        p.leaf(cc, fat * L * w, z0=z0 + zz * L, arch=L * .05, cup=.62, rib=.05, shape=shp)
    for s in (-1, 1):
        p.leaf([place(-.04, 0), place(.16, s * .13), place(.40, s * .20)], .075 * L, z0=z0 + L * .10, arch=L * .03, cup=.4, tip=.4)
    p.leaf([place(-.04, 0), place(.18, .02), place(.42, .03)], .08 * L, z0=z0 + L * .17, arch=L * .03, cup=.4, tip=.4)


def lobe(p, x, y, a, size, sgn, g, z0, depth=1.0, n=5, span=1.16, sweep=.55, notch=.50, lift=.10, over=True):
    """One palmate acanthus lobe carved from a single piece: gouged channels meet at the
    base, crisp arrises stand between them and the leaflets part towards the rim."""
    jit = g.uniform(-.04, .04, n + 1)
    ln = g.uniform(.95, 1.05, n)
    ph = g.uniform(0, TAU)

    def f(u, v):
        q = np.clip(v, 0, 1) * n
        j = np.minimum(np.floor(q), n - 1).astype(int)
        w = (q - j) * 2 - 1
        aw = np.abs(w)
        c = (j + .5) / n * 2 - 1                                   # -1 = towards the foot, +1 = towards the tip
        env = (1 - .40 * np.abs(c - .12) ** 1.7) * ln[j]
        R = size * env * (1 - notch * aw ** 1.75)
        uu = np.clip(u, 0, 1)
        r = R * uu
        vv = (q / n) * 2 - 1
        th = a - sgn * span * vv + sgn * jit[j] * uu
        th = th - sgn * (-1) * sweep * (.35 + .65 * (1 - vv) / 2) * (r / size) ** 1.5 * -1
        half = r * span / n
        z = depth * size * (.035 + lift * np.sin(np.pi * np.clip(r / size, 0, 1) ** .62 * .93))
        z = z + depth * size * .035 * (1 - np.abs(c)) * smooth(.1, .7, uu)        # middle leaflet rides highest
        z = z - depth * half * .92 * (1 - aw ** 1.5) * smooth(.02, .22, uu) * (1 - .45 * uu ** 2)   # gouge
        z = z - depth * size * .055 * smooth(.80, 1.0, uu) ** 1.7                 # edges turn down
        return x + r * np.cos(th), y + r * np.sin(th), np.maximum(z0 + z, .2)
    p.param(f, over=over, dens=1.7)


def acanthus(p, spine, width, seed=4, z0=4.0, lobes=5, depth=1.0, base=.10, n=5, ribw=.15, sweep=.55, flutes=5, lean=(1.12, .62)):
    """Roman acanthus leaf: overlapping palmate lobes, fluted rib, tip rolling forward."""
    g = np.random.default_rng(seed)
    c = spine if isinstance(spine, Curve) else Curve(spine)
    env = lambda t: np.sin(np.pi * np.clip(t * .74 + .20, 0, 1)) ** .75 * (1 - .22 * t)
    ts = [base + (.80 - base) * (i / max(1, lobes - 1)) ** .92 for i in range(lobes)]
    half = lambda t: width * ribw * (1 - np.clip(t, 0, 1)) ** .75 + width * .018
    for i in reversed(range(lobes)):                              # lower lobes lap over the ones above
        t = ts[i]
        x, y = c.at(t)
        a = c.angle(t)
        for sgn in (-1, 1):
            size = width * env(t) * g.uniform(.96, 1.05)
            nx, ny = -np.sin(a) * sgn, np.cos(a) * sgn
            o = half(t) * .55
            bx, by = x + nx * o, y + ny * o
            lobe(p, bx, by, a + sgn * lerp(lean[0], lean[1], t), size, sgn, g, z0 + depth * width * .012 * (lobes - i), depth,
                 n if size > width * .42 else max(3, n - 2), sweep=sweep)

    def rib(t, v):                                                # fluted rib, splayed at the foot
        v = v * 2 - 1
        x, y = c.at(t)
        tx, ty = c.tangent(t)
        w = half(t)
        fl = np.abs(np.sin(np.pi * (v * .5 + .5) * flutes))
        z = z0 + depth * width * (.135 + .05 * t) * (1 - .38 * v ** 2) - depth * w * .30 * fl ** .8 * (1 - .4 * t)
        z = z * smooth(-.02, .13, t + .05 * (1 - v ** 2)) ** .8
        w = w * (.62 + .38 * smooth(0, .16, t))
        return x - ty * w * v, y + tx * w * v, z
    p.param(rib)
    x, y = c.at(.86)
    lobe(p, x, y, c.angle(.94), width * env(.86) * 1.02, 1, g, z0 + depth * width * .10, depth * 1.15, n, span=1.25, sweep=.0, lift=.16)
    return c


def scroll(p, x, y, R, start=0.0, turns=1.30, sgn=1, seed=9, z0=5.0, thick=.055, foot=.9, sway=.35, k=.155, size=.60, reach=.90, lean=.62):
    """Acanthus scroll (rinceau): lobes run along the outside of a spiralling cane. A rosette sits at (x, y)."""
    g = np.random.default_rng(seed)
    th = np.linspace(0, turns * TAU, 120)
    r = R * np.exp(-k * th)
    pts = [(x + np.cos(start + sgn * q) * rr, y + np.sin(start + sgn * q) * rr) for q, rr in zip(th, r)]
    a0 = np.arctan2(pts[1][1] - pts[0][1], pts[1][0] - pts[0][0])   # reverse curve that feeds the spiral, tangent-continuous
    px, py = pts[0]
    pre, m = [], 40
    ds = foot * R / m
    for i in range(1, m + 1):
        aa = a0 - sgn * sway * (i / m) ** 1.5
        px, py = px - np.cos(aa) * ds, py - np.sin(aa) * ds
        pre.append((px, py))
    pts = pre[::-1] + pts
    c = Curve(pts[::3] + [pts[-1]], n=1400)
    w = R * thick
    env = lambda t: size * R * (.70 + .30 * smooth(0, .22, t)) * (1 - .70 * smooth(.15, 1.0, t))
    # space the lobes by their own size so they always overlap
    ts, t = [], .03
    while t < reach:
        ts.append(t)
        t += env(t) * .60 / c.length
    for i in reversed(range(len(ts))):
        t = ts[i]
        px, py = c.at(t)
        a = c.angle(t)
        sz = env(t)
        out = -sgn
        lobe(p, px - np.sin(a) * out * w * .2, py + np.cos(a) * out * w * .2, a + out * lean, sz * g.uniform(.95, 1.05), out, g,
             z0 + w * .04 * (len(ts) - i), 1.0, 5 if sz > R * .16 else 3, span=1.02, sweep=.62)
    for off, rad, zz in ((-.95, .50, 0), (.95, .50, 0), (0, .74, .35)):       # fluted cane
        def f(t, a, off=off, rad=rad, zz=zz):
            px, py = c.at(t)
            tx, ty = c.tangent(t)
            tw = w * (1 - .55 * t) * smooth(-.02, .05, t)
            o = off * tw + np.cos(a * np.pi) * tw * rad
            return px - ty * o, py + tx * o, z0 + tw * (1.5 + zz) + np.sin(a * np.pi) * tw * rad
        p.param(f)
    return c


def branch(p, spine, r=3.2, z0=5.0, taper=.35):
    c = spine if isinstance(spine, Curve) else Curve(spine)
    p.tube(c, lambda t: r * (1 - (1 - taper) * t) * (1 + .06 * np.sin(t * 40)), z0)
    return c


def olive(p, spine, leaf=92, seed=5, z0=5.0, r=3.4, n=11, fruit=.45):
    """Olive bough: slim opposite leaves and a few fruits."""
    g = np.random.default_rng(seed)
    c = branch(p, spine, r, z0)
    for i in range(n):
        t = .04 + (.97 - .04) * i / (n - 1)
        x, y = c.at(t)
        a = c.angle(t)
        ln = leaf * lerp(1.0, .68, t) * g.uniform(.86, 1.12)
        for s in (-1, 1):
            if g.random() < .06 and i < n - 1:
                continue
            aa = a + s * g.uniform(.52, .92)
            bend = -s * g.uniform(.10, .55)
            q = [(x, y)]
            for k in (.4, .75, 1.0):
                an = aa + bend * k
                q.append((x + np.cos(an) * ln * k, y + np.sin(an) * ln * k))
            p.leaf(q, ln * .105 * g.uniform(.9, 1.15), z0=z0 + g.uniform(-1, 4), arch=ln * g.uniform(.07, .16), cup=.42,
                   rib=.34, tilt=g.uniform(-.35, .35), tip=.5,
                   shape=lambda t: np.maximum(.16 * (1 - t), np.sin(np.pi * np.clip((t - .06) / .94, 0, 1) ** .9) ** .85))
        if g.random() < fruit and .06 < t < .9:
            s = 1 if g.random() < .5 else -1
            aa = a + s * g.uniform(1.0, 1.7)
            d = leaf * g.uniform(.24, .34)
            fx, fy = x + np.cos(aa) * d, y + np.sin(aa) * d
            p.tube([(x, y), (lerp(x, fx, .6), lerp(y, fy, .6) + 1), (fx, fy)], r * .32, z0 + 2)
            p.ball(fx, fy, leaf * .125, leaf * .092, a=aa, z0=z0 + 3, flat=.98)
            p.ball(fx + np.cos(aa) * leaf * .115, fy + np.sin(aa) * leaf * .115, leaf * .014, z0=z0 + 5, flat=1)
    x, y = c.at(1)
    a = c.angle(1)
    p.leaf([(x, y), (x + np.cos(a) * leaf * .35, y + np.sin(a) * leaf * .35), (x + np.cos(a + .1) * leaf * .72, y + np.sin(a + .1) * leaf * .72)],
           leaf * .11, z0=z0, arch=6, cup=.4, rib=.3, tip=.5)
    return c


def rose_leaf(p, x, y, ang, L, seed=7, z0=4.0, bend=.25):
    """Broad serrated leaf with raised pleats between the veins."""
    g = np.random.default_rng(seed)
    q = [(x, y)]
    for k in (.35, .7, 1.0):
        an = ang + bend * k
        q.append((x + np.cos(an) * L * k, y + np.sin(an) * L * k))
    c = Curve(q)
    W = L * .33
    ph = g.uniform(0, 6)

    def f(t, v):
        v = v * 2 - 1
        av = np.abs(v)
        px, py = c.at(t)
        tx, ty = c.tangent(t)
        saw = ((t * 15 - .0) % 1.0)
        w = W * np.sin(np.pi * np.clip(t, 0, 1) ** .66) ** .82 * (1 + .075 * (1 - saw) * smooth(.80, 1, av) * smooth(.03, .15, t))
        z = z0 + L * .10 * np.sin(np.pi * t ** .8)
        z = z + w * .30 * (1 - (av - .42) ** 2 * 1.6)
        z = z - L * .045 * np.exp(-(v / .075) ** 2) * (1 - t) ** .5
        vv = (t * 7.2 - av * 1.35)
        z = z + L * .020 * (np.abs(np.sin(np.pi * vv)) ** .55 - .75) * smooth(.04, .3, av) * (1 - .5 * t)
        z = z + w * .16 * np.sin(t * 10 + ph + (v > 0) * 2) * av ** 2
        z = z - L * .10 * smooth(.75, 1, t) ** 2
        fwd = .16 * w * av                                  # veins sweep forward
        return px - ty * w * v + tx * fwd, py + tx * w * v + ty * fwd, np.maximum(z, 0)
    p.param(f)


def wheat(p, spine, seed=8, z0=5.0, grain=24, r=2.4, ear=.44, awn=2.6):
    """Bearded wheat: pointed spikelets in two staggered ranks, a third down the middle, long awns."""
    g = np.random.default_rng(seed)
    c = Curve(spine) if not isinstance(spine, Curve) else spine
    p.tube(c, lambda t: r * (1.15 - .45 * t), z0)
    husk = lambda t: np.sin(np.pi * np.clip(.04 + t * .96, 0, 1) ** .62) ** .9
    n = int(c.length * ear / (grain * .50))

    def spike(x, y, a, ln, w, z, bend):
        q = [(x, y)] + [(x + np.cos(a - bend * k) * ln * k, y + np.sin(a - bend * k) * ln * k) for k in (.4, .75, 1.0)]
        p.leaf(q, w, z0=z, arch=ln * .13, cup=.62, rib=.30, tip=.55, shape=husk)
        return q[-1]
    for i in range(n):
        u = i / (n - 1)
        k = lerp(.62, 1.0, smooth(0, .30, u)) * (1 - .42 * smooth(.55, 1, u))
        for s in (-1, 1, 0):
            t = 1 - ear + ear * min(1, u + (.5 / n if s == 1 else .25 / n if s == 0 else 0))
            x, y = c.at(t)
            a = c.angle(t)
            off = s * grain * .17 * k
            sx, sy = x - np.sin(a) * off, y + np.cos(a) * off
            aa = a + (s * .50 if s else (.16 if i % 2 else -.16)) + g.uniform(-.05, .05)
            ln = grain * (1.42 if s else 1.18) * k
            ex, ey = spike(sx, sy, aa, ln, ln * (.170 if s else .175), z0 + (2 if s else 6.5), s * .30)
            if awn and (s or i % 3 == 0):
                al = grain * awn * g.uniform(.80, 1.12) * lerp(1.0, .75, u)
                b = aa - s * .30
                p.tube([(ex - np.cos(b) * 3, ey - np.sin(b) * 3), (ex + np.cos(b - s * .04) * al * .5, ey + np.sin(b - s * .04) * al * .5),
                        (ex + np.cos(b - s * .02) * al, ey + np.sin(b - s * .02) * al)], lambda t: 1.25 * (1 - .80 * t), z0 + 3, flat=1)
    return c
