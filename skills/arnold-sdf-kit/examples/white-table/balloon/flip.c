// Water as particles on a grid (FLIP), for a burst water balloon. Units: mm, s, density 1. Ghost-fluid free surface
// with surface tension; pressure by conjugate gradients with a multigrid preconditioner.
#include <math.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
#include <omp.h>
typedef float R;
static int NX, NY, NZ;
static R H, OX, OY, OZ;
static long N; // cells, cell size, corner
static R *U, *V, *W, *UO, *VO, *WO, *MU, *MV, *MW, *PH, *KP;
static unsigned char *FL; // faces, old faces, weights, distance to the surface, curvature, fluid flag
#define ID(i, j, k) ((long)(k) * ((long)NX * NY) + (long)(j) * NX + (i))
static inline int cl(int a, int lo, int hi) { return a < lo ? lo : a > hi ? hi : a; }
void init(int nx, int ny, int nz, R h, R ox, R oy, R oz) {
    NX = nx;
    NY = ny;
    NZ = nz;
    H = h;
    OX = ox;
    OY = oy;
    OZ = oz;
    N = (long)nx * ny * nz;
    R **a[] = {&U, &V, &W, &UO, &VO, &WO, &MU, &MV, &MW, &PH, &KP};
    for (int i = 0; i < 11; i++) {
        free(*a[i]);
        *a[i] = calloc(N, 4);
    }
    free(FL);
    FL = calloc(N, 1);
}
// every face value sits at the low side of its cell. s = shift of the sample grid
static void splat(const R *P, const R *Q, long n, const int *cs, int c, R *A,
                  R *M) { // sorted by z slab for threads: cs = first particle of each slab
    const R sx = c == 0 ? 0 : .5f, sy = c == 1 ? 0 : .5f, sz = c == 2 ? 0 : .5f;
    memset(A, 0, N * 4);
    memset(M, 0, N * 4);
    for (int col = 0; col < 2; col++)
#pragma omp parallel for schedule(dynamic, 1)
        for (int b = col; b < (NZ + 3) / 4; b += 2)
            for (long q = cs[cl(b * 4, 0, NZ)]; q < cs[cl(b * 4 + 4, 0, NZ)]; q++) {
                R x = (P[3 * q] - OX) / H - sx, y = (P[3 * q + 1] - OY) / H - sy, z = (P[3 * q + 2] - OZ) / H - sz;
                int i = floorf(x), j = floorf(y), k = floorf(z);
                if (i < 0 || j < 0 || k < -1 || i >= NX - 1 || j >= NY - 1 || k >= NZ - 1)
                    continue;
                R fx = x - i, fy = y - j, fz = z - k, v = Q[3 * q + c];
                for (int d = 0; d < 8; d++) {
                    int kk = k + (d >> 2);
                    if (kk < 0)
                        continue;
                    R w = ((d & 1) ? fx : 1 - fx) * ((d & 2) ? fy : 1 - fy) * ((d & 4) ? fz : 1 - fz);
                    long id = ID(i + (d & 1), j + ((d >> 1) & 1), kk);
                    A[id] += w * v;
                    M[id] += w;
                }
            }
#pragma omp parallel for
    for (long i = 0; i < N; i++)
        if (M[i] > 1e-6f)
            A[i] /= M[i];
        else {
            A[i] = 0;
            M[i] = 0;
        }
}
static inline R samp(const R *A, R x, R y, R z) {
    int i = cl((int)floorf(x), 0, NX - 2), j = cl((int)floorf(y), 0, NY - 2), k = cl((int)floorf(z), 0, NZ - 2);
    R fx = x - i, fy = y - j, fz = z - k;
    fx = fx < 0 ? 0 : fx > 1 ? 1 : fx;
    fy = fy < 0 ? 0 : fy > 1 ? 1 : fy;
    fz = fz < 0 ? 0 : fz > 1 ? 1 : fz;
    long a = ID(i, j, k), X = NX, Z = (long)NX * NY;
    return (1 - fz) *
               ((1 - fy) * ((1 - fx) * A[a] + fx * A[a + 1]) + fy * ((1 - fx) * A[a + X] + fx * A[a + X + 1])) +
           fz * ((1 - fy) * ((1 - fx) * A[a + Z] + fx * A[a + Z + 1]) +
                 fy * ((1 - fx) * A[a + Z + X] + fx * A[a + Z + X + 1]));
}
static inline void vel(const R *u, const R *v, const R *w, R px, R py, R pz, R *o) {
    R x = (px - OX) / H, y = (py - OY) / H, z = (pz - OZ) / H;
    o[0] = samp(u, x, y - .5f, z - .5f);
    o[1] = samp(v, x - .5f, y, z - .5f);
    o[2] = samp(w, x - .5f, y - .5f, z);
}
// carry known values a few cells out into the air
static void extend(R *A, R *M, int n) {
    unsigned char *s = malloc(N), *t = malloc(N);
#pragma omp parallel for
    for (long i = 0; i < N; i++)
        s[i] = M[i] > 0;
    for (int it = 0; it < n; it++) {
        memcpy(t, s, N);
#pragma omp parallel for schedule(static)
        for (int k = 0; k < NZ; k++)
            for (int j = 0; j < NY; j++)
                for (int i = 0; i < NX; i++) {
                    long a = ID(i, j, k);
                    if (s[a])
                        continue;
                    R q = 0;
                    int c = 0;
                    if (i && s[a - 1]) {
                        q += A[a - 1];
                        c++;
                    }
                    if (i < NX - 1 && s[a + 1]) {
                        q += A[a + 1];
                        c++;
                    }
                    if (j && s[a - NX]) {
                        q += A[a - NX];
                        c++;
                    }
                    if (j < NY - 1 && s[a + NX]) {
                        q += A[a + NX];
                        c++;
                    }
                    long Z = (long)NX * NY;
                    if (k && s[a - Z]) {
                        q += A[a - Z];
                        c++;
                    }
                    if (k < NZ - 1 && s[a + Z]) {
                        q += A[a + Z];
                        c++;
                    }
                    if (c) {
                        A[a] = q / c;
                        t[a] = 1;
                    }
                }
        unsigned char *x = s;
        s = t;
        t = x;
    }
    free(s);
    free(t);
}
// distance to the surface from the particles: a blurred average position (Zhu and Bridson), then a little smoothing
static void surface(const R *P, long n, const int *cs, R r, int sm) {
    R *S = calloc(N, 4), *X = calloc(N, 4), *Y = calloc(N, 4), *Zz = calloc(N, 4);
    const R RR = 2.f; // reach in cells
    for (int col = 0; col < 2; col++)
#pragma omp parallel for schedule(dynamic, 1)
        for (int b = col; b < (NZ + 5) / 6; b += 2)
            for (long q = cs[cl(b * 6, 0, NZ)]; q < cs[cl(b * 6 + 6, 0, NZ)]; q++) {
                R x = (P[3 * q] - OX) / H - .5f, y = (P[3 * q + 1] - OY) / H - .5f, z = (P[3 * q + 2] - OZ) / H - .5f;
                int i0 = ceilf(x - RR), i1 = floorf(x + RR), j0 = ceilf(y - RR), j1 = floorf(y + RR),
                    k0 = ceilf(z - RR), k1 = floorf(z + RR);
                for (int k = k0 < 0 ? 0 : k0; k <= k1 && k < NZ; k++)
                    for (int j = j0 < 0 ? 0 : j0; j <= j1 && j < NY; j++)
                        for (int i = i0 < 0 ? 0 : i0; i <= i1 && i < NX; i++) {
                            R d = ((i - x) * (i - x) + (j - y) * (j - y) + (k - z) * (k - z)) / (RR * RR);
                            if (d >= 1)
                                continue;
                            R w = (1 - d);
                            w = w * w * w;
                            long a = ID(i, j, k);
                            S[a] += w;
                            X[a] += w * (x - i);
                            Y[a] += w * (y - j);
                            Zz[a] += w * (z - k);
                        }
            }
#pragma omp parallel for
    for (long a = 0; a < N; a++)
        PH[a] = S[a] > 1e-5f ? sqrtf(X[a] * X[a] + Y[a] * Y[a] + Zz[a] * Zz[a]) / S[a] - r : 1.8f;
    for (int it = 0; it < sm; it++) {
        long Z = (long)NX * NY;
#pragma omp parallel for
        for (int k = 0; k < NZ; k++)
            for (int j = 1; j < NY - 1; j++)
                for (int i = 1; i < NX - 1; i++) {
                    long a = ID(i, j, k);
                    X[a] = (PH[a] * 2 + (PH[a - 1] + PH[a + 1] + PH[a - NX] + PH[a + NX] + PH[k ? a - Z : a] +
                                         PH[k < NZ - 1 ? a + Z : a]) *
                                            (2.f / 3)) /
                           6.f;
                }
#pragma omp parallel for
        for (int k = 0; k < NZ; k++)
            for (int j = 1; j < NY - 1; j++)
                for (int i = 1; i < NX - 1; i++) {
                    long a = ID(i, j, k);
                    PH[a] = X[a];
                }
    }
    free(S);
    free(X);
    free(Y);
    free(Zz);
}
// ---- pressure
typedef struct {
    int nx, ny, nz;
    long n;
    R *d, *ax, *ay, *az, *x, *b, *r;
} G;
static G L[8];
static int NL = 0;
static void mg_free() {
    for (int l = 0; l < NL; l++) {
        free(L[l].d);
        free(L[l].ax);
        free(L[l].ay);
        free(L[l].az);
        free(L[l].x);
        free(L[l].b);
        free(L[l].r);
    }
    NL = 0;
}
static void galloc(G *g, int a, int b, int c) {
    g->nx = a;
    g->ny = b;
    g->nz = c;
    g->n = (long)a * b * c;
    R **p[] = {&g->d, &g->ax, &g->ay, &g->az, &g->x, &g->b, &g->r};
    for (int i = 0; i < 7; i++)
        *p[i] = calloc(g->n, 4);
}
// a[..] couples a cell to the one before it; d is the sum down the diagonal
static inline R off(const G *g, const R *x, long a, int i, int j, int k) {
    long X = g->nx, Z = (long)g->nx * g->ny;
    R s = 0;
    if (i)
        s += g->ax[a] * x[a - 1];
    if (i < g->nx - 1)
        s += g->ax[a + 1] * x[a + 1];
    if (j)
        s += g->ay[a] * x[a - X];
    if (j < g->ny - 1)
        s += g->ay[a + X] * x[a + X];
    if (k)
        s += g->az[a] * x[a - Z];
    if (k < g->nz - 1)
        s += g->az[a + Z] * x[a + Z];
    return s;
}
static void smooth(G *g, int n, int rev) {
    for (int it = 0; it < n; it++)
        for (int c0 = 0; c0 < 2; c0++) {
            int c = rev ? 1 - c0 : c0;
#pragma omp parallel for schedule(static)
            for (int k = 0; k < g->nz; k++)
                for (int j = 0; j < g->ny; j++) {
                    long a0 = ((long)k * g->ny + j) * g->nx;
                    for (int i = (j + k + c) & 1; i < g->nx; i += 2) {
                        long a = a0 + i;
                        if (g->d[a] > 0)
                            g->x[a] = (g->b[a] + off(g, g->x, a, i, j, k)) / g->d[a];
                    }
                }
        }
}
static void cyc(int l) {
    G *g = &L[l];
    if (l == NL - 1) {
        smooth(g, 24, 0);
        smooth(g, 24, 1);
        return;
    }
    smooth(g, 2, 0);
    G *c = &L[l + 1];
    memset(c->x, 0, c->n * 4);
    memset(c->b, 0, c->n * 4);
#pragma omp parallel for schedule(static)
    for (int k = 0; k < g->nz; k++)
        for (int j = 0; j < g->ny; j++)
            for (int i = 0; i < g->nx; i++) {
                long a = ((long)k * g->ny + j) * g->nx + i;
                g->r[a] = g->d[a] > 0 ? g->b[a] - g->d[a] * g->x[a] + off(g, g->x, a, i, j, k) : 0;
            }
#pragma omp parallel for schedule(static)
    for (int k = 0; k < c->nz; k++)
        for (int j = 0; j < c->ny; j++)
            for (int i = 0; i < c->nx; i++) {
                R s = 0;
                for (int d = 0; d < 8; d++) {
                    int x = 2 * i + (d & 1), y = 2 * j + ((d >> 1) & 1), z = 2 * k + (d >> 2);
                    if (x < g->nx && y < g->ny && z < g->nz)
                        s += g->r[((long)z * g->ny + y) * g->nx + x];
                }
                c->b[((long)k * c->ny + j) * c->nx + i] = s;
            }
    cyc(l + 1);
#pragma omp parallel for schedule(static)
    for (int k = 0; k < g->nz; k++)
        for (int j = 0; j < g->ny; j++)
            for (int i = 0; i < g->nx; i++) {
                long a = ((long)k * g->ny + j) * g->nx + i;
                if (g->d[a] > 0)
                    g->x[a] += 1.6f * c->x[((long)(k / 2) * c->ny + j / 2) * c->nx + i / 2];
            }
    smooth(g, 2, 1);
}
static double dotp(const R *a, const R *b, long n) {
    double s = 0;
#pragma omp parallel for reduction(+ : s)
    for (long i = 0; i < n; i++)
        s += (double)a[i] * b[i];
    return s;
}
static int solve(R dt, R sig, R tol,
                 double *res) { // builds the system from PH, FL, then changes U V W so that nothing piles up
    mg_free();
    G *g = &L[0];
    galloc(g, NX, NY, NZ);
    long Z = (long)NX * NY;
    R c = 1 / (H * H);
#pragma omp parallel for schedule(static)
    for (int k = 0; k < NZ; k++)
        for (int j = 0; j < NY; j++)
            for (int i = 0; i < NX; i++) {
                long a = ID(i, j, k);
                if (!FL[a])
                    continue;
                R dv = 0, d = 0;
                for (int f = 0; f < 6; f++) {
                    int ax = f >> 1, up = f & 1;
                    int n[3] = {i, j, k};
                    n[ax] += up ? 1 : -1;
                    long fa = up ? a + (ax == 0 ? 1 : ax == 1 ? NX : Z) : a;
                    const R *Q = ax == 0 ? U : ax == 1 ? V : W;
                    int wall = ax == 2 ? n[2] < 0 : (n[ax] < 0 || n[ax] >= (ax == 0 ? NX : NY));
                    if (wall)
                        continue; // nothing crosses the table or the far walls
                    R q = (up << 0 && (n[ax] >= (ax == 0 ? NX : ax == 1 ? NY : NZ))) ? 0 : Q[fa];
                    dv += (up ? 1 : -1) * q;
                    if (n[2] >= NZ) {
                        d += c;
                        continue;
                    }
                    long b = ID(n[0], n[1], n[2]);
                    if (FL[b]) {
                        d += c;
                        if (!up) {
                            if (ax == 0)
                                g->ax[a] = c;
                            else if (ax == 1)
                                g->ay[a] = c;
                            else
                                g->az[a] = c;
                        }
                    } else {
                        R p0 = PH[a] < -.02f ? PH[a] : -.02f, p1 = PH[b] > 0 ? PH[b] : 0;
                        R th = -p0 / (p1 - p0);
                        if (th < .12f)
                            th = .12f;
                        R kp = KP[a] * (1 - th) + KP[b] * th;
                        d += c / th;
                        g->b[a] += c / th * sig * kp;
                    }
                }
                g->d[a] = d;
                g->b[a] -= dv / (H * dt);
            }
    // coarser copies
    NL = 1;
    while (NL < 6 && L[NL - 1].nx > 12 && L[NL - 1].nz > 6) {
        G *f = &L[NL - 1], *q = &L[NL];
        galloc(q, (f->nx + 1) / 2, (f->ny + 1) / 2, (f->nz + 1) / 2);
#pragma omp parallel for schedule(static)
        for (int k = 0; k < q->nz; k++)
            for (int j = 0; j < q->ny; j++)
                for (int i = 0; i < q->nx; i++) {
                    long a = ((long)k * q->ny + j) * q->nx + i;
                    R d = 0, x = 0, y = 0, z = 0;
                    for (int e = 0; e < 8; e++) {
                        int fx = 2 * i + (e & 1), fy = 2 * j + ((e >> 1) & 1), fz = 2 * k + (e >> 2);
                        if (fx >= f->nx || fy >= f->ny || fz >= f->nz)
                            continue;
                        long b = ((long)fz * f->ny + fy) * f->nx + fx;
                        d += f->d[b];
                        if (e & 1)
                            d -= 2 * f->ax[b];
                        else
                            x += f->ax[b];
                        if (e & 2)
                            d -= 2 * f->ay[b];
                        else
                            y += f->ay[b];
                        if (e & 4)
                            d -= 2 * f->az[b];
                        else
                            z += f->az[b];
                    }
                    q->d[a] = d;
                    q->ax[a] = x;
                    q->ay[a] = y;
                    q->az[a] = z;
                }
        NL++;
    }
    long n = g->n;
    R *x = calloc(n, 4), *r = malloc(n * 4), *p = malloc(n * 4), *q = malloc(n * 4);
    memcpy(r, g->b, n * 4);
    double b0 = sqrt(dotp(r, r, n)) + 1e-30;
    memcpy(g->b, r, n * 4);
    memset(g->x, 0, n * 4);
    cyc(0);
    memcpy(p, g->x, n * 4);
    double rz = dotp(r, p, n);
    int it = 0;
    double e = 1;
    for (it = 0; it < 80; it++) {
#pragma omp parallel for schedule(static)
        for (int k = 0; k < NZ; k++)
            for (int j = 0; j < NY; j++)
                for (int i = 0; i < NX; i++) {
                    long a = ID(i, j, k);
                    q[a] = g->d[a] > 0 ? g->d[a] * p[a] - off(g, p, a, i, j, k) : 0;
                }
        double al = rz / (dotp(p, q, n) + 1e-300);
#pragma omp parallel for
        for (long i = 0; i < n; i++) {
            x[i] += al * p[i];
            r[i] -= al * q[i];
        }
        e = sqrt(dotp(r, r, n)) / b0;
        if (e < tol)
            break;
        memcpy(g->b, r, n * 4);
        memset(g->x, 0, n * 4);
        cyc(0);
        double z2 = dotp(r, g->x, n), be = z2 / rz;
        rz = z2;
#pragma omp parallel for
        for (long i = 0; i < n; i++)
            p[i] = g->x[i] + be * p[i];
    }
    *res = e;
// take the pressure slope off every face that touches water
#pragma omp parallel for schedule(static)
    for (int k = 0; k < NZ; k++)
        for (int j = 0; j < NY; j++)
            for (int i = 0; i < NX; i++) {
                long a = ID(i, j, k);
                for (int ax = 0; ax < 3; ax++) {
                    int n0 = ax == 0 ? i : ax == 1 ? j : k;
                    R *Q = ax == 0 ? U : ax == 1 ? V : W, *M = ax == 0 ? MU : ax == 1 ? MV : MW;
                    if (n0 == 0) {
                        Q[a] = 0;
                        M[a] = 1;
                        continue;
                    }
                    long b = a - (ax == 0 ? 1 : ax == 1 ? NX : Z);
                    if (!FL[a] && !FL[b]) {
                        M[a] = 0;
                        Q[a] = 0;
                        continue;
                    }
                    R g0;
                    if (FL[a] && FL[b])
                        g0 = (x[a] - x[b]) / H;
                    else {
                        long f = FL[a] ? a : b, o = FL[a] ? b : a;
                        R p0 = PH[f] < -.02f ? PH[f] : -.02f, p1 = PH[o] > 0 ? PH[o] : 0;
                        R th = -p0 / (p1 - p0);
                        if (th < .12f)
                            th = .12f;
                        R kp = KP[f] * (1 - th) + KP[o] * th;
                        g0 = (FL[a] ? 1 : -1) * (x[f] - sig * kp) / (th * H);
                    }
                    Q[a] -= dt * g0;
                    M[a] = 1;
                }
            }
    free(x);
    free(r);
    free(p);
    free(q);
    return it + 1;
}
static void curv() {
    long Z = (long)NX * NY; // mean curvature of the smoothed distance
#pragma omp parallel for schedule(static)
    for (int k = 0; k < NZ; k++)
        for (int j = 0; j < NY; j++)
            for (int i = 0; i < NX; i++) {
                long a = ID(i, j, k);
                KP[a] = 0;
                if (i < 1 || j < 1 || i > NX - 2 || j > NY - 2 || k > NZ - 2 || fabsf(PH[a]) > 1.6f)
                    continue;
                long d = k ? a - Z : a;
                R x = (PH[a + 1] - PH[a - 1]) / 2, y = (PH[a + NX] - PH[a - NX]) / 2, z = (PH[a + Z] - PH[d]) / 2,
                  xx = PH[a + 1] - 2 * PH[a] + PH[a - 1], yy = PH[a + NX] - 2 * PH[a] + PH[a - NX],
                  zz = PH[a + Z] - 2 * PH[a] + PH[d],
                  xy = (PH[a + 1 + NX] - PH[a - 1 + NX] - PH[a + 1 - NX] + PH[a - 1 - NX]) / 4,
                  xz = (PH[a + 1 + Z] - PH[a - 1 + Z] - PH[d + 1] + PH[d - 1]) / 4,
                  yz = (PH[a + NX + Z] - PH[a - NX + Z] - PH[d + NX] + PH[d - NX]) / 4;
                R g = x * x + y * y + z * z + 1e-6f;
                R q = (x * x * (yy + zz) + y * y * (xx + zz) + z * z * (xx + yy) -
                       2 * (x * y * xy + x * z * xz + y * z * yz)) /
                      (g * sqrtf(g));
                q = q > 1.2f ? 1.2f : q < -1.2f ? -1.2f : q;
                KP[a] = q / H;
            }
}
/* one step. P,Q positions and velocities; X0 rides along. order: scratch. returns solver turns */
int step(R *P, R *Q, R *X0, long n, R dt, R flip, R grav, R sig, R drag, R rs, int sm, double *info) {
    double t0 = omp_get_wtime();
    long S = N;
    int *key = malloc(n * 4);
    int *cnt = calloc(NZ + 1, 4); // sort by height, then by row, so neighbours in memory are neighbours in space
    long nr = (long)NY * NZ;
    long *rc = calloc(nr + 1, 8);
    for (long q = 0; q < n; q++) {
        int j = cl((int)((P[3 * q + 1] - OY) / H), 0, NY - 1), k = cl((int)((P[3 * q + 2] - OZ) / H), 0, NZ - 1);
        key[q] = k * NY + j;
        rc[key[q] + 1]++;
    }
    for (long i = 0; i < nr; i++)
        rc[i + 1] += rc[i];
    int *cs = malloc((NZ + 1) * 4);
    for (int k = 0; k <= NZ; k++)
        cs[k] = rc[(long)k * NY];
    R *T = malloc(n * 36);
    for (long q = 0; q < n; q++) {
        long o = rc[key[q]]++;
        memcpy(T + 9 * o, P + 3 * q, 12);
        memcpy(T + 9 * o + 3, Q + 3 * q, 12);
        memcpy(T + 9 * o + 6, X0 + 3 * q, 12);
    }
#pragma omp parallel for
    for (long q = 0; q < n; q++) {
        memcpy(P + 3 * q, T + 9 * q, 12);
        memcpy(Q + 3 * q, T + 9 * q + 3, 12);
        memcpy(X0 + 3 * q, T + 9 * q + 6, 12);
    }
    free(T);
    free(key);
    free(cnt);
    free(rc);
    (void)S;
    splat(P, Q, n, cs, 0, U, MU);
    splat(P, Q, n, cs, 1, V, MV);
    splat(P, Q, n, cs, 2, W, MW);
    memcpy(UO, U, N * 4);
    memcpy(VO, V, N * 4);
    memcpy(WO, W, N * 4);
    extend(UO, MU, 2);
    extend(VO, MV, 2);
    extend(WO, MW, 2);
    surface(P, n, cs, rs, sm);
    memset(FL, 0, N);
    for (long q = 0; q < n; q++) {
        int i = (int)((P[3 * q] - OX) / H), j = (int)((P[3 * q + 1] - OY) / H), k = (int)((P[3 * q + 2] - OZ) / H);
        if (i >= 0 && j >= 0 && k >= 0 && i < NX && j < NY && k < NZ)
            FL[ID(i, j, k)] = 1;
    }
    if (sig > 0)
        curv();
    else
        memset(KP, 0, N * 4);
    double t1 = omp_get_wtime();
#pragma omp parallel for
    for (long i = 0; i < N; i++)
        W[i] += MW[i] > 0 ? grav * dt : 0;
    double e;
    int it = solve(dt, sig, 2e-4f, &e);
    extend(U, MU, 5);
    extend(V, MV, 5);
    extend(W, MW, 5);
    double t2 = omp_get_wtime();
    R lo = OZ + .03f * H, mv = 0;
    long nf = 0;
#pragma omp parallel for reduction(max : mv) reduction(+ : nf)
    for (long q = 0; q < n; q++) {
        R *p = P + 3 * q, *v = Q + 3 * q, a[3], b[3], c[3];
        vel(U, V, W, p[0], p[1], p[2], a);
        vel(UO, VO, WO, p[0], p[1], p[2], b);
        int i = cl((int)((p[0] - OX) / H), 1, NX - 2), j = cl((int)((p[1] - OY) / H), 1, NY - 2),
            k = cl((int)((p[2] - OZ) / H), 0, NZ - 2);
        int nb = 0;
        for (int kk = k ? -1 : 0; kk < 2; kk++)
            for (int jj = -1; jj < 2; jj++)
                for (int ii = -1; ii < 2; ii++)
                    nb += FL[ID(i + ii, j + jj, k + kk)];
        int free_ = nb <= 3;
        if (free_) {
            v[2] += grav * dt;
            for (int d = 0; d < 3; d++)
                p[d] += v[d] * dt;
            nf++;
        } // a drop on its own just flies
        else {
            R fk = flip;
            for (int d = 0; d < 3; d++)
                v[d] = a[d] + fk * (v[d] - b[d]);
            R m[3] = {p[0] + .5f * dt * a[0], p[1] + .5f * dt * a[1], p[2] + .5f * dt * a[2]};
            vel(U, V, W, m[0], m[1], m[2], c);
            for (int d = 0; d < 3; d++)
                p[d] += c[d] * dt;
        }
        if (p[2] < OZ + 1.2f * H) {
            R f = 1 - drag * dt * (1.2f - (p[2] - OZ) / H);
            if (f < 0)
                f = 0;
            v[0] *= f;
            v[1] *= f;
        }
        if (p[2] < lo) {
            p[2] = lo + (lo - p[2]) * .1f;
            if (v[2] < 0)
                v[2] = free_ ? -.12f * v[2] : 0;
        }
        R s = v[0] * v[0] + v[1] * v[1] + v[2] * v[2];
        if (s > mv)
            mv = s;
    }
    free(cs);
    if (info) {
        info[0] = e;
        info[1] = sqrt(mv);
        info[2] = t1 - t0;
        info[3] = t2 - t1;
        info[4] = omp_get_wtime() - t2;
        info[5] = nf;
    }
    return it;
}
void getphi(R *o) { memcpy(o, PH, N * 4); }
void getvel(R *u, R *v, R *w) {
    memcpy(u, U, N * 4);
    memcpy(v, V, N * 4);
    memcpy(w, W, N * 4);
}
