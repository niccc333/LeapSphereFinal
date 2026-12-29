"""Doves in flight, feather by feather, in the manner of Roman wall relief."""
import numpy as np
from scipy.interpolate import PchipInterpolator
from clay import Curve, TAU, smooth, lerp

D = np.pi / 180


class Dove:
    """Local space: head to the left (-x), y up, body about one unit long."""

    def __init__(self, panel, x, y, size, ang=0.0, flip=False, lift=4.0, press=1.0, seed=1):
        self.p, self.x, self.y, self.s = panel, x, y, size
        self.ca, self.sa = np.cos(ang), np.sin(ang)
        self.fx = -1.0 if flip else 1.0
        self.lift, self.press = lift, press
        self.g = np.random.default_rng(seed)

    def put(self, u, v, z):
        u = u * self.fx
        X = u * self.ca - (-v) * self.sa
        Y = u * self.sa + (-v) * self.ca
        return self.x + X * self.s, self.y + Y * self.s, np.maximum(z * self.s * self.press + self.lift, 0)

    # -- parts ------------------------------------------------------------
    def feather(self, bx, by, a, L, W, z0, z1=None, bend=0.0, tilt=0.0, quill=.16, cup=.16, blunt=.80, barbs=True, root=.45):
        z1 = z0 if z1 is None else z1
        c = Curve([(bx + np.cos(a + bend * k) * L * k, by + np.sin(a + bend * k) * L * k) for k in (0, .35, .7, 1.0)], n=120)
        g = self.g
        ph = g.uniform(0, 6)
        split = g.uniform(.45, .85) if g.random() < .22 else None

        def f(t, v):
            v = v * 2 - 1
            av = np.abs(v)
            x, y = c.at(t)
            tx, ty = c.tangent(t)
            w = W * lerp(root, 1.0, smooth(0, .30, t)) * np.sqrt(np.clip(1 - (np.clip(t - blunt, 0, 1) / (1 - blunt)) ** 2.3, 0, 1))
            z = lerp(z0, z1, t) + W * cup * (1 - v ** 2) + tilt * W * v
            z = z + W * quill * np.exp(-(v / .085) ** 2) * (1 - .75 * t)
            if barbs:
                z = z + W * .0075 * np.sin((t * L / W * 3.1 + av * 1.3) * TAU + ph) * smooth(.12, .3, av) * smooth(1, .9, av)
            if split is not None:                          # a parted barb, as in real plumage
                z = z - W * .13 * np.exp(-((t - split - av * .10) / .018) ** 2) * smooth(.2, .5, v)
            z = z - W * .10 * smooth(.86, 1, av)
            return self.put(x - ty * w * v, y + tx * w * v, z)
        self.p.param(f, dens=1.35)

    def body(self, pts, radii, z0, flat=1.0, scales=.026):
        c = Curve(pts, n=300)
        tt = np.linspace(0, 1, len(radii))
        fine = np.linspace(0, 1, 300)
        rr = PchipInterpolator(tt, radii)(fine)
        zc = PchipInterpolator(np.linspace(0, 1, len(z0)), z0)(fine)

        def f(t, a):
            x, y = c.at(t)
            tx, ty = c.tangent(t)
            r = np.interp(t, fine, rr)
            ca, sa = np.cos(a * np.pi), np.sin(a * np.pi)
            # contour plumage: soft lapped tufts, hinted rather than drawn
            N, M = 15, 8
            tw = t + .010 * np.sin(a * 21 + t * 17)
            row = np.floor(tw * N)
            u = tw * N - row
            q = (a * M + .5 * (row % 2) + .10 * np.sin(row * 2.4)) % 1.0 - .5
            sc = np.clip(1 - (q / .55) ** 2 - ((u - .05) / 1.0) ** 2, 0, 1) ** .8
            keep = smooth(.74, .46, t) * smooth(.02, .14, t) * (.45 + .55 * np.sin(a * np.pi))
            r2 = r * (1 + scales * (sc - .45) * keep)
            r2 = r2 * (1 + .010 * np.sin(a * 34 + 5 * np.sin(t * 9)) * smooth(.1, .3, t) * smooth(1, .7, t))
            return self.put(x - ty * r2 * ca, y + tx * r2 * ca, np.interp(t, fine, zc) + r2 * sa * flat)
        self.p.param(f)
        return c

    def tube(self, pts, r0, r1, z):
        c = Curve(pts, n=80)

        def f(t, a):
            x, y = c.at(t)
            tx, ty = c.tangent(t)
            r = lerp(r0, r1, t)
            return self.put(x - ty * r * np.cos(a * np.pi), y + tx * r * np.cos(a * np.pi), z + r * np.sin(a * np.pi))
        self.p.param(f)

    def ball(self, x, y, r, z):
        def f(u, v):
            a, b = u * np.pi / 2, v * TAU
            return self.put(x + r * np.sin(a) * np.cos(b), y + r * np.sin(a) * np.sin(b), z + r * np.cos(a))
        self.p.param(f)

    def wing(self, S, E, W, T, angs, prim=.70, z=(.02, .10), k=1.0, up=1, arm=.060):
        """S shoulder, E elbow, W wrist, T hand tip. angs: directions (deg) of the outermost
        primary, innermost primary, innermost secondary and tertials."""
        g = self.g
        S, E, W, T = (np.array(q, float) for q in (S, E, W, T))
        a_out, a_in, a_sec, a_ter = (a * D for a in angs)
        zb, zt = z                                          # height at the trailing tips / at the arm
        flight = []
        n = 10
        for i in range(n):
            u = i / (n - 1)                                 # 0 at the hand tip
            b = lerp(T, W, u ** .92)
            a = lerp(a_out, a_in, u ** .88)
            ln = prim * (1 - .035 * max(0, 1 - i) - .40 * u ** 1.35)
            flight.append((b, a, ln, .044 + .010 * u, u))
        m = 11
        for i in range(1, m + 1):
            u = i / m
            b = lerp(W, E, u)
            a = lerp(a_in, a_sec, u)
            flight.append((b, a, prim * (.60 - .05 * u), .055, 1.0))
        for i in range(1, 5):
            u = i / 4
            b = lerp(E, S, u * .75)
            a = lerp(a_sec, a_ter, u)
            flight.append((b, a, prim * (.54 - .09 * u), .058, 1.0))
        N = len(flight)
        for i, (b, a, ln, w, u) in enumerate(flight):       # each feather laps the one outside it
            lay = i / N
            self.feather(b[0], b[1], a + g.uniform(-.018, .018), ln * g.uniform(.975, 1.02) * k, w * k * 1.06,
                         zt * .50 + lay * .022, zb + lay * .020, bend=up * lerp(.20, .07, min(1, u)), tilt=up * .34, quill=.17)
        # coverts: three lapped rows, shorter and higher towards the arm
        def rowpts(cnt, stop=.80):
            path = np.array([T, W, E, lerp(E, S, stop)])
            seg = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(path, axis=0).T))])
            q = np.linspace(0, seg[-1], cnt)
            return np.stack([np.interp(q, seg, path[:, 0]), np.interp(q, seg, path[:, 1])], 1), q / seg[-1], seg[1] / seg[-1], seg[2] / seg[-1]
        for cnt, ln, w, zz, off in ((23, .345, .042, .60, 0), (24, .225, .036, .78, .3), (25, .135, .032, .93, .6)):
            pts, q, qW, qE = rowpts(cnt)
            for i in range(cnt):
                u = q[i]
                if u < qW:
                    a, sc = lerp(a_out, a_in, (u / qW) ** .88), lerp(.72, 1.0, u / qW)
                elif u < qE:
                    a, sc = lerp(a_in, a_sec, (u - qW) / (qE - qW)), 1.0
                else:
                    a, sc = lerp(a_sec, a_ter, (u - qE) / (1 - qE)), 1.0
                self.feather(pts[i, 0], pts[i, 1], a + g.uniform(-.04, .04), prim / .70 * ln * sc * g.uniform(.95, 1.05) * k, w * k * sc ** .5 * 1.08,
                             lerp(zb, zt, zz) + i * .0006, lerp(zb, zt, zz) - .030, bend=up * .12, tilt=up * .30, quill=.10, blunt=.62, barbs=False)
        # the arm itself: a rounded leading edge
        c = Curve([S, lerp(S, E, .55), E, lerp(E, W, .5), W, lerp(W, T, .55), T], n=200)

        def f(t, a):
            x, y = c.at(t)
            tx, ty = c.tangent(t)
            r = arm * k * (1 - .70 * t ** 1.1) * (1 + .10 * np.sin(t * 46 + a * 9) * smooth(1, .5, t) * .5)
            return self.put(x - ty * r * np.cos(a * np.pi), y + tx * r * np.cos(a * np.pi), zt * .90 + r * np.sin(a * np.pi) * .72)
        self.p.param(f)
        # small scale feathers wrapping the arm
        for r_, cnt, ln in ((.35, 19, .080), (-.05, 21, .070)):
            for i in range(cnt):
                t = .03 + .90 * i / cnt
                x, y = c.at(t)
                tx, ty = c.tangent(t)
                near = arm * k * (1 - .7 * t)
                u = i / cnt
                a = lerp(a_ter, a_in, min(1, u * 1.4)) if u < .7 else lerp(a_in, a_out, (u - .7) / .3)
                self.feather(x + np.cos(a) * near * r_, y + np.sin(a) * near * r_, a + g.uniform(-.08, .08), ln * k * (1 - .35 * t), .021 * k,
                             zt * .90 + near * .66, zt * .90 + near * .30, quill=.06, blunt=.5, tilt=up * .16, barbs=False, cup=.30)

    def tail(self, x, y, a, spread=30, L=.50, n=11, z=.05, W=.050):
        order = sorted(range(n), key=lambda i: -abs(i - (n - 1) / 2))
        for i in order:
            u = (i / (n - 1)) * 2 - 1
            lay = (1 - abs(u))
            self.feather(x, y, a * D + u * spread * D, L * (1 - .07 * u * u) * self.g.uniform(.98, 1.02), W, z + .030 * lay, z * .5 + .030 * lay,
                         bend=u * .10, tilt=-np.sign(u) * .22, quill=.20, blunt=.84, root=.5)
        for cnt, ln, zz in ((8, .24, .045), (6, .15, .065)):
            for i in range(cnt):
                u = (i / (cnt - 1)) * 2 - 1
                self.feather(x - np.cos(a * D) * .03, y - np.sin(a * D) * .03, a * D + u * spread * .85 * D, ln, .040, z + zz - .012 * abs(u), z + zz - .03,
                             quill=.08, blunt=.6, barbs=False, tilt=-np.sign(u) * .15)

    def head(self, x, y, a, z, r=.086):
        """Beak, cere and eye. a is the way the head points."""
        ca, sa = np.cos(a), np.sin(a)
        q = lambda u, v: (x + u * ca - v * sa, y + u * sa + v * ca)
        for (v0, v1, w, ln, zz) in ((-.010, -.018, .0135, .066, -.004), (.006, -.014, .0165, .082, .012)):
            c = Curve([q(r * .80, v0), q(r * .80 + ln * .55, (v0 + v1) * .4 + .006), q(r * .80 + ln, v1)], n=60)

            def f(t, v, c=c, w=w, zz=zz):
                px, py = c.at(t)
                tx, ty = c.tangent(t)
                ww = w * (1 - t ** 1.7) ** .8
                aa = v * np.pi
                return self.put(px - ty * ww * np.cos(aa), py + tx * ww * np.cos(aa), z + zz + ww * np.sin(aa) * 1.1)
            self.p.param(f)
        self.ball(*q(r * 1.02, .010), .0125, z + .020)
        ex, ey = q(r * .16, .016)
        # eye: a ring with a bead set in it
        def ring(u, v):
            b = u * TAU
            rr = .0165 + .0036 * np.cos(v * np.pi)
            return self.put(ex + rr * np.cos(b), ey + rr * np.sin(b) * .86, z + r * .92 + .0036 * np.sin(v * np.pi) + .002)
        self.p.param(ring)
        self.ball(ex, ey, .0105, z + r * .92 + .001)

    def foot(self, x, y, a, z=.05, s=1.0):
        ca, sa = np.cos(a), np.sin(a)
        q = lambda u, v: (x + (u * ca - v * sa) * s, y + (u * sa + v * ca) * s)
        self.tube([q(0, 0), q(.05, .003), q(.105, 0)], .0115 * s, .0095 * s, z)
        for v, l in ((-.030, .064), (0, .078), (.030, .064)):
            self.tube([q(.100, 0), q(.100 + l * .55, v * .9), q(.100 + l, v * 1.0 - .008)], .0085 * s, .0040 * s, z + .004)
        self.tube([q(.100, 0), q(.092, -.026), q(.070, -.046)], .0075 * s, .0035 * s, z)


