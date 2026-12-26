# Both threads below the cloth through one stitch: two chains of points pushed about by the real needle, hook, plate, bobbin case and each other.
# Quasi-static: at each small step the machine moves, then both threads pull tight as far as what they touch allows.
import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common'))
from where import HERE
import numpy as np, numba as nb, math, time

ZT, ZB = 46.0, 44.2
ZP = 42.5
HZ = 27.2
PT0 = 33.6
EYE = 3.4
CATCH = 0.580
R = 0.20
ST = 3.6
ZM = 0.5 * (ZT + ZB)
RH = 13.2
SH = 0.42
SE = 4.0
RB = 9.6
RO = 14.18
Y0, Y1 = 0.88, 1.88  # hook: a ring open for 131 degrees, point at the front end, crook .42 rad behind the point
CR, CY0, CY1, CD = 9.3, 1.0, 1.9, 4.8  # bobbin case: flat in front, widest at the ring, domed behind
HR = 1.15
N, M = 320, 150
EXA = -0.50
EX = np.array([9.0 * math.sin(EXA), 0.60, HZ + 9.0 * math.cos(EXA)])
S0 = np.array([-ST + 0.66, 0.05, ZB - 0.20])
point = lambda ph: PT0 + 15.6 * (1 + math.cos(2 * math.pi * ph))
hook = lambda ph: 4 * math.pi * (ph - CATCH)


def ease(u):
    u = np.clip(u, 0, 1)
    return u * u * u * (10 - 15 * u + 6 * u * u)


@nb.njit(cache=True)
def beak(s):
    """radial and sideways extent of the hook this far behind its point"""
    u = min(max(s / SH, 0.0), 1.0)
    ro = RH - 0.22 * (1 - min(s / 0.25, 1.0))
    ri = ro - (0.04 + 0.71 * u**0.8) if s < SH else RB
    if s > SH + 0.12:
        ro = RO
    yc = 0.80 + (0.5 * (Y0 + Y1) - 0.80) * u
    h = 0.05 + (0.5 * (Y1 - Y0) - 0.05) * u**0.7
    return ri, ro, yc - h, yc + h


@nb.njit(cache=True)
def length(P):
    s = 0.0
    for i in range(len(P) - 1):
        s += math.sqrt((P[i + 1, 0] - P[i, 0]) ** 2 + (P[i + 1, 1] - P[i, 1]) ** 2 + (P[i + 1, 2] - P[i, 2]) ** 2)
    return s


@nb.njit(cache=True)
def pull(P, d, soft):
    """segments no longer than d; shorter ones are pushed out by the factor soft"""
    n = len(P)
    for sw in range(2):
        for j in range(n - 1):
            i = j if sw == 0 else n - 2 - j
            dx = P[i + 1, 0] - P[i, 0]
            dy = P[i + 1, 1] - P[i, 1]
            dz = P[i + 1, 2] - P[i, 2]
            l = math.sqrt(dx * dx + dy * dy + dz * dz) + 1e-12
            c = (l - d) / l
            if c < 0:
                c *= soft
            w0 = 0.0 if i == 0 else 1.0
            w1 = 0.0 if i == n - 2 else 1.0
            s = c / (w0 + w1)
            P[i, 0] += w0 * s * dx
            P[i, 1] += w0 * s * dy
            P[i, 2] += w0 * s * dz
            P[i + 1, 0] -= w1 * s * dx
            P[i + 1, 1] -= w1 * s * dy
            P[i + 1, 2] -= w1 * s * dz


@nb.njit(cache=True)
def bend(P, m, kb):
    n = len(P)
    for i in range(m, n - m):
        for k in range(3):
            c = 0.5 * (P[i - m, k] + P[i + m, k]) - P[i, k]
            P[i, k] += kb * c
            P[i - m, k] -= 0.5 * kb * c * (i - m > 0)
            P[i + m, k] -= 0.5 * kb * c * (i + m < n - 1)


@nb.njit(cache=True)
def tight(P, k):
    """pull towards the straight line between neighbours k points either side"""
    n = len(P)
    for o in range(2):
        for j in range(1, n - 1):
            i = j if o == 0 else n - 1 - j
            a = max(i - k, 0)
            b = min(i + k, n - 1)
            t = (i - a) / (b - a)
            for c in range(3):
                P[i, c] += 0.5 * (P[a, c] * (1 - t) + P[b, c] * t - P[i, c])


