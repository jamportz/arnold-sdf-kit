// Meltwater on a flat table: gravity against surface tension gives the height, and the edge creeps out wherever it
// gets steeper than it can hold. reads: footprint signed distance of the ice per frame (float, n*n), volumes; writes
// heights.  mm throughout
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
#include <stdint.h>
static int n;
static float h;
#define I(i, j) ((j) * n + (i))
static float hs(int x, int y) {
    uint32_t k = x * 374761393u + y * 668265263u;
    k = (k ^ (k >> 13)) * 1274126177u;
    return ((k ^ (k >> 16)) & 0xffffff) / 16777215.f * 2 - 1;
}
static float vn(float x, float y) {
    int a = floorf(x), b = floorf(y);
    float u = x - a, v = y - b;
    u = u * u * (3 - 2 * u);
    v = v * v * (3 - 2 * v);
    return (hs(a, b) * (1 - u) + hs(a + 1, b) * u) * (1 - v) + (hs(a, b + 1) * (1 - u) + hs(a + 1, b + 1) * u) * v;
}
static void solve(float *u, const float *psi, const float *ice, float rhs, float wall,
                  int it) { // (lap - 1/L^2) u = -rhs, u=0 on the edge, u=wall on the ice
    const float L = 2.72f, k = h * h / (L * L), w = 1.88f;
    for (int s = 0; s < it; s++)
        for (int c = 0; c < 2; c++)
            for (int j = 1; j < n - 1; j++)
                for (int i = 1 + ((j + c) & 1); i < n - 1; i += 2) {
                    int q = I(i, j);
                    if (psi[q] >= 0) {
                        u[q] = 0;
                        continue;
                    }
                    if (ice[q] <= 0) {
                        u[q] = wall;
                        continue;
                    }
                    float S = 0, D = 4 + k;
                    int m[4] = {q - 1, q + 1, q - n, q + n};
                    for (int g = 0; g < 4; g++) {
                        int e = m[g];
                        if (psi[e] >= 0) {
                            float t = psi[q] / (psi[q] - psi[e]);
                            if (t < .12f)
                                t = .12f;
                            D += 1 / t - 1;
                        } else if (ice[e] <= 0) {
                            float t = ice[q] / (ice[q] - ice[e]);
                            if (t < .12f)
                                t = .12f;
                            D += 1 / t - 1;
                            S += wall / t;
                        } else
                            S += u[e];
                    }
                    u[q] += w * ((S + rhs * h * h) / D - u[q]);
                }
}
static void redist(float *p, float *t, int it) {
    float *o = malloc(n * n * 4);
    memcpy(o, p, n * n * 4);
    for (int s = 0; s < it; s++) {
        for (int j = 1; j < n - 1; j++)
            for (int i = 1; i < n - 1; i++) {
                int c = I(i, j);
                float v = p[c];
                float a = (v - p[c - 1]) / h, b = (p[c + 1] - v) / h, d = (v - p[c - n]) / h, e = (p[c + n] - v) / h,
                      s0 = o[c] / sqrtf(o[c] * o[c] + h * h), g;
                if (s0 > 0)
                    g = sqrtf(fmaxf(fmaxf(a, 0) * fmaxf(a, 0), fminf(b, 0) * fminf(b, 0)) +
                              fmaxf(fmaxf(d, 0) * fmaxf(d, 0), fminf(e, 0) * fminf(e, 0)));
                else
                    g = sqrtf(fmaxf(fminf(a, 0) * fminf(a, 0), fmaxf(b, 0) * fmaxf(b, 0)) +
                              fmaxf(fminf(d, 0) * fminf(d, 0), fmaxf(e, 0) * fmaxf(e, 0)));
                {
                    float w = v - .45f * h * s0 * (g - 1);
                    t[c] = w > 12 * h ? 12 * h : w < -12 * h ? -12 * h : w;
                }
            }
        for (int j = 1; j < n - 1; j++)
            memcpy(p + I(1, j), t + I(1, j), (n - 2) * 4);
    }
    free(o);
}
int main(int ac, char **av) { // in vols out n h frames theta spread
    FILE *fi = fopen(av[1], "rb"), *fv = fopen(av[2], "r"), *fo = fopen(av[3], "wb");
    n = atoi(av[4]);
    h = atof(av[5]);
    int F = atoi(av[6]);
    float tn = atof(av[7]), rough = atof(av[8]);
    size_t N = n * n;
    float *psi = malloc(N * 4), *ice = malloc(N * 4), *ua = calloc(N, 4), *ub = calloc(N, 4), *th = malloc(N * 4),
          *t = malloc(N * 4), *H = malloc(N * 4), *sp = malloc(N * 4);
    for (int j = 0; j < n; j++)
        for (int i = 0; i < n; i++) {
            float x = (i - n / 2) * h, y = (j - n / 2) * h;
            float v = .55f * vn(x * .055f + 3, y * .055f) + .55f * vn(x * .13f, y * .13f + 8) +
                      .35f * vn(x * .31f + 5, y * .31f) + .2f * vn(x * .8f, y * .8f);
            th[I(i, j)] = tn * (1 + rough * v);
            if (th[I(i, j)] < .25f * tn)
                th[I(i, j)] = .25f * tn;
        }
    for (int f = 0; f < F; f++) {
        if (fread(ice, 4, N, fi) != N)
            break;
        double V;
        if (fscanf(fv, "%lf", &V) != 1)
            break;
        if (!f)
            for (size_t q = 0; q < N; q++)
                psi[q] = ice[q] - 1.6f;
        else
            for (size_t q = 0; q < N; q++)
                psi[q] = fminf(psi[q], ice[q] - 1.2f);
        for (size_t q = 0; q < N; q++)
            psi[q] = psi[q] > 12 * h ? 12 * h : psi[q] < -12 * h ? -12 * h : psi[q];
        float p = 0;
        int it;
        for (it = 0; it < 260; it++) {
            solve(ua, psi, ice, 1.f, 7.3984f, it ? 14 : 120);
            solve(ub, psi, ice, 0, 1.25f, it ? 14 : 120);
            double A = 0, B = 0;
            for (size_t q = 0; q < N; q++)
                if (psi[q] < 0 && ice[q] > 0) {
                    A += ua[q];
                    B += ub[q];
                }
            A *= h * h;
            B *= h * h;
            p = (V - B) / A;
            if (p < 0)
                p = 0;
            // steepness just inside the edge, compared with what the table lets it hold
            float mx = 0;
            memset(sp, 0, N * 4);
            for (int j = 2; j < n - 2; j++)
                for (int i = 2; i < n - 2; i++) {
                    int q = I(i, j);
                    if (psi[q] < 0 && psi[q] > -1.6f * h) {
                        float hh = p * ua[q] + ub[q], s = hh / fmaxf(-psi[q], .35f * h);
                        float o = s - th[q];
                        sp[q] = o > 0 ? o : 0;
                        if (o > mx)
                            mx = o;
                    }
                }
            if (mx < .05f * tn)
                break;
            for (int r = 0; r < 5; r++) {
                for (int j = 1; j < n - 1; j++)
                    for (int i = 1; i < n - 1; i++) {
                        int q = I(i, j);
                        if (fabsf(psi[q]) > 5 * h) {
                            t[q] = 0;
                            continue;
                        }
                        float S = 2 * sp[q];
                        float w = 2;
                        int m[4] = {q - 1, q + 1, q - n, q + n};
                        for (int g = 0; g < 4; g++)
                            if (sp[m[g]] > 0) {
                                S += sp[m[g]];
                                w++;
                            }
                        t[q] = S / w;
                    }
                for (int j = 1; j < n - 1; j++)
                    memcpy(sp + I(1, j), t + I(1, j), (n - 2) * 4);
            }
            float mm = 0;
            for (size_t q = 0; q < N; q++)
                if (sp[q] > mm)
                    mm = sp[q];
            for (size_t q = 0; q < N; q++)
                if (fabsf(psi[q]) < 6 * h) {
                    float d_ = 1.1f * sp[q];
                    psi[q] -= d_ > .42f * h ? .42f * h : d_;
                }
            if (it % 3 == 2)
                redist(psi, t, 2);
            for (int j = 1; j < n - 1; j++)
                for (int i = 1; i < n - 1; i++) {
                    int q = I(i, j);
                    if (fabsf(psi[q]) < 2 * h) {
                        float l = psi[q - 1] + psi[q + 1] + psi[q - n] + psi[q + n] - 4 * psi[q];
                        t[q] = psi[q] + .02f * l;
                    } else
                        t[q] = psi[q];
                }
            for (int j = 1; j < n - 1; j++)
                memcpy(psi + I(1, j), t + I(1, j), (n - 2) * 4);
        }
        redist(psi, t, 10);
        solve(ua, psi, ice, 1.f, 7.3984f, 60);
        solve(ub, psi, ice, 0, 1.25f, 60);
        double A = 0;
        for (size_t q = 0; q < N; q++) {
            H[q] = psi[q] < 0 ? p * ua[q] + ub[q] : -psi[q] * th[q];
            if (ice[q] <= 0 && psi[q] < 0)
                H[q] = p * 7.3984f + 1.25f;
            if (psi[q] < 0)
                A += h * h;
        }
        fwrite(H, 4, N, fo);
        fwrite(psi, 4, N, fo);
        if (f % 20 == 0)
            fprintf(stderr, "frame %d vol %.0f level %.2f area %.0f its %d\n", f, V, p * 7.3984f, A, it);
    }
    fclose(fo);
    return 0;
}
