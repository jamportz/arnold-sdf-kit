// Melting ice: heat diffuses through still air to the ice (Laplace), the surface retreats at a speed set by the heat
// reaching it (Stefan condition). Lengths in mm. Writes the signed distance field at equal steps of time.
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
#include <stdint.h>
#include <omp.h>
#define N3 ((size_t)nx * ny * nz)
static int nx, ny, nz;
static float h;
static float *p, *q, *T, *F, *tmp, *key;
#define I(i, j, k) ((size_t)(k) * nx * ny + (size_t)(j) * nx + (i))
static inline float X(int i) { return (i + .5f) * h - nx * h * .5f; }
static inline float Y(int j) { return (j + .5f) * h - ny * h * .5f; }
static inline float Zc(int k) { return (k + .5f) * h; }
static float hs(int x, int y, int z) {
    uint32_t n = x * 374761393u + y * 668265263u + z * 2147483647u;
    n = (n ^ (n >> 13)) * 1274126177u;
    return ((n ^ (n >> 16)) & 0xffffff) / 16777215.f * 2 - 1;
}
static float vn(float x, float y, float z) {
    int a = floorf(x), b = floorf(y), c = floorf(z);
    float u = x - a, v = y - b, w = z - c;
    u = u * u * (3 - 2 * u);
    v = v * v * (3 - 2 * v);
    w = w * w * (3 - 2 * w);
    float r = 0;
    for (int i = 0; i < 8; i++) {
        int X_ = i & 1, Y_ = i >> 1 & 1, Z_ = i >> 2;
        r += hs(a + X_, b + Y_, c + Z_) * (X_ ? u : 1 - u) * (Y_ ? v : 1 - v) * (Z_ ? w : 1 - w);
    }
    return r;
}
static float smax(float a, float b, float k) {
    float m = fmaxf(k - fabsf(a - b), 0) / k;
    return fmaxf(a, b) + m * m * k * .25f;
}
static float cube(float x, float y, float z, float L) { // tray cube: slight draft, domed top
    float d = (z - L * .5f) * .045f;
    float ax = fabsf(x) - (L * .5f + d), ay = fabsf(y) - (L * .5f + d);
    float top = z - (L + 1.3f * (1 - (x * x + y * y) / (L * L * .5f)));
    float bot = -z - 1.f;
    float r = 3.2f;
    float s = smax(ax, ay, r * 1.6f);
    s = smax(s, top, r * 1.5f);
    s = smax(s, bot, r * .6f);
    return s + .16f * vn(x * .16f + 3, y * .16f, z * .16f) + .05f * vn(x * .5f, y * .5f + 9, z * .5f);
}
static void reinit(int it) { // keep it a distance field near the surface
    float dt = .4f * h;
    memcpy(q, p, N3 * 4);
    for (int s = 0; s < it; s++) {
#pragma omp parallel for schedule(static)
        for (int k = 0; k < nz; k++)
            for (int j = 1; j < ny - 1; j++)
                for (int i = 1; i < nx - 1; i++) {
                    size_t c = I(i, j, k);
                    float v = p[c];
                    float a = (v - p[c - 1]) / h, b = (p[c + 1] - v) / h, cc = (v - p[c - nx]) / h,
                          d = (p[c + nx] - v) / h, e = k ? (v - p[c - (size_t)nx * ny]) / h : 0,
                          f = k < nz - 1 ? (p[c + (size_t)nx * ny] - v) / h : 0;
                    if (!k)
                        e = f;
                    if (k == nz - 1)
                        f = e;
                    float g;
                    float s0 = q[c] / sqrtf(q[c] * q[c] + h * h);
                    if (s0 > 0)
                        g = sqrtf(fmaxf(fmaxf(a, 0) * fmaxf(a, 0), fminf(b, 0) * fminf(b, 0)) +
                                  fmaxf(fmaxf(cc, 0) * fmaxf(cc, 0), fminf(d, 0) * fminf(d, 0)) +
                                  fmaxf(fmaxf(e, 0) * fmaxf(e, 0), fminf(f, 0) * fminf(f, 0)));
                    else
                        g = sqrtf(fmaxf(fminf(a, 0) * fminf(a, 0), fmaxf(b, 0) * fmaxf(b, 0)) +
                                  fmaxf(fminf(cc, 0) * fminf(cc, 0), fmaxf(d, 0) * fmaxf(d, 0)) +
                                  fmaxf(fminf(e, 0) * fminf(e, 0), fmaxf(f, 0) * fmaxf(f, 0)));
                    {
                        float w = v - dt * s0 * (g - 1);
                        tmp[c] = w > 8 * h ? 8 * h : w < -8 * h ? -8 * h : w;
                    }
                }
#pragma omp parallel for schedule(static)
        for (int k = 0; k < nz; k++)
            for (int j = 1; j < ny - 1; j++)
                memcpy(p + I(1, j, k), tmp + I(1, j, k), (nx - 2) * 4);
    }
}
static float gh(float t, float a,
                float b) { // value behind the ice surface so that the surface itself sits at zero degrees
    float th = a / (a - b);
    if (th < .15f)
        th = .15f;
    return t * (1 - 1 / th);
}
static double solve(int sweeps) {
    float w = 1.86f;
    double rs = 0;
    for (int s = 0; s < sweeps; s++)
        for (int col = 0; col < 2; col++) {
            double r2 = 0;
#pragma omp parallel for schedule(static) reduction(+ : r2)
            for (int k = 0; k < nz - 1; k++)
                for (int j = 1; j < ny - 1; j++)
                    for (int i = 1 + ((1 + j + k + col) & 1); i < nx - 1; i += 2) {
                        size_t c = I(i, j, k);
                        float a = p[c];
                        if (a <= 0) {
                            T[c] = 0;
                            continue;
                        }
                        float t = T[c], S = 0, D = 6;
                        size_t m[6] = {
                            c - 1, c + 1, c - nx, c + nx, k ? c - (size_t)nx * ny : c, c + (size_t)nx * ny};
                        for (int n = 0; n < 6; n++) {
                            if (n == 4 && !k) {
                                D -= .9f;
                                S += .1f * .0f;
                                D -= .1f;
                                continue;
                            }
                            float b = p[m[n]];
                            if (b > 0)
                                S += T[m[n]];
                            else {
                                float th = a / (a - b);
                                if (th < .15f)
                                    th = .15f;
                                D += 1 / th - 1;
                            }
                        }
                        float nt = S / D;
                        r2 += (nt - t) * (nt - t);
                        T[c] = t + (s < 2 ? 1.f : w) * (nt - t);
                    }
            rs = r2;
        }
    return sqrt(rs / N3);
}
int main(int ac, char **av) {
    float L = 32;
    h = atof(av[1]);
    int frames = atoi(av[2]);
    const char *out = av[3];
    double tend = atof(av[4]);
    float sink = atof(av[5]);
    float FOOT = ac > 6 ? atof(av[6]) : 1.12f, WL = ac > 7 ? atof(av[7]) : 2.2f;
    float W = 60, H = 46;
    nx = ny = (int)(W / h / 2) * 2;
    nz = (int)(H / h);
    p = malloc(N3 * 4);
    q = malloc(N3 * 4);
    T = malloc(N3 * 4);
    F = malloc(N3 * 4);
    tmp = malloc(N3 * 4);
    omp_set_num_threads(omp_get_num_procs());
#pragma omp parallel for
    for (int k = 0; k < nz; k++)
        for (int j = 0; j < ny; j++)
            for (int i = 0; i < nx; i++) {
                size_t c = I(i, j, k);
                p[c] = cube(X(i), Y(j), Zc(k), L);
                float e = fmaxf(fabsf(X(i)), fmaxf(fabsf(Y(j)), Zc(k))) / (W * .5f);
                T[c] = p[c] > 0 ? fminf(1, p[c] / 14.f) : 0;
                tmp[c] = p[c];
                if (i == 0 || j == 0 || i == nx - 1 || j == ny - 1 || k == nz - 1)
                    T[c] = 1;
            }
    reinit(40);
#pragma omp parallel for
    for (size_t c = 0; c < N3; c++) {
        if (p[c] > 8 * h)
            p[c] = 8 * h;
        if (p[c] < -8 * h)
            p[c] = -8 * h;
    }
    solve(400);
    double t = 0;
    int nf = 0;
    double V0 = 0;
    float s = 0;
    FILE *log = fopen(out, "w");
    char fn[256];
    int step = 0;
    double sv = 0;
    while (1) {
        double V = 0, A = 0;
#pragma omp parallel for reduction(+ : V)
        for (size_t c = 0; c < N3; c++) {
            float x = .5f - p[c] / h;
            V += x < 0 ? 0 : x > 1 ? 1 : x;
        }
        V *= h * h * h;
        if (!step)
            V0 = V;
        while (nf < frames && t >= tend * nf / (frames - 1) - 1e-9) {
            snprintf(fn, 256, "%s_%04d.f16", out, nf);
            FILE *f = fopen(fn, "wb");
            int hd[4] = {nx, ny, nz, nf};
            fwrite(hd, 16, 1, f);
            fwrite(&h, 4, 1, f);
            fwrite(&s, 4, 1, f);
            int16_t *b = malloc(N3 * 2);
#pragma omp parallel for
            for (size_t c = 0; c < N3; c++) {
                float v = p[c] / (6 * h) * 32000;
                b[c] = v > 32000 ? 32000 : v < -32000 ? -32000 : v;
            }
            fwrite(b, 2, N3, f);
            free(b);
            fclose(f);
            fprintf(log, "%d %g %g %g\n", nf, t, V / V0, s);
            fflush(log);
            nf++;
        }
        if (nf >= frames || V < V0 * .004)
            break;
        float r = solve(
            step ? 26 : 60); // heat reaching the surface, taken in the first cells of air and carried across the band
#pragma omp parallel for
        for (int k = 0; k < nz; k++)
            for (int j = 1; j < ny - 1; j++)
                for (int i = 1; i < nx - 1; i++) {
                    size_t c = I(i, j, k);
                    float a = p[c];
                    F[c] = (a > .6f * h && a < 1.9f * h) ? T[c] / a : -1;
                }
        for (int it = 0; it < 7; it++) {
#pragma omp parallel for
            for (int k = 0; k < nz; k++)
                for (int j = 1; j < ny - 1; j++)
                    for (int i = 1; i < nx - 1; i++) {
                        size_t c = I(i, j, k);
                        if (F[c] >= 0 || fabsf(p[c]) > 5 * h) {
                            tmp[c] = F[c];
                            continue;
                        }
                        float S = 0;
                        int n = 0;
                        size_t m[6] = {c - 1,
                                       c + 1,
                                       c - nx,
                                       c + nx,
                                       k ? c - (size_t)nx * ny : c + (size_t)nx * ny,
                                       k < nz - 1 ? c + (size_t)nx * ny : c - (size_t)nx * ny};
                        for (int g = 0; g < 6; g++)
                            if (F[m[g]] >= 0) {
                                S += F[m[g]];
                                n++;
                            }
                        tmp[c] = n ? S / n : -1;
                    }
            memcpy(F, tmp, N3 * 4);
        }
        for (int it = 0; it < 3; it++) {
#pragma omp parallel for
            for (int k = 0; k < nz; k++)
                for (int j = 1; j < ny - 1; j++)
                    for (int i = 1; i < nx - 1; i++) {
                        size_t c = I(i, j, k);
                        if (F[c] < 0) {
                            tmp[c] = F[c];
                            continue;
                        }
                        float S = 2 * F[c];
                        int n = 2;
                        size_t m[6] = {c - 1,
                                       c + 1,
                                       c - nx,
                                       c + nx,
                                       k ? c - (size_t)nx * ny : c,
                                       k < nz - 1 ? c + (size_t)nx * ny : c};
                        for (int g = 0; g < 6; g++)
                            if (F[m[g]] >= 0) {
                                S += F[m[g]];
                                n++;
                            }
                        tmp[c] = S / n;
                    }
            memcpy(F, tmp, N3 * 4);
        }
        float vm = 0;
#pragma omp parallel for reduction(max : vm)
        for (int k = 0; k < nz; k++)
            for (int j = 0; j < ny; j++)
                for (int i = 0; i < nx; i++) {
                    size_t c = I(i, j, k);
                    if (F[c] < 0) {
                        F[c] = 0;
                        continue;
                    }
                    float z = Zc(k) - s;
                    float f = F[c] *
                              (1 + .10f * vn(X(i) * .11f, Y(j) * .11f + 5, z * .11f) +
                               .05f * vn(X(i) * .33f + 7, Y(j) * .33f, z * .33f)) *
                              (1 + (FOOT - 1) * (z < WL          ? 1.f
                                                 : z < WL + 1.2f ? 1 - (z - WL) / 1.2f
                                                                 : 0.f));
                    F[c] = f;
                    if (fabsf(p[c]) < h && f > vm)
                        vm = f;
                }
        double dt = .45 * h / vm;
        if (t + dt > tend * nf / (frames - 1))
            dt = tend * nf / (frames - 1) - t + 1e-6;
#pragma omp parallel for
        for (int k = 0; k < nz; k++)
            for (int j = 1; j < ny - 1; j++)
                for (int i = 1; i < nx - 1; i++) {
                    size_t c = I(i, j, k);
                    tmp[c] = p[c];
                    if (F[c] <= 0)
                        continue;
                    size_t zz = (size_t)nx * ny;
                    float v = p[c], a = (v - p[c - 1]) / h, b = (p[c + 1] - v) / h, cc = (v - p[c - nx]) / h,
                          d = (p[c + nx] - v) / h, e = k ? (v - p[c - zz]) / h : 0,
                          f = k < nz - 1 ? (p[c + zz] - v) / h : 0;
                    if (!k)
                        e = 0;
                    float g =
                        sqrtf(fminf(a, 0) * fminf(a, 0) + fmaxf(b, 0) * fmaxf(b, 0) + fminf(cc, 0) * fminf(cc, 0) +
                              fmaxf(d, 0) * fmaxf(d, 0) + fminf(e, 0) * fminf(e, 0) + fmaxf(f, 0) * fmaxf(f, 0));
                    float lap = (p[c - 1] + p[c + 1] + p[c - nx] + p[c + nx] + (k ? p[c - zz] : v) +
                                 (k < nz - 1 ? p[c + zz] : v) - 6 * v) /
                                (h * h);
                    if (lap > 1.f)
                        lap = 1.f;
                    if (lap < -1.f)
                        lap = -1.f;
                    tmp[c] = v + dt * (F[c] * g + .012f * lap);
                }
#pragma omp parallel for
        for (int k = 0; k < nz; k++)
            for (int j = 1; j < ny - 1; j++)
                memcpy(p + I(1, j, k), tmp + I(1, j, k), (nx - 2) * 4);
        t += dt;
        s += sink * dt;
        step++;
        reinit(3);
        if (step % 40 == 0) {
            fprintf(stderr, "step %d t %.4g V %.3f resid %.2g vmax %.3g\n", step, t, V / V0, r, vm);
        }
    }
    fprintf(stderr, "steps %d frames %d t %.4g\n", step, nf, t);
    return 0;
}