@nb.njit(cache=True)
def slow(P, O, lim):
    """no point may move further than lim in one go, so nothing is jumped over"""
    for i in range(len(P)):
        dx = P[i, 0] - O[i, 0]
        dy = P[i, 1] - O[i, 1]
        dz = P[i, 2] - O[i, 2]
        d = math.sqrt(dx * dx + dy * dy + dz * dz)
        if d > lim:
            f = lim / d
            P[i, 0] = O[i, 0] + dx * f
            P[i, 1] = O[i, 1] + dy * f
            P[i, 2] = O[i, 2] + dz * f


@nb.njit(cache=True)
def machine(x, y, z, a, pt, inneedle, zc, teal):
    """push one point of thread out of everything it touches"""
    if z > pt and not inneedle:
        hgt = z - pt
        rn = 0.46 if hgt > 3.2 else (0.30 * hgt / 1.3 if hgt < 1.3 else 0.30 + 0.16 * (hgt - 1.3) / 1.9)
        q = math.sqrt(x * x + y * y) + 1e-9
        if q < rn + R:
            f = (rn + R) / q
            x *= f
            y *= f
    # needle plate with its hole, then the cloth with its own small hole
    if z > ZP - R and z < ZB - 0.44:
        q = math.sqrt(x * x + y * y) + 1e-9
        if q > HR - R:
            down = z - (ZP - R)
            inn = q - (HR - R)
            up = (ZB - 0.44) - z
            if up < inn and up < down and up < 0.5:
                z = ZB - 0.44
            elif down < inn and down < 0.8:
                z = ZP - R
            else:
                f = (HR - R) / q
                x *= f
                y *= f
    if z > ZB - 0.22:
        q = math.sqrt(x * x + y * y) + 1e-9
        if q > zc:
            if z - (ZB - 0.22) < q - zc:
                z = ZB - 0.22
            else:
                f = zc / q
                x *= f
                y *= f
    dz = z - HZ
    r = math.sqrt(x * x + dz * dz) + 1e-9
    th = math.atan2(x, dz)
    s = a - th
    s = (s + math.pi * 0.75) % (2 * math.pi) - math.pi * 0.75
    if s > -0.02 and s < SE:
        ri, ro, y0, y1 = beak(max(s, 0.0))
        if s < SH and r < RH - 0.75 - 0.5 * R and s > SH - R / r and r > RB - R:  # against the crook
            if y > Y0 - R and y < Y1 + R:
                b = min(Y1 + R - y, y - (Y0 - R), (s - (SH - R / r)) * r)
                if b == Y1 + R - y:
                    y = Y1 + R
                elif b == y - (Y0 - R):
                    y = Y0 - R
                else:
                    t2 = th + (s - (SH - R / r))
                    x = r * math.sin(t2)
                    z = HZ + r * math.cos(t2)
        elif r > ri - R and r < ro + R and y > y0 - R and y < y1 + R:
            back = y1 + R - y
            front = y - (y0 - R)
            out = (ro + R) - r
            inn = r - (ri - R) if s < SH else 9.0
            fwd = (s - (SH - R / r)) * r if (s > SH - R / r and r < RH - 0.75) else 9.0
            if teal:
                back = 9.0
                out = 9.0
                inn = 9.0
                fwd = 9.0
            b = min(back, front, inn, fwd, out)
            if b == fwd:
                t2 = th + fwd / r
                x = r * math.sin(t2)
                z = HZ + r * math.cos(t2)
            elif b == inn:
                f = (ri - R) / r
                x *= f
                z = HZ + dz * f
            elif b == out:
                f = (ro + R) / r
                x *= f
                z = HZ + dz * f
            elif b == back:
                y = y1 + R
            else:
                y = y0 - R
    # bobbin case
    dz = z - HZ
    r = math.sqrt(x * x + dz * dz) + 1e-9
    if y > CY0 - R and r < CR + R:
        if y <= CY1:
            front = y - (CY0 - R)
            out = CR + R - r
            if teal or front < out:
                y = CY0 - R
            else:
                f = (CR + R) / r
                x *= f
                z = HZ + dz * f
        else:
            u = r / (CR + R)
            v = (y - CY1) / (CD + R)
            q = math.sqrt(u * u + v * v)
            if q < 1:
                gr = u / (CR + R)
                gy = v / (CD + R)
                g = math.sqrt(gr * gr + gy * gy) + 1e-12
                h = (1 - q) * q / (g + 1e-9) if q > 0.3 else 0.2
                h = min(h, 0.25)
                r2 = r + h * gr / g
                f = r2 / r
                x *= f
                z = HZ + dz * f
                y += h * gy / g
    return x, y, z


