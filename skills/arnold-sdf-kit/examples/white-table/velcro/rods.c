// Bending, twisting rods (position based Cosserat rods) for tape loops and nylon hooks, with contact and friction
// between them.
#include <math.h>
#include <stdlib.h>
#include <string.h>
#include <omp.h>
typedef float R;
typedef struct {
    R x, y, z;
} V;
typedef struct {
    R x, y, z, w;
} Q;
static inline V v3(R a, R b, R c) {
    V r = {a, b, c};
    return r;
}
static inline V add(V a, V b) { return v3(a.x + b.x, a.y + b.y, a.z + b.z); }
static inline V sub(V a, V b) { return v3(a.x - b.x, a.y - b.y, a.z - b.z); }
static inline V mul(V a, R s) { return v3(a.x * s, a.y * s, a.z * s); }
static inline R dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static inline Q qm(Q a, Q b) {
    Q r = {a.w * b.x + a.x * b.w + a.y * b.z - a.z * b.y, a.w * b.y - a.x * b.z + a.y * b.w + a.z * b.x,
           a.w * b.z + a.x * b.y - a.y * b.x + a.z * b.w, a.w * b.w - a.x * b.x - a.y * b.y - a.z * b.z};
    return r;
}
static inline Q qc(Q a) {
    Q r = {-a.x, -a.y, -a.z, a.w};
    return r;
}
static inline Q qn(Q a) {
    R l = 1.f / sqrtf(a.x * a.x + a.y * a.y + a.z * a.z + a.w * a.w + 1e-20f);
    Q r = {a.x * l, a.y * l, a.z * l, a.w * l};
    return r;
}
static inline V d3(Q q) {
    return v3(2 * (q.x * q.z + q.w * q.y), 2 * (q.y * q.z - q.w * q.x),
              q.w * q.w - q.x * q.x - q.y * q.y + q.z * q.z);
}
// one sweep over a rod of m points: keep length and direction, then bend and twist towards the resting shape
static void rod(V *p, Q *q, const R *w, const R *wq, const Q *om, const R *l, int m, R ks, R kb, int rev) {
    for (int jj = 0; jj < m - 1; jj++) {
        int i = rev ? m - 2 - jj : jj;
        R li = l[i];
        V g = sub(mul(sub(p[i + 1], p[i]), 1.f / li), d3(q[i]));
        R D = (w[i] + w[i + 1]) / li + 4 * wq[i] * li + 1e-12f;
        g = mul(g, ks / D);
        p[i] = add(p[i], mul(g, w[i]));
        p[i + 1] = sub(p[i + 1], mul(g, w[i + 1]));
        Q e = {-q[i].y, q[i].x, -q[i].w, q[i].z};
        Q gg = {g.x, g.y, g.z, 0};
        Q d = qm(gg, e);
        R s = 2 * wq[i] * li;
        q[i].x += d.x * s;
        q[i].y += d.y * s;
        q[i].z += d.z * s;
        q[i].w += d.w * s;
        q[i] = qn(q[i]);
    }
    for (int jj = 0; jj < m - 2; jj++) {
        int i = rev ? m - 3 - jj : jj;
        Q a = q[i], b = q[i + 1];
        Q o = qm(qc(a), b);
        Q op = {o.x + om[i].x, o.y + om[i].y, o.z + om[i].z, o.w + om[i].w};
        o.x -= om[i].x;
        o.y -= om[i].y;
        o.z -= om[i].z;
        o.w -= om[i].w;
        if (o.x * o.x + o.y * o.y + o.z * o.z + o.w * o.w > op.x * op.x + op.y * op.y + op.z * op.z + op.w * op.w)
            o = op;
        R W = wq[i] + wq[i + 1] + 1e-12f;
        o.x *= kb / W;
        o.y *= kb / W;
        o.z *= kb / W;
        o.w = 0;
        Q da = qm(b, o), db = qm(a, o);
        q[i].x += wq[i] * da.x;
        q[i].y += wq[i] * da.y;
        q[i].z += wq[i] * da.z;
        q[i].w += wq[i] * da.w;
        q[i + 1].x -= wq[i + 1] * db.x;
        q[i + 1].y -= wq[i + 1] * db.y;
        q[i + 1].z -= wq[i + 1] * db.z;
        q[i + 1].w -= wq[i + 1] * db.w;
        q[i] = qn(q[i]);
        q[i + 1] = qn(q[i + 1]);
    }
}
void om_from(const Q *q, Q *om, int m) {
    for (int i = 0; i < m - 2; i++) {
        om[i] = qm(qc(q[i]), q[i + 1]);
    }
}
// tape: where a point fixed in the upper tape is. Lies flat ahead of the peel, then follows an arc, then goes
// straight up
static V tape(R u, R y, R H, R xf, R Rb, R amax) {
    R D = xf - u;
    if (D <= 0)
        return v3(u, y, H);
    R a = D / Rb;
    if (a > amax)
        a = amax;
    R s = D - Rb * a;
    return v3(xf - Rb * sinf(a) - s * cosf(a), y, H + Rb * (1 - cosf(a)) + s * sinf(a));
}
/* nf loops of m points; nh hooks of mh points. An: anchor (u,y) of both ends. prm: H0,xf0,H1,xf1 over this call; */
void run(V *X, V *Vf, Q *Qf, const Q *Of, const R *Lf, int nf, int m, const R *An, V *Xh, V *Vh, Q *Qh, const Q *Oh,
         const R *Lh, int nh, int mh, R rf, R rh, R kbf, R kbh, int ith, R mu, R wh, R damp, R damph, R H0, R xf0,
         R H1, R xf1, R Rb, R amax, int nsub, R grav, R *pull, const R *St, int ns) {
    R w[256], wq[256], whh[128], wqh[128];
    for (int i = 0; i < m; i++) {
        w[i] = 1;
        wq[i] = 60.f;
    }
    w[0] = w[1] = 0;
    w[m - 1] = w[m - 2] = 0;
    wq[0] = 0;
    wq[m - 2] = 0;
    for (int i = 0; i < mh; i++) {
        whh[i] = wh;
        wqh[i] = wh * 60.f;
    }
    whh[0] = whh[1] = 0;
    wqh[0] = 0;
    V *P = malloc(sizeof(V) * nf * m), *Ph = malloc(sizeof(V) * nh * mh);
    int nt = omp_get_max_threads();
    V *Dh = malloc(sizeof(V) * nh * mh * nt);
    R *Ch = malloc(sizeof(R) * nh * mh * nt);
    R lo = rf + rh;
    for (int st = 0; st < nsub; st++) {
        R t = (st + 1.f) / nsub, H = H0 + (H1 - H0) * t, xf = xf0 + (xf1 - xf0) * t;
        // hooks move by their own momentum, then resist
        for (int k = 0; k < nh * mh; k++)
            Ph[k] = add(Xh[k], Vh[k]);
        for (int h = 0; h < nh; h++) {
            Ph[h * mh] = Xh[h * mh];
            Ph[h * mh + 1] = Xh[h * mh + 1];
            for (int it = 0; it < ith; it++)
                rod(Ph + h * mh, Qh + h * (mh - 1), whh, wqh, Oh + h * (mh - 2), Lh, mh, 1.f, kbh, it & 1);
        }
        memset(Dh, 0, sizeof(V) * nh * mh * nt);
        memset(Ch, 0, sizeof(R) * nh * mh * nt);
#pragma omp parallel for schedule(dynamic, 8)
        for (int f = 0; f < nf; f++) {
            V *x = X + f * m, *v = Vf + f * m, *p = P + f * m;
            int th = omp_get_thread_num();
            V *dh = Dh + th * nh * mh;
            R *ch = Ch + th * nh * mh;
            for (int i = 0; i < m; i++) {
                p[i] = add(x[i], v[i]);
                p[i].z += grav;
            }
            const R *a = An + f * 6;
            V e0 = tape(a[0], a[1], H, xf, Rb, amax), e1 = tape(a[2], a[3], H, xf, Rb, amax),
              n0 = tape(a[0] + .01f, a[1], H, xf, Rb, amax),
              n1 = tape(a[2] + .01f, a[3], H, xf, Rb, amax); // each end leaves the tape square to it
            V t0 = mul(sub(n0, e0), 100.f), t1 = mul(sub(n1, e1), 100.f);
            V d0 = v3(t0.z, 0, -t0.x), d1 = v3(t1.z, 0, -t1.x);
            p[0] = e0;
            p[1] = add(e0, mul(d0, Lf[f]));
            p[m - 1] = e1;
            p[m - 2] = add(e1, mul(d1, Lf[f]));
            R lf[256];
            for (int i = 0; i < m - 1; i++)
                lf[i] = Lf[f];
            // direction of the clamped ends
            {
                Q *q = Qf + f * (m - 1);
                for (int s = 0; s < 2; s++) {
                    V d = s ? mul(d1, -1.f) : d0;
                    int i = s ? m - 2 : 0;
                    V c = d3(q[i]);
                    V ax = v3(c.y * d.z - c.z * d.y, c.z * d.x - c.x * d.z, c.x * d.y - c.y * d.x);
                    Q r = {ax.x, ax.y, ax.z, 1 + dot(c, d)};
                    if (r.w < 1e-4f)
                        r.w = 1e-4f;
                    q[i] = qn(qm(qn(r), q[i]));
                }
            }
            for (int it = 0; it < 3; it++)
                rod(p, Qf + f * (m - 1), w, wq, Of + f * (m - 2), lf, m, 1.f, kbf, (st + it) & 1);
            // against the hooks
            for (int h = 0; h < nh; h++) {
                V *b = Ph + h * mh;
                V bx0 = b[0], bx1 = b[0];
                for (int k = 1; k < mh; k++) {
                    bx0.x = fminf(bx0.x, b[k].x);
                    bx1.x = fmaxf(bx1.x, b[k].x);
                    bx0.y = fminf(bx0.y, b[k].y);
                    bx1.y = fmaxf(bx1.y, b[k].y);
                    bx1.z = fmaxf(bx1.z, b[k].z);
                }
                for (int i = 1; i < m - 2; i++) {
                    V A = p[i], B = p[i + 1];
                    if (fminf(A.z, B.z) > bx1.z + lo || fmaxf(A.x, B.x) < bx0.x - lo ||
                        fminf(A.x, B.x) > bx1.x + lo || fmaxf(A.y, B.y) < bx0.y - lo || fminf(A.y, B.y) > bx1.y + lo)
                        continue;
                    for (int k = 0; k < mh - 1; k++) {
                        V C = b[k], D = b[k + 1];
                        if (fminf(A.z, B.z) > fmaxf(C.z, D.z) + lo || fmaxf(A.z, B.z) < fminf(C.z, D.z) - lo ||
                            fmaxf(A.x, B.x) < fminf(C.x, D.x) - lo || fminf(A.x, B.x) > fmaxf(C.x, D.x) + lo)
                            continue;
                        V u = sub(B, A), v2 = sub(D, C), ww = sub(A, C);
                        R aa = dot(u, u) + 1e-12f, bb = dot(u, v2), cc = dot(v2, v2) + 1e-12f, dd = dot(u, ww),
                          ee = dot(v2, ww), de = aa * cc - bb * bb, s, tt;
                        s = de > 1e-8f * aa * cc ? (bb * ee - cc * dd) / de : 0.f;
                        s = s < 0 ? 0 : s > 1 ? 1 : s;
                        tt = (bb * s + ee) / cc;
                        tt = tt < 0 ? 0 : tt > 1 ? 1 : tt;
                        s = (bb * tt - dd) / aa;
                        s = s < 0 ? 0 : s > 1 ? 1 : s;
                        V n = sub(add(A, mul(u, s)), add(C, mul(v2, tt)));
                        R d = sqrtf(dot(n, n)) + 1e-9f;
                        R rr = rf + rh * (k >= mh - 3 ? (k == mh - 2 ? .62f : .86f) : 1.f);
                        if (d >= rr)
                            continue;
                        n = mul(n, 1.f / d);
                        R wa = (1 - s) * (1 - s) + s * s, wb = wh * ((1 - tt) * (1 - tt) + tt * tt) * (k > 0);
                        R c = (rr - d) / (wa + wb + 1e-9f);
                        A = add(A, mul(n, c * (1 - s)));
                        B = add(B, mul(n, c * s));
                        int kk = h * mh + k;
                        dh[kk] = sub(dh[kk], mul(n, c * wh * (1 - tt) * (k > 1)));
                        dh[kk + 1] = sub(dh[kk + 1], mul(n, c * wh * tt * (k > 0)));
                        ch[kk] += 1;
                        ch[kk + 1] += 1;
                        // friction: hold back sliding, up to a share of the push
                        V ra = sub(add(mul(A, 1 - s), mul(B, s)), add(mul(x[i], 1 - s), mul(x[i + 1], s))),
                          rb = sub(add(mul(C, 1 - tt), mul(D, tt)), add(mul(Xh[kk], 1 - tt), mul(Xh[kk + 1], tt)));
                        V sl = sub(ra, rb);
                        sl = sub(sl, mul(n, dot(sl, n)));
                        R q = sqrtf(dot(sl, sl)) + 1e-9f, lim = mu * (rr - d);
                        R g = q < lim ? 1.f : lim / q;
                        sl = mul(sl, g / (wa + 1e-9f));
                        A = sub(A, mul(sl, 1 - s));
                        B = sub(B, mul(sl, s));
                        p[i] = A;
                        p[i + 1] = B;
                    }
                }
            }
            // the short cut-off stubs
            for (int i = 2; i < m - 2; i++)
                if (p[i].z < .75f)
                    for (int k = 0; k < ns; k++) {
                        R dx = p[i].x - St[3 * k], dy = p[i].y - St[3 * k + 1], dz = p[i].z - St[3 * k + 2];
                        if (dz < 0)
                            dz = 0;
                        R d2 = dx * dx + dy * dy + dz * dz;
                        if (d2 < lo * lo && d2 > 1e-10f) {
                            R d = sqrtf(d2), c = (lo - d) / d;
                            p[i].x += dx * c;
                            p[i].y += dy * c;
                            p[i].z += dz * c;
                            p[i].x = x[i].x + (p[i].x - x[i].x) * .8f;
                            p[i].y = x[i].y + (p[i].y - x[i].y) * .8f;
                        }
                    }
            // the two tapes
            for (int i = 2; i < m - 2; i++) {
                if (p[i].z < rf) {
                    p[i].z = rf;
                    p[i].x = x[i].x + (p[i].x - x[i].x) * .6f;
                    p[i].y = x[i].y + (p[i].y - x[i].y) * .6f;
                }
                V c = tape(p[i].x, p[i].y, H, xf, Rb, amax);
                if (p[i].x > xf && p[i].z > H - rf)
                    p[i].z = H - rf;
                else if (p[i].x <= xf) {
                    R D = xf - p[i].x;
                    R zt = H + (D < Rb * sinf(amax) ? Rb - sqrtf(fmaxf(Rb * Rb - D * D, 0))
                                                    : Rb * (1 - cosf(amax)) + (D - Rb * sinf(amax)) * tanf(amax));
                    if (p[i].z > zt - rf)
                        p[i].z = zt - rf;
                }
                (void)c;
            }
            R vm = .03f;
            for (int i = 0; i < m; i++) {
                V d = mul(sub(p[i], x[i]), damp);
                R l = sqrtf(dot(d, d));
                if (l > vm)
                    d = mul(d, vm / l);
                v[i] = d;
                x[i] = p[i];
            }
        }
        for (int k = 0; k < nh * mh; k++) {
            V s = v3(0, 0, 0);
            R c = 0;
            for (int t2 = 0; t2 < nt; t2++) {
                s = add(s, Dh[t2 * nh * mh + k]);
                c += Ch[t2 * nh * mh + k];
            }
            if (pull)
                pull[k / mh] += sqrtf(dot(s, s)) / nsub;
            R l = sqrtf(dot(s, s));
            if (l > .02f)
                s = mul(s, .02f / l);
            Ph[k] = add(Ph[k], s);
        }
        for (int k = 0; k < nh * mh; k++) {
            Vh[k] = mul(sub(Ph[k], Xh[k]), damph);
            Xh[k] = Ph[k];
        }
    }
    free(P);
    free(Ph);
    free(Dh);
    free(Ch);
}
