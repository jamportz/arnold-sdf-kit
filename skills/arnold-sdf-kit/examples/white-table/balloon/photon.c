// Light from one lamp, bent through the water and gathered on the table. The water is the distance field the
// simulation left; everything else in the picture is Arnold's.
#include <math.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <omp.h>
typedef float R;
static inline float rnd(uint64_t *s) {
    *s ^= *s << 13;
    *s ^= *s >> 7;
    *s ^= *s << 17;
    return (float)((*s >> 40) * (1.0 / 16777216.0));
}
typedef struct {
    const R *a;
    int nx, ny, nz;
    R h, ox, oy, oz;
} F;
static inline R at(const F *f, R x, R y, R z) {
    x = (x - f->ox) / f->h - .5f;
    y = (y - f->oy) / f->h - .5f;
    z = (z - f->oz) / f->h - .5f;
    int i = (int)floorf(x), j = (int)floorf(y), k = (int)floorf(z);
    if (i < 0 || j < 0 || i >= f->nx - 1 || j >= f->ny - 1 || k >= f->nz - 1)
        return 1.8f;
    R u = x - i, v = y - j, w = z - k;
    if (k < 0) {
        k = 0;
        w = 0;
    }
    const R *p = f->a + ((long)k * f->ny + j) * f->nx + i;
    long X = f->nx, Z = (long)f->nx * f->ny;
    return (1 - w) * ((1 - v) * ((1 - u) * p[0] + u * p[1]) + v * ((1 - u) * p[X] + u * p[X + 1])) +
           w * ((1 - v) * ((1 - u) * p[Z] + u * p[Z + 1]) + v * ((1 - u) * p[Z + X] + u * p[Z + X + 1]));
}
static inline void grad(const F *f, const R *p, R *n) {
    R e = .55f * f->h;
    for (int d = 0; d < 3; d++) {
        R a[3] = {p[0], p[1], p[2]}, b[3] = {p[0], p[1], p[2]};
        a[d] += e;
        b[d] -= e;
        n[d] = at(f, a[0], a[1], a[2]) - at(f, b[0], b[1], b[2]);
    }
    R l = 1 / sqrtf(n[0] * n[0] + n[1] * n[1] + n[2] * n[2] + 1e-12f);
    n[0] *= l;
    n[1] *= l;
    n[2] *= l;
}
/* lamp: corner frame c + u*s + v*t (s,t in -1..1). aims at the box of the water. out: light landing on the table per
 * area, relative to what the bare table would get at its middle */
