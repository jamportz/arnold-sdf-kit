// Milk falling into a glass of iced coffee: one liquid slightly heavier than the other, on a grid, round the ice.
// Speeds on cells of h, the milk itself on cells half that size. mm, s.
#include <math.h>
#include <stdlib.h>
#include <string.h>
#include <omp.h>
typedef float R;
static int NX, NY, NZ, MX, MY, MZ;
static long N, M;
static R H;
static R *U, *V, *W, *A, *B, *D;
static R *C, *C1, *C2;
static unsigned char *S, *SF; // S 0 liquid, 1 solid, 2 air (above the surface)
#define ID(i, j, k) ((long)(k) * ((long)NX * NY) + (long)(j) * NX + (i))
static inline int cl(int a, int lo, int hi) { return a < lo ? lo : a > hi ? hi : a; }
void init(int nx, int ny, int nz, R h, const unsigned char *mask, const unsigned char *fine) {
    NX = nx;
    NY = ny;
    NZ = nz;
    H = h;
    N = (long)nx * ny * nz;
    MX = 2 * nx;
    MY = 2 * ny;
    MZ = 2 * nz;
    M = 8 * N;
    R **p[] = {&U, &V, &W, &A, &B, &D};
    for (int i = 0; i < 6; i++) {
        free(*p[i]);
        *p[i] = calloc(N, 4);
    }
    free(C);
    free(C1);
    free(C2);
    C = calloc(M, 4);
    C1 = calloc(M, 4);
    C2 = calloc(M, 4);
    free(S);
    S = malloc(N);
    memcpy(S, mask, N);
    free(SF);
    SF = malloc(M);
    memcpy(SF, fine, M);
}
R *milk() { return C; }
R *uu() { return U; }
R *vv() { return V; }
R *ww() { return W; }
static inline R smp(const R *q, int nx, int ny, int nz, R x, R y, R z) {
    x = x < 0 ? 0 : x > nx - 1.001f ? nx - 1.001f : x;
    y = y < 0 ? 0 : y > ny - 1.001f ? ny - 1.001f : y;
    z = z < 0 ? 0 : z > nz - 1.001f ? nz - 1.001f : z;
    int i = (int)x, j = (int)y, k = (int)z;
    R u = x - i, v = y - j, w = z - k;
    long X = nx, Z = (long)nx * ny;
    const R *p = q + ((long)k * ny + j) * nx + i;
    return (1 - w) * ((1 - v) * ((1 - u) * p[0] + u * p[1]) + v * ((1 - u) * p[X] + u * p[X + 1])) +
           w * ((1 - v) * ((1 - u) * p[Z] + u * p[Z + 1]) + v * ((1 - u) * p[Z + X] + u * p[Z + X + 1]));
}
static inline void lims(const R *q, int nx, int ny, int nz, R x, R y, R z, R *a, R *b) {
    x = x < 0 ? 0 : x > nx - 1.001f ? nx - 1.001f : x;
    y = y < 0 ? 0 : y > ny - 1.001f ? ny - 1.001f : y;
    z = z < 0 ? 0 : z > nz - 1.001f ? nz - 1.001f : z;
    int i = (int)x, j = (int)y, k = (int)z;
    long X = nx, Z = (long)nx * ny;
    const R *p = q + ((long)k * ny + j) * nx + i;
    R l = 1e9f, h = -1e9f;
    for (int d = 0; d < 8; d++) {
        R v = p[(d & 1) + ((d >> 1) & 1) * X + (d >> 2) * Z];
        if (v < l)
            l = v;
        if (v > h)
            h = v;
    }
    *a = l;
    *b = h;
}
// speeds gathered at the middle of each cell, four numbers together, so one look-up gives all three
#include <immintrin.h>
static R *VC = 0;
static void gather() {
    if (!VC)
        VC = aligned_alloc(32, (N * 16 + 31) / 32 * 32);
    long Z = (long)NX * NY;
#pragma omp parallel for schedule(static)
    for (int k = 0; k < NZ; k++)
        for (int j = 0; j < NY; j++)
            for (int i = 0; i < NX; i++) {
                long a = ID(i, j, k);
                VC[4 * a] = .5f * (U[a] + (i < NX - 1 ? U[a + 1] : 0));
                VC[4 * a + 1] = .5f * (V[a] + (j < NY - 1 ? V[a + NX] : 0));
                VC[4 * a + 2] = .5f * (W[a] + (k < NZ - 1 ? W[a + Z] : 0));
                VC[4 * a + 3] = 0;
            }
}
static inline __m128 vel(__m128 p) { // p in cells of h
    __m128 q = _mm_sub_ps(p, _mm_set1_ps(.5f));
    q = _mm_min_ps(_mm_max_ps(q, _mm_setzero_ps()), _mm_set_ps(1, NZ - 1.001f, NY - 1.001f, NX - 1.001f));
    __m128i c = _mm_cvttps_epi32(q);
    __m128 f = _mm_sub_ps(q, _mm_cvtepi32_ps(c));
    int i = _mm_extract_epi32(c, 0), j = _mm_extract_epi32(c, 1), k = _mm_extract_epi32(c, 2);
    const R *b = VC + 4 * ID(i, j, k);
    long X = 4L * NX, Z = 4L * NX * NY;
    __m128 u = _mm_shuffle_ps(f, f, 0), v = _mm_shuffle_ps(f, f, 0x55), w = _mm_shuffle_ps(f, f, 0xAA);
#define LP(a, b, t) _mm_add_ps(a, _mm_mul_ps(_mm_sub_ps(b, a), t))
    __m128 a0 = LP(_mm_load_ps(b), _mm_load_ps(b + 4), u), a1 = LP(_mm_load_ps(b + X), _mm_load_ps(b + X + 4), u),
           a2 = LP(_mm_load_ps(b + Z), _mm_load_ps(b + Z + 4), u),
           a3 = LP(_mm_load_ps(b + Z + X), _mm_load_ps(b + Z + X + 4), u);
    return LP(LP(a0, a1, v), LP(a2, a3, v), w);
}
static inline __m128 back(__m128 p, R c) {
    __m128 a = vel(p);
    __m128 m = _mm_sub_ps(p, _mm_mul_ps(a, _mm_set1_ps(.5f * c)));
    return _mm_sub_ps(p, _mm_mul_ps(vel(m), _mm_set1_ps(c)));
}
// carry a field along: there, back, and correct what was lost, never past its neighbours. on1/on2: which blocks of
// eight matter (0 = all)
static void carry(const R *q, R *t, R *o, int nx, int ny, int nz, R ox, R oy, R oz, R sc, R dt,
                  const unsigned char *solid, int val, const unsigned char *on1, const unsigned char *on2) {
    R c = dt / H;
    long Z = (long)nx * ny;
    int bx = (nx + 7) / 8, by = (ny + 7) / 8, bz = (nz + 7) / 8;
    const __m128 of = _mm_set_ps(0, oz, oy, ox), sc4 = _mm_set1_ps(sc), is4 = _mm_set1_ps(1 / sc);
    for (int pass = 0; pass < 2; pass++) {
        const unsigned char *on = pass ? on2 : on1;
#pragma omp parallel for schedule(dynamic, 4) collapse(2)
        for (int kb = 0; kb < bz; kb++)
            for (int jb = 0; jb < by; jb++)
                for (int ib = 0; ib < bx; ib++) {
                    if (on && !on[((long)kb * by + jb) * bx + ib])
                        continue;
                    for (int k = kb * 8; k < kb * 8 + 8 && k < nz; k++)
                        for (int j = jb * 8; j < jb * 8 + 8 && j < ny; j++)
                            for (int i = ib * 8; i < ib * 8 + 8 && i < nx; i++) {
                                long a = (long)k * Z + (long)j * nx + i;
                                if (solid && solid[a] == 1) {
                                    (pass ? o : t)[a] = 0;
                                    continue;
                                }
                                __m128 p = _mm_mul_ps(_mm_add_ps(_mm_set_ps(0, k, j, i), of), sc4), b = back(p, c);
                                R x[4];
                                _mm_storeu_ps(x, _mm_sub_ps(_mm_mul_ps(b, is4), of));
                                if (!pass) {
                                    t[a] = smp(q, nx, ny, nz, x[0], x[1], x[2]);
                                    continue;
                                }
                                R f[4];
                                _mm_storeu_ps(f, _mm_sub_ps(_mm_mul_ps(back(p, -c), is4), of));
                                R r = smp(t, nx, ny, nz, f[0], f[1], f[2]), v = t[a] + .5f * (q[a] - r), l, h;
                                lims(q, nx, ny, nz, x[0], x[1], x[2], &l, &h);
                                o[a] = v < l || v > h ? t[a] : v;
                            }
                }
    }
    (void)val;
}
static void live(const R *q, int nx, int ny, int nz, unsigned char *a, unsigned char *b) {
    int bx = (nx + 7) / 8, by = (ny + 7) / 8, bz = (nz + 7) / 8;
    long nb = (long)bx * by * bz;
    unsigned char *z = calloc(nb, 1);
#pragma omp parallel for schedule(dynamic, 2)
    for (int k = 0; k < bz; k++)
        for (int j = 0; j < by; j++)
            for (int i = 0; i < bx; i++) {
                int h = 0;
                for (int c = k * 8; c < k * 8 + 8 && c < nz && !h; c++)
                    for (int d = j * 8; d < j * 8 + 8 && d < ny && !h; d++) {
                        const R *r = q + ((long)c * ny + d) * nx;
                        for (int e = i * 8; e < i * 8 + 8 && e < nx; e++)
                            if (r[e] > 4e-4f) {
                                h = 1;
                                break;
                            }
                    }
                z[((long)k * by + j) * bx + i] = h;
            }
    for (int g = 0; g < 2; g++) {
        unsigned char *o = g ? a : b;
        const unsigned char *s = g ? b : z;
#pragma omp parallel for schedule(static)
        for (int k = 0; k < bz; k++)
            for (int j = 0; j < by; j++)
                for (int i = 0; i < bx; i++) {
                    int h = 0;
                    for (int c = k - 1; c <= k + 1 && !h; c++)
                        for (int d = j - 1; d <= j + 1 && !h; d++)
                            for (int e = i - 1; e <= i + 1; e++)
                                if (c >= 0 && d >= 0 && e >= 0 && c < bz && d < by && e < bx &&
                                    s[((long)c * by + d) * bx + e]) {
                                    h = 1;
                                    break;
                                }
                    o[((long)k * by + j) * bx + i] = h;
                }
    }
    free(z);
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

static int project(R dt, R tol) {
    mg_free();
    G *g = &L[0];
    galloc(g, NX, NY, NZ);
    long Z = (long)NX * NY;
    R c = 1 / (H * H);
    (void)dt;
#pragma omp parallel for schedule(static)
    for (int k = 0; k < NZ; k++)
        for (int j = 0; j < NY; j++)
            for (int i = 0; i < NX; i++) {
                long a = ID(i, j, k);
                int n0[3] = {i, j, k};
                for (int ax = 0; ax < 3; ax++) {
                    R *Q = ax == 0 ? U : ax == 1 ? V : W;
                    if (n0[ax] == 0) {
                        Q[a] = 0;
                        continue;
                    }
                    long b = a - (ax == 0 ? 1 : ax == 1 ? NX : Z);
                    if (S[a] == 1 || S[b] == 1 || (S[a] == 2 && S[b] == 2))
                        Q[a] = 0;
                }
            }
#pragma omp parallel for schedule(static)
    for (int k = 0; k < NZ; k++)
        for (int j = 0; j < NY; j++)
            for (int i = 0; i < NX; i++) {
                long a = ID(i, j, k);
                if (S[a])
                    continue;
                R d = 0, dv = 0;
                int n0[3] = {i, j, k}, nn[3] = {NX, NY, NZ};
                for (int f = 0; f < 6; f++) {
                    int ax = f >> 1, up = f & 1, m = n0[ax] + (up ? 1 : -1);
                    long st = ax == 0 ? 1 : ax == 1 ? NX : Z;
                    if (m < 0 || m >= nn[ax])
                        continue;
                    long b = up ? a + st : a - st;
                    const R *Q = ax == 0 ? U : ax == 1 ? V : W;
                    dv += (up ? 1 : -1) * Q[up ? b : a];
                    if (S[b] == 1)
                        continue;
                    d += c;
                    if (S[b] == 0 && !up) {
                        if (ax == 0)
                            g->ax[a] = c;
                        else if (ax == 1)
                            g->ay[a] = c;
                        else
                            g->az[a] = c;
                    }
                }
                g->d[a] = d;
                g->b[a] = -dv / H;
            }
    NL = 1;
    while (NL < 6 && L[NL - 1].nx > 10 && L[NL - 1].nz > 8) {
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
                    q->d[a] = d > 1e-9f ? d : 0;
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
    memset(g->x, 0, n * 4);
    cyc(0);
    memcpy(p, g->x, n * 4);
    double rz = dotp(r, p, n);
    int it = 0;
    for (it = 0; it < 60; it++) {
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
        if (sqrt(dotp(r, r, n)) < tol * b0)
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
#pragma omp parallel for schedule(static)
    for (int k = 0; k < NZ; k++)
        for (int j = 0; j < NY; j++)
            for (int i = 0; i < NX; i++) {
                long a = ID(i, j, k);
                int n0[3] = {i, j, k};
                for (int ax = 0; ax < 3; ax++) {
                    if (!n0[ax])
                        continue;
                    long b = a - (ax == 0 ? 1 : ax == 1 ? NX : Z);
                    if (S[a] == 1 || S[b] == 1 || (S[a] && S[b]))
                        continue;
                    R *Q = ax == 0 ? U : ax == 1 ? V : W;
                    Q[a] -= ((S[a] ? 0 : x[a]) - (S[b] ? 0 : x[b])) / H;
                }
            }
    free(x);
    free(r);
    free(p);
    free(q);
    return it + 1;
}
/* jet: x,y centre and radius in cells of h, speed (down), how strong (0..1). gp: pull on pure milk, mm/s2. nu:
 * thickness of the liquid, mm2/s */
int step(R dt, R gp, R nu, R jx, R jy, R jr, R js, R jon, int seed) {
    long Z = (long)NX * NY;
    int ktop = NZ - 1;
    while (ktop > 0) {
        int liq = 0;
        for (long a = (long)ktop * Z; a < (long)(ktop + 1) * Z; a++)
            if (!S[a]) {
                liq = 1;
                break;
            }
        if (liq)
            break;
        ktop--;
    }
    gather();
    R *u1 = malloc(N * 4), *v1 = malloc(N * 4), *w1 = malloc(N * 4);
    carry(U, A, u1, NX, NY, NZ, 0, .5f, .5f, 1, dt, S, 0, 0, 0);
    carry(V, A, v1, NX, NY, NZ, .5f, 0, .5f, 1, dt, S, 0, 0, 0);
    carry(W, A, w1, NX, NY, NZ, .5f, .5f, 0, 1, dt, S, 0, 0, 0);
    {
        long nb = (long)((MX + 7) / 8) * ((MY + 7) / 8) * ((MZ + 7) / 8);
        unsigned char *o1 = malloc(nb), *o2 = malloc(nb);
        live(C, MX, MY, MZ, o1, o2);
#pragma omp parallel for
        for (long i = 0; i < M; i++) {
            C1[i] = 0;
            C2[i] = 0;
        }
        carry(C, C1, C2, MX, MY, MZ, .5f, .5f, .5f, .5f, dt, SF, 0, o1, o2);
        free(o1);
        free(o2);
    }
    {
        R *t = C;
        C = C2;
        C2 = t;
    }
    free(U);
    free(V);
    free(W);
    U = u1;
    V = v1;
    W = w1;
    R kv = nu * dt / (H * H);
    if (kv > .15f)
        kv = .15f;
    if (kv > 0)
        for (int q0 = 0; q0 < 3; q0++) {
            R *Q = q0 == 0 ? U : q0 == 1 ? V : W;
#pragma omp parallel for schedule(static)
            for (int k = 1; k < NZ - 1; k++)
                for (int j = 1; j < NY - 1; j++)
                    for (int i = 1; i < NX - 1; i++) {
                        long a = ID(i, j, k);
                        A[a] = Q[a] +
                               kv * (Q[a - 1] + Q[a + 1] + Q[a - NX] + Q[a + NX] + Q[a - Z] + Q[a + Z] - 6 * Q[a]);
                    }
#pragma omp parallel for schedule(static)
            for (int k = 1; k < NZ - 1; k++)
                for (int j = 1; j < NY - 1; j++)
                    for (int i = 1; i < NX - 1; i++) {
                        long a = ID(i, j, k);
                        Q[a] = A[a];
                    }
        }
// weight of the milk, and a trace of swirl put back where the grid smooths it away
#pragma omp parallel for schedule(static)
    for (int k = 1; k < NZ; k++)
        for (int j = 0; j < NY; j++)
            for (int i = 0; i < NX; i++) {
                long a = ID(i, j, k);
                if (S[a] == 1)
                    continue;
                R m = 0;
                for (int e = 0; e < 8; e++)
                    m += C[((long)(2 * k - 1 + (e >> 2)) * MY + 2 * j + ((e >> 1) & 1)) * MX + 2 * i + (e & 1)];
                W[a] -= gp * dt * m * .125f;
            }
    if (jon > 0) {
        unsigned s = seed * 2654435761u;
        for (int k = ktop - 5; k <= ktop; k++)
            for (int j = 0; j < NY; j++)
                for (int i = 0; i < NX; i++) {
                    R d = hypotf(i + .5f - jx, j + .5f - jy);
                    if (d < jr * 1.35f) {
                        long a = ID(i, j, k);
                        s = s * 1664525u + 1013904223u;
                        R f = d < jr ? 1 : 1 - (d - jr) / (.35f * jr);
                        R nz = ((s >> 16) / 65535.f - .5f) * .10f;
                        W[a] = W[a] * (1 - f) + f * (-js * (1 + nz));
                    }
                }
        for (int k = 2 * ktop - 10; k < 2 * ktop + 2; k++)
            for (int j = 0; j < MY; j++)
                for (int i = 0; i < MX; i++) {
                    R d = hypotf((i + .5f) * .5f - jx, (j + .5f) * .5f - jy);
                    if (d < jr) {
                        C[((long)k * MY + j) * MX + i] = jon;
                    }
                }
    }
    return project(dt, 3e-4f);
}