@nb.njit(cache=True)
def touch(P, Q, D, wq):
    """keep the two threads D apart: closest points of every pair of segments"""
    n = len(P)
    m = len(Q)
    lo = np.empty(3)
    hi = np.empty(3)
    hits = 0
    for k in range(3):
        lo[k] = Q[:, k].min() - D
        hi[k] = Q[:, k].max() + D
    for i in range(n - 1):
        if (
            P[i, 0] < lo[0]
            or P[i, 0] > hi[0]
            or P[i, 1] < lo[1]
            or P[i, 1] > hi[1]
            or P[i, 2] < lo[2]
            or P[i, 2] > hi[2]
        ):
            continue
        j = 0
        while j < m - 1:
            wx = P[i, 0] - Q[j, 0]
            wy = P[i, 1] - Q[j, 1]
            wz = P[i, 2] - Q[j, 2]
            g = math.sqrt(wx * wx + wy * wy + wz * wz)
            ux = P[i + 1, 0] - P[i, 0]
            uy = P[i + 1, 1] - P[i, 1]
            uz = P[i + 1, 2] - P[i, 2]
            vx = Q[j + 1, 0] - Q[j, 0]
            vy = Q[j + 1, 1] - Q[j, 1]
            vz = Q[j + 1, 2] - Q[j, 2]
            lu = math.sqrt(ux * ux + uy * uy + uz * uz)
            lv = math.sqrt(vx * vx + vy * vy + vz * vz) + 1e-9
            if g > D + lu + lv:
                j += max(1, int((g - D - lu - lv) / (lv * 1.05)))
                continue
            A = ux * ux + uy * uy + uz * uz + 1e-12
            B = ux * vx + uy * vy + uz * vz
            C = vx * vx + vy * vy + vz * vz + 1e-12
            E = ux * wx + uy * wy + uz * wz
            F = vx * wx + vy * wy + vz * wz
            de = A * C - B * B
            s = min(max((B * F - C * E) / de, 0.0), 1.0) if de > 1e-10 * A * C else 0.0
            t = min(max((B * s + F) / C, 0.0), 1.0)
            s = min(max((B * t - E) / A, 0.0), 1.0)
            nx = wx + s * ux - t * vx
            ny = wy + s * uy - t * vy
            nz = wz + s * uz - t * vz
            d = math.sqrt(nx * nx + ny * ny + nz * nz)
            if d < D and d > 1e-6:
                hits += 1
                c = 0.5 * (D - d) / d
                wp = 1 - wq
                for I, wi in ((i, 1 - s), (i + 1, s)):
                    if I > 0 and I < n - 1:
                        P[I, 0] += 2 * c * wp * wi * nx
                        P[I, 1] += 2 * c * wp * wi * ny
                        P[I, 2] += 2 * c * wp * wi * nz
                for J, wj in ((j, 1 - t), (j + 1, t)):
                    if J > 0 and J < m - 1:
                        Q[J, 0] -= 2 * c * wq * wj * nx
                        Q[J, 1] -= 2 * c * wq * wj * ny
                        Q[J, 2] -= 2 * c * wq * wj * nz
            j += 1
    return hits


@nb.njit(cache=True)
def even(P):
    """points spread evenly again, so slack does not collect anywhere"""
    n = len(P)
    s = np.zeros(n)
    for i in range(1, n):
        s[i] = s[i - 1] + math.sqrt(
            (P[i, 0] - P[i - 1, 0]) ** 2 + (P[i, 1] - P[i - 1, 1]) ** 2 + (P[i, 2] - P[i - 1, 2]) ** 2
        )
    O = np.empty_like(P)
    j = 0
    for i in range(n):
        q = s[-1] * i / (n - 1)
        while j < n - 2 and s[j + 1] < q:
            j += 1
        t = (q - s[j]) / (s[j + 1] - s[j] + 1e-12)
        t = min(max(t, 0.0), 1.0)
        for k in range(3):
            O[i, k] = P[j, k] * (1 - t) + P[j + 1, k] * t
    return O