def rising(p, x, y, size, ang=0.0, flip=False, seed=1, lift=3.0, press=.86):
    """Dove climbing, wings lifted, tail fanned."""
    d = Dove(p, x, y, size, ang, flip, lift, press, seed)
    # far wing first, low in the wall
    d.wing((-.18, .08), (-.24, .30), (-.40, .50), (-.44, .70), (112, 62, 30, 10), prim=.60, z=(.004, .050), k=.92, arm=.045)
    d.tail(.40, -.055, -13, spread=27, L=.50, z=.040)
    d.foot(.24, -.155, -28 * D, z=.045)
    d.foot(.16, -.175, -40 * D, z=.055)
    d.body([(.47, -.050), (.30, -.078), (.09, -.092), (-.12, -.062), (-.285, .022), (-.375, .105), (-.440, .168), (-.500, .182), (-.560, .176)],
           [.036, .080, .146, .180, .152, .098, .083, .080, .020], [.05, .055, .06, .065, .07, .085, .095, .10, .10])
    d.head(-.482, .182, 182 * D, .105)
    d.wing((-.13, .02), (.055, .235), (-.055, .515), (.085, .745), (69, 20, -8, -17), prim=.72, z=(.050, .145), k=1.0, up=-1)
    return d


def gliding(p, x, y, size, ang=0.0, flip=False, seed=2, lift=3.0, press=.86):
    """Dove banking past, seen from above, both wings open."""
    d = Dove(p, x, y, size, ang, flip, lift, press, seed)
    d.wing((-.13, .07), (-.03, .27), (-.20, .50), (-.12, .74), (70, 28, 2, -6), prim=.60, z=(.004, .075), k=.92, up=-1, arm=.050)
    d.tail(.37, -.01, -2, spread=25, L=.50, z=.045)
    d.body([(.45, -.01), (.28, -.012), (.06, -.010), (-.13, 0), (-.29, .012), (-.385, .028), (-.450, .042), (-.505, .046), (-.560, .040)],
           [.036, .078, .126, .148, .124, .082, .072, .073, .020], [.06, .07, .075, .08, .085, .095, .10, .10, .10])
    d.head(-.492, .045, 184 * D, .105, r=.078)
    d.wing((-.14, -.05), (-.01, -.27), (-.21, -.53), (-.13, -.80), (-66, -26, -2, 6), prim=.70, z=(.035, .125), k=1.0, up=1)
    return d
