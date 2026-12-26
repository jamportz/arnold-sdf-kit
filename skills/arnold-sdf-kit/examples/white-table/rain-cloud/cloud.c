// A small cumulus: heaped balls, roughened again and again by smaller heaps, on a grid. mm.
#include <math.h>
#include <stdint.h>
#include <omp.h>
typedef float R;
static inline uint32_t hh(int x, int y, int z, int s) {
    uint32_t h =
        (uint32_t)x * 374761393u + (uint32_t)y * 668265263u + (uint32_t)z * 2147483647u + (uint32_t)s * 1274126177u;
    h = (h ^ (h >> 13)) * 1274126177u;
    h ^= h >> 16;
    h *= 2246822519u;
    return h ^ (h >> 13);
}
static inline R r01(uint32_t h) { return (h & 0xffffff) * (1.f / 16777216.f); }
// distance to the nearest of scattered points: 0 at a point. puffs are 1 minus this
static R cells(R x, R y, R z, int s, R t) {
    int i = (int)floorf(x), j = (int)floorf(y), k = (int)floorf(z);
    R b = 9;
    for (int c = -1; c < 2; c++)
        for (int d = -1; d < 2; d++)
            for (int e = -1; e < 2; e++) {
                uint32_t h = hh(i + e, j + d, k + c, s), g = hh(i + e, j + d, k + c, s + 7);
                R p = r01(h), q = r01(h * 31u + 7u), r = r01(g), w = 6.28318f * r01(g * 17u + 3u);
                p = .5f + .36f * sinf(6.28318f * p + t * (.6f + p) + w);
                q = .5f + .36f * sinf(6.28318f * q + t * (.5f + q) + 2 * w);
                r = .5f + .36f * sinf(6.28318f * r + t * (.7f + r) + 3 * w);
                R X = i + e + p - x, Y = j + d + q - y, Z = k + c + r - z, v = X * X + Y * Y + Z * Z;
                if (v < b)
                    b = v;
            }
    return sqrtf(b);
}
static inline R lerp(R a, R b, R t) { return a + (b - a) * t; }
static R grd(int i, int j, int k, int s, R x, R y, R z) {
    uint32_t h = hh(i, j, k, s) & 15;
    R u = h < 8 ? x : y, v = h < 4 ? y : (h == 12 || h == 14) ? x : z;
    return ((h & 1) ? -u : u) + ((h & 2) ? -v : v);
}
static R perl(R x, R y, R z, int s) {
    int i = (int)floorf(x), j = (int)floorf(y), k = (int)floorf(z);
    x -= i;
    y -= j;
    z -= k;
    R u = x * x * x * (x * (x * 6 - 15) + 10), v = y * y * y * (y * (y * 6 - 15) + 10),
      w = z * z * z * (z * (z * 6 - 15) + 10);
    return lerp(
        lerp(lerp(grd(i, j, k, s, x, y, z), grd(i + 1, j, k, s, x - 1, y, z), u),
             lerp(grd(i, j + 1, k, s, x, y - 1, z), grd(i + 1, j + 1, k, s, x - 1, y - 1, z), u), v),
        lerp(lerp(grd(i, j, k + 1, s, x, y, z - 1), grd(i + 1, j, k + 1, s, x - 1, y, z - 1), u),
             lerp(grd(i, j + 1, k + 1, s, x, y - 1, z - 1), grd(i + 1, j + 1, k + 1, s, x - 1, y - 1, z - 1), u), v),
        w);
}
/* balls: x y z r. out: density 0..1. t: slow churn. lift: how far the detail has climbed */
void cloud(const R *B, int n, R *o, int nx, int ny, int nz, R h, R ox, R oy, R oz, R t, R lift, R base) {
#pragma omp parallel for schedule(dynamic, 1)
    for (int k = 0; k < nz; k++)
        for (int j = 0; j < ny; j++)
            for (int i = 0; i < nx; i++) {
                R x = ox + (i + .5f) * h, y = oy + (j + .5f) * h, z = oz + (k + .5f) * h;
                R w = perl(x / 34 + 3, y / 34, z / 34 - lift * .03f, 5) * 5.f,
                  w2 = perl(x / 34, y / 34 + 7, z / 34 - lift * .03f, 6) * 5.f;
                R X = x + w, Y = y + w2;
                R d = 1e9f;
                for (int b = 0; b < n; b++) {
                    R a = X - B[4 * b], c = Y - B[4 * b + 1], e = (z - B[4 * b + 2]) * 1.08f,
                      q = sqrtf(a * a + c * c + e * e) - B[4 * b + 3];
                    R m = 6.f, g = m - fabsf(d - q);
                    d = (d < q ? d : q) - (g > 0 ? g * g / (4 * m) : 0);
                }
                R *p = &o[((long)k * ny + j) * nx + i];
                if (d > 17.f) {
                    *p = 0;
                    continue;
                }
                if (d < -22.f) {
                    *p = 1;
                    continue;
                }
                R zl = z - lift;
                R bill = 0, am = 0;
                R up = .55f +
                       .45f / (1 + expf(-(z - base - 14) / 6)); // heaps stand up on top, the base is flat and torn
                R f = 1 / 21.f, a = 1;
                for (int q = 0; q < 4; q++) {
                    R c = 1 - cells(x * f + q * 11.3f, y * f - q * 5.1f, zl * f, q * 13 + 1, t * (1 + .6f * q));
                    bill += a * c;
                    am += a;
                    a *= .52f;
                    f *= 2.23f;
                }
                bill /= am;
                R wisp = perl(x * .10f, y * .10f, zl * .10f, 31) + .5f * perl(x * .23f, y * .23f, zl * .23f, 32) +
                         .25f * perl(x * .52f, y * .52f, zl * .52f, 33);
                R s = d - (bill - .42f) * 27.f * up + wisp * 2.6f * (1.5f - up);
                R edge = 1.6f + 4.5f * (1 - up);
                s += fmaxf(0, base - z + 4 * wisp) * 1.3f;
                R v = -s / edge;
                v = v < 0 ? 0 : v > 1 ? 1 : v;
                v = v * v * (3 - 2 * v);
                R in = -s / 16.f;
                in = in < 0 ? 0 : in > 1 ? 1 : in;
                *p = v * (.38f + .62f * in);
            }
}