@nb.njit(cache=True)
def step(P, Q, A, B, Q1, L, soft, a, pt, eye, zcp, zcq, both, iters, kb, wq, cap, kl):
    n = len(P)
    m = len(Q)
    hits = 0
    O = P.copy()
    W = Q.copy()
    P00 = P.copy()
    Q00 = Q.copy()
    for it in range(iters):
        O[:] = P
        W[:] = Q
        P[0] = A
        P[n - 1] = B
        lp = length(P)
        lt = L if soft > 0 else max(L, 0.985 * lp)
        d = lt / (n - 1)
        if soft > 0 or lp > L:
            if soft == 0:
                tight(P, (24, 8, 3, 1)[it % 4])
            if kl > 0:
                bend(P, max(1, min(int(1.6 / (lp / (n - 1))), n // 6)), kl)
                pull(P, d, soft)
                pull(P, d, soft)
                pull(P, d, soft)
                pull(P, d, soft)
            pull(P, d, soft)
            bend(P, max(1, int(0.35 / (lp / (n - 1)))), kb)
        Q[m - 1] = Q1
        lq = length(Q)
        tight(Q, (8, 3, 1)[it % 3])
        pull(Q, 0.985 * lq / (m - 1), 0.0)
        bend(Q, max(1, int(0.35 / (lq / (m - 1)))), kb)
        slow(P, O, 0.10 if (soft < 1 or kl > 0) else 0.4)
        slow(Q, W, 0.10)
        if soft < 1:
            slow(P, P00, cap)
        slow(Q, Q00, cap)
        P[0] = A
        P[n - 1] = B
        Q[m - 1] = Q1
        for i in range(1, n - 1):
            P[i, 0], P[i, 1], P[i, 2] = machine(
                P[i, 0], P[i, 1], P[i, 2], a, pt, eye > 0 and i >= n - 1 - max(2, int(0.55 / d)), zcp, False
            )
        for i in range(1, m - 1):
            Q[i, 0], Q[i, 1], Q[i, 2] = machine(Q[i, 0], Q[i, 1], Q[i, 2], a, pt, False, zcq, True)
        if both:
            hits = touch(P, Q, 2 * R + 0.01, wq)
        if it % 20 == 19 and soft < 1:
            Q[:] = even(Q)
            Q00[:] = Q
            cap = 0.03
            if soft > 0 or lp > L:
                P[:] = even(P)
            P00[:] = P
    return hits


def ends(ph):
    e = point(ph) + EYE
    w = float(ease((point(ph) + 1.6 - ZB) / 2.6))
    A = np.array([-0.12 - 0.12 * w, 0.66 - 0.54 * w, ZB])
    v = float(ease((e - 42.7) / 3.2))
    B = np.array([0.24 * v, 0.20 - 0.32 * v, min(e, ZB)])
    up = float(ease((ph - 0.985) / 0.06))
    A += up * np.array([-0.18, 0, ZM + 0.42 - ZB])
    B += up * np.array([0.19, 0.005, ZM + 0.42 - ZB])
    return A, B, e


def run(
    ph0=0.5,
    ph1=1.05,
    dph=0.0005,
    iters=200,
    kb=0.3,
    PH1=0.6125,
    PHM=0.853,
    PHR=0.868,
    PHE=1.045,
    LE=1.62,
    cap=0.03,
    verbose=True,
):
    A, B, e = ends(ph0)
    s = np.linspace(0, 1, N)[:, None]
    P = A + (B - A) * s
    P[:, 1] += 0.05 * np.sin(np.pi * s[:, 0])
    L0 = ZB - e + 0.15
    s = np.linspace(0, 1, M)[:, None]
    C1, C2 = np.array([-0.93, 0.03, ZB - 0.24]), np.array([-0.93, 0.05, ZP - 0.1])
    k1, k2 = int(M * 0.18), int(M * 0.32)
    Q = np.concatenate(
        [
            S0 + (C1 - S0) * np.linspace(0, 1, k1, endpoint=False)[:, None],
            C1 + (C2 - C1) * np.linspace(0, 1, k2 - k1, endpoint=False)[:, None],
            C2 + (EX - C2) * np.linspace(0, 1, M - k2)[:, None],
        ]
    )
    out = []
    Lb = L0
    Lm = None
    lag = None
    for k in range(int(round((ph1 - ph0) / dph)) + 1):
        ph = ph0 + k * dph
        A, B, e = ends(ph)
        a = hook(ph)
        if ph <= PH1:
            Lb = L0 + (point(ph) - point(0.5))
            L, soft = Lb, 1.0
        elif ph < 0.64:
            L, soft = Lb, 0.15
        elif ph < PHM:
            L, soft = 0.0, 0.0
            Lm = length(P)
        else:
            u = min(1.0, max(0.0, (ph - PHR) / (PHE - PHR)))
            u = u * u * (3 - 2 * u)
            L, soft = LE + (Lm + 0.35 - LE) * (1 - u), 0.0 if (ph < 0.90 or ph > 0.985) else 1.0
        if ph > 0.985:
            if lag is None:
                lag = length(P) - L  # carry on from the length it really has
            L += lag * (1 - float(ease((ph - 0.985) / 0.03)))
        zc = 0.80 if e < ZB + 4.5 else 0.46
        h = step(
            P,
            Q,
            A,
            B,
            EX,
            L,
            soft,
            a,
            point(ph),
            1 if e < ZB - 0.3 else 0,
            zc,
            0.95 if ph < 0.9 else 0.42,
            ph > 0.7,
            iters,
            kb,
            0.6,
            cap,
            0.0 if ph < 0.90 else 0.05 * (1 - float(ease((ph - 0.955) / 0.03))),
        )
        out.append((ph, length(P), length(Q), P.copy(), Q.copy()))
        if verbose and k % 50 == 0:
            i = int(np.argmax(np.linalg.norm(P - A, axis=1)))
            print(
                '%.3f hook %.0f  L %.2f (asked %.2f) teal %.2f  far point %s at %.0f deg  max y %.2f  touching %d'
                % (
                    ph,
                    np.degrees(a),
                    length(P),
                    L,
                    length(Q),
                    P[i].round(1),
                    np.degrees(math.atan2(P[i, 0], P[i, 2] - HZ)) % 360,
                    P[:, 1].max(),
                    h,
                )
            )
    return out


FEED = (1.05, 1.20)


def feed(ph):
    return ST * float(ease((ph - FEED[0]) / (FEED[1] - FEED[0])))


def after(ph1=1.05, ph2=1.25, dph=0.0005, iters=200):
    """the lower thread from the new lock to the bobbin case while the cloth moves on by one stitch"""
    E = np.array([0.66, 0.05, ZB - 0.20])
    s = np.linspace(0, 1, M)[:, None]
    Q = E + (EX - E) * s
    P = np.array([[50.0, 50, 50], [51, 50, 50], [52, 50, 50.0]])
    out = []
    for k in range(int(round((ph2 - ph1) / dph)) + 1):
        ph = ph1 + k * dph
        Q[0] = E - [feed(ph), 0, 0]
        step(
            P,
            Q,
            P[0].copy(),
            P[-1].copy(),
            EX,
            99.0,
            0.0,
            hook(ph) - 4 * math.pi,
            60.0,
            0,
            0.42,
            0.42,
            False,
            iters * (5 if k == 0 else 1),
            0.3,
            0.6,
            0.03,
            0.0,
        )
        out.append((ph, length(Q), Q.copy()))
    return out


if __name__ == '__main__':
    t = time.time()
    o = run()
    f = after()
    print(round(time.time() - t, 1), 's')
    np.savez_compressed(
        (HERE + '/lock/two_raw.npz'),
        ph=np.array([q[0] for q in o]),
        L=np.array([q[1] for q in o]),
        P=np.array([q[3] for q in o], np.float32),
        Q=np.array([q[4] for q in o], np.float32),
        ph2=np.array([q[0] for q in f]),
        Q2=np.array([q[2] for q in f], np.float32),
    )
    print(
        'after: teal',
        f[0][1],
        f[-1][1],
        'before next stitch',
        o[0][2],
        ' gap at the end of the feed',
        np.abs(f[-1][2] - o[60][4]).max(),
    )