void photons(const R *a, int nx, int ny, int nz, R h, R ox, R oy, R oz, const R *c, const R *u, const R *v, long n,
             R *out, int m, R x0, R y0, R cell, R top, R rad, uint64_t seed, R ior, const R *cen, const R *dir,
             R bare, const R *far_, int fx, int fy,
             int fz) {  // far_: how far it is safe to jump from each block of four cells
    const R fb = 4 * h; // what is still behind rubber (further than `bare` round from the pin) goes to a second map:
                        // that light comes out red
    F f = {a, nx, ny, nz, h, ox, oy, oz};
    int nt = omp_get_max_threads();
    R *S = calloc((size_t)m * m * nt * 2, 4);
    const R CH[3] = {ior - .0030f, ior, ior + .0040f};
    (void)CH;
#pragma omp parallel
    {
        uint64_t s = seed * 7919 + omp_get_thread_num() * 104729 + 88172645463325252ull;
        for (int i = 0; i < 9; i++)
            rnd(&s);
        R *o = S + (size_t)omp_get_thread_num() * m * m * 2;
#pragma omp for schedule(dynamic, 4096)
        for (long q = 0; q < n; q++) {
            R ls = 2 * rnd(&s) - 1, lt = 2 * rnd(&s) - 1;
            R p[3], d[3], t[3] = {0, 0, 0};
            for (int i = 0; i < 3; i++)
                p[i] = c[i] + u[i] * ls + v[i] * lt;
            // aim: a disc facing the lamp round the middle of the water
            t[2] = top * .5f;
            R w[3] = {t[0] - p[0], t[1] - p[1], t[2] - p[2]};
            R L = sqrtf(w[0] * w[0] + w[1] * w[1] + w[2] * w[2]);
            for (int i = 0; i < 3; i++)
                w[i] /= L;
            R e1[3] = {-w[1], w[0], 0};
            R el = sqrtf(e1[0] * e1[0] + e1[1] * e1[1]) + 1e-9f;
            e1[0] /= el;
            e1[1] /= el;
            R e2[3] = {w[1] * e1[2] - w[2] * e1[1], w[2] * e1[0] - w[0] * e1[2], w[0] * e1[1] - w[1] * e1[0]};
            R r = rad * sqrtf(rnd(&s)), ph = 6.2831853f * rnd(&s);
            R g[3];
            for (int i = 0; i < 3; i++)
                g[i] = t[i] + r * (cosf(ph) * e1[i] + sinf(ph) * e2[i]);
            R D = 0;
            for (int i = 0; i < 3; i++) {
                d[i] = g[i] - p[i];
                D += d[i] * d[i];
            }
            D = sqrtf(D);
            for (int i = 0; i < 3; i++)
                d[i] /= D;
            R W = 1; // equal light through every bit of the disc, near enough for a lamp this far off
            // jump to just above the water
            if (d[2] >= 0)
                continue;
            R t0 = 0, t1 = 1e9f;
            const R bl[3] = {ox, oy, 0}, bh[3] = {ox + nx * h, oy + ny * h, oz + nz * h};
            for (int i = 0; i < 3; i++) {
                R iv = 1 / (fabsf(d[i]) < 1e-9f ? 1e-9f : d[i]), a0 = (bl[i] - p[i]) * iv, b0 = (bh[i] - p[i]) * iv;
                if (a0 > b0) {
                    R q0 = a0;
                    a0 = b0;
                    b0 = q0;
                }
                if (a0 > t0)
                    t0 = a0;
                if (b0 < t1)
                    t1 = b0;
            }
            if (t1 <= t0)
                continue;
            for (int i = 0; i < 3; i++)
                p[i] += d[i] * (t0 + .01f * h);
            int in = at(&f, p[0], p[1], p[2]) < 0, hit = 0, b = 0, red = 0;
            for (int it = 0; it < 900; it++) {
                if (it && !in &&
                    (p[0] < ox || p[1] < oy || p[0] > ox + nx * h || p[1] > oy + ny * h || p[2] > oz + nz * h)) {
                    if (d[2] < 0 && hit) {
                        R kk = -p[2] / d[2];
                        p[0] += d[0] * kk;
                        p[1] += d[1] * kk;
                        int i = (int)((p[0] - x0) / cell), j = (int)((p[1] - y0) / cell);
                        if (i >= 0 && j >= 0 && i < m && j < m)
                            o[((size_t)j * m + i) * 2 + red] += W;
                    }
                    break;
                }
                R v0 = at(&f, p[0], p[1], p[2]);
                R st = fabsf(v0) * h * .92f;
                if (st < .38f * h)
                    st = .38f * h;
                if (st > 1.2f * h)
                    st = 1.2f * h;
                {
                    int a0 = (int)floorf((p[0] - ox) / fb), b0 = (int)floorf((p[1] - oy) / fb),
                        c0 = (int)floorf((p[2] - oz) / fb);
                    if (a0 >= 0 && b0 >= 0 && c0 >= 0 && a0 < fx && b0 < fy && c0 < fz) {
                        R q0 = far_[((long)c0 * fy + b0) * fx + a0];
                        if (q0 > st)
                            st = q0;
                    }
                }
                R z1 = p[2] + d[2] * st;
                if (z1 <= 0) {
                    R kk = -p[2] / d[2];
                    p[0] += d[0] * kk;
                    p[1] += d[1] * kk;
                    if (hit) {
                        int i = (int)((p[0] - x0) / cell), j = (int)((p[1] - y0) / cell);
                        if (i >= 0 && j >= 0 && i < m && j < m)
                            o[((size_t)j * m + i) * 2 + red] += W;
                    }
                    break;
                }
                R n1[3] = {p[0] + d[0] * st, p[1] + d[1] * st, z1};
                R v1 = at(&f, n1[0], n1[1], n1[2]);
                if ((v1 < 0) != in) {
                    R lo = 0, hi = st, vl = v0, vh = v1;
                    for (int g2 = 0; g2 < 3; g2++) {
                        R md = lo + (hi - lo) * (fabsf(vl) + .02f) / (fabsf(vl) + fabsf(vh) + .04f);
                        R vm = at(&f, p[0] + d[0] * md, p[1] + d[1] * md, p[2] + d[2] * md);
                        if ((vm < 0) != in) {
                            hi = md;
                            vh = vm;
                        } else {
                            lo = md;
                            vl = vm;
                        }
                    }
                    for (int i = 0; i < 3; i++)
                        p[i] += d[i] * hi;
                    R N[3];
                    grad(&f, p, N);
                    R cs = -(d[0] * N[0] + d[1] * N[1] + d[2] * N[2]);
                    R sg = 1;
                    if (cs < 0) {
                        sg = -1;
                        cs = -cs;
                    }
                    R eta = in ? ior : 1 / ior;
                    R k2 = 1 - eta * eta * (1 - cs * cs);
                    hit = 1;
                    {
                        R q3[3] = {p[0] - cen[0], p[1] - cen[1], p[2] - cen[2]};
                        R l3 = sqrtf(q3[0] * q3[0] + q3[1] * q3[1] + q3[2] * q3[2]) + 1e-9f;
                        if ((q3[0] * dir[0] + q3[1] * dir[1] + q3[2] * dir[2]) / l3 < bare)
                            red = 1;
                    }
                    R F0;
                    if (k2 <= 0)
                        F0 = 1;
                    else {
                        R ct = sqrtf(k2), n1_ = in ? ior : 1, n2_ = in ? 1 : ior;
                        R rs = (n1_ * cs - n2_ * ct) / (n1_ * cs + n2_ * ct),
                          rp = (n1_ * ct - n2_ * cs) / (n1_ * ct + n2_ * cs);
                        F0 = .5f * (rs * rs + rp * rp);
                    }
                    if (rnd(&s) < F0) {
                        for (int i = 0; i < 3; i++)
                            d[i] += 2 * cs * sg * N[i];
                    } else {
                        R ct = sqrtf(k2);
                        for (int i = 0; i < 3; i++)
                            d[i] = eta * d[i] + (eta * cs - ct) * sg * N[i];
                        in = !in;
                    }
                    for (int i = 0; i < 3; i++)
                        p[i] += d[i] * .12f * h;
                    if (++b > 6)
                        break;
                } else {
                    p[0] = n1[0];
                    p[1] = n1[1];
                    p[2] = n1[2];
                    if (!in && (p[2] > top + 30 || fabsf(p[0]) > 400 || fabsf(p[1]) > 400))
                        break;
                }
            }
        }
    }
    R sc = 3.14159265f * rad * rad /
           (n * cell * cell); // photons per disc area -> relative to straight light on a surface facing the lamp
#pragma omp parallel for
    for (int i = 0; i < m * m * 2; i++) {
        R q = 0;
        for (int t = 0; t < nt; t++)
            q += S[(size_t)t * m * m * 2 + i];
        out[i] = q * sc;
    }
    free(S);
}
