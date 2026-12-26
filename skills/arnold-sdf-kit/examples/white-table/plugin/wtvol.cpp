// wt_volume: a density grid the Python side writes, for milk in coffee and for the cloud. One byte a cell (square
// root of the density), empty blocks skipped.
#include <ai.h>
#include <cstdio>
#include <cstring>
#include <cstdint>
#include <cmath>
#include <vector>
#include <algorithm>
AI_VOLUME_NODE_EXPORT_METHODS(WtVolumeMtd);
namespace {
const int BB = 8;
struct Grid {
    int nx, ny, nz, bx, by, bz;
    float h, ox, oy, oz;
    std::vector<uint8_t> v, on;
    float lut[256];
    inline float at(int i, int j, int k) const {
        return (unsigned)i < (unsigned)nx && (unsigned)j < (unsigned)ny && (unsigned)k < (unsigned)nz
                   ? lut[v[((size_t)k * ny + j) * nx + i]]
                   : 0.f;
    }
    float tri(float x, float y, float z) const {
        x = (x - ox) / h - .5f;
        y = (y - oy) / h - .5f;
        z = (z - oz) / h - .5f;
        int i = (int)std::floor(x), j = (int)std::floor(y), k = (int)std::floor(z);
        float a = x - i, b = y - j, c = z - k;
        return (1 - c) * ((1 - b) * ((1 - a) * at(i, j, k) + a * at(i + 1, j, k)) +
                          b * ((1 - a) * at(i, j + 1, k) + a * at(i + 1, j + 1, k))) +
               c * ((1 - b) * ((1 - a) * at(i, j, k + 1) + a * at(i + 1, j, k + 1)) +
                    b * ((1 - a) * at(i, j + 1, k + 1) + a * at(i + 1, j + 1, k + 1)));
    }
};
} // namespace
node_parameters {
    AiParameterStr("filename", "");
    AiParameterFlt("step", 0.f);
}
volume_create {
    const char *fn = AiNodeGetStr(node, AtString("filename")).c_str();
    FILE *f = std::fopen(fn, "rb");
    if (!f) {
        AiMsgError("wt_volume: cannot open %s", fn);
        return false;
    }
    Grid *g = new Grid;
    int32_t n[4];
    float q[4]; // magic, nx ny nz; cell, corner
    if (std::fread(n, 4, 4, f) != 4 || n[0] != 0x4c4f5457 || std::fread(q, 4, 4, f) != 4) {
        AiMsgError("wt_volume: bad file %s", fn);
        std::fclose(f);
        delete g;
        return false;
    }
    g->nx = n[1];
    g->ny = n[2];
    g->nz = n[3];
    g->h = q[0];
    g->ox = q[1];
    g->oy = q[2];
    g->oz = q[3];
    g->v.resize((size_t)n[1] * n[2] * n[3]);
    size_t r = std::fread(g->v.data(), 1, g->v.size(), f);
    std::fclose(f);
    if (r != g->v.size()) {
        AiMsgError("wt_volume: short file %s", fn);
        delete g;
        return false;
    }
    for (int i = 0; i < 256; i++)
        g->lut[i] = (i / 255.f) * (i / 255.f);
    g->bx = (g->nx + BB - 1) / BB;
    g->by = (g->ny + BB - 1) / BB;
    g->bz = (g->nz + BB - 1) / BB;
    std::vector<uint8_t> o((size_t)g->bx * g->by * g->bz, 0);
    for (int k = 0; k < g->nz; k++)
        for (int j = 0; j < g->ny; j++)
            for (int i = 0; i < g->nx; i++)
                if (g->v[((size_t)k * g->ny + j) * g->nx + i] >
                    1) { // the sample reaches one cell past, so mark neighbours at block edges too
                    for (int c = -1; c < 2; c++)
                        for (int b = -1; b < 2; b++)
                            for (int a = -1; a < 2; a++) {
                                int x = i + a, y = j + b, z = k + c;
                                if (x < 0 || y < 0 || z < 0 || x >= g->nx || y >= g->ny || z >= g->nz)
                                    continue;
                                o[((size_t)(z / BB) * g->by + y / BB) * g->bx + x / BB] = 1;
                            }
                }
    g->on.swap(o);
    data->private_info = g;
    data->bbox = AtBBox(AtVector(g->ox, g->oy, g->oz),
                        AtVector(g->ox + g->nx * g->h, g->oy + g->ny * g->h, g->oz + g->nz * g->h));
    float s = AiNodeGetFlt(node, AtString("step"));
    data->auto_step_size = s > 0 ? s : g->h;
    return true;
}
volume_update { return true; }
volume_cleanup {
    delete (Grid *)data->private_info;
    data->private_info = nullptr;
    return true;
}
volume_ray_extents {
    const Grid &g = *(const Grid *)data->private_info;
    const float B = BB * g.h;
    float o[3] = {(origin->x - g.ox) / B, (origin->y - g.oy) / B, (origin->z - g.oz) / B},
          d[3] = {direction->x / B, direction->y / B, direction->z / B};
    const int n[3] = {g.bx, g.by, g.bz};
    const float hi[3] = {g.nx / (float)BB, g.ny / (float)BB, g.nz / (float)BB};
    float a = t0, b = t1;
    for (int i = 0; i < 3; i++) {
        if (std::fabs(d[i]) < 1e-12f) {
            if (o[i] < 0 || o[i] > hi[i])
                return;
            continue;
        }
        float u = (0 - o[i]) / d[i], v = (hi[i] - o[i]) / d[i];
        if (u > v)
            std::swap(u, v);
        a = std::max(a, u);
        b = std::min(b, v);
    }
    if (!(a < b))
        return;
    int c[3], s[3];
    float tn[3], dt[3];
    for (int i = 0; i < 3; i++) {
        float p = o[i] + d[i] * (a + 1e-5f * (b - a));
        c[i] = std::min(std::max((int)std::floor(p), 0), n[i] - 1);
        s[i] = d[i] > 0 ? 1 : -1;
        if (std::fabs(d[i]) < 1e-12f) {
            tn[i] = 1e30f;
            dt[i] = 1e30f;
        } else {
            tn[i] = ((c[i] + (d[i] > 0 ? 1 : 0)) - o[i]) / d[i];
            dt[i] = std::fabs(1.f / d[i]);
        }
    }
    float t = a, st = -1;
    while (t < b) {
        int m = tn[0] < tn[1] ? (tn[0] < tn[2] ? 0 : 2) : (tn[1] < tn[2] ? 1 : 2);
        float e = std::min(std::max(tn[m], t), b);
        bool f = g.on[((size_t)c[2] * g.by + c[1]) * g.bx + c[0]] != 0;
        if (f && st < 0)
            st = t;
        if (!f && st >= 0) {
            if (t - st > 1e-3f)
                AiVolumeAddIntersection(info, st, t);
            st = -1;
        }
        t = e;
        c[m] += s[m];
        tn[m] += dt[m];
        if (c[m] < 0 || c[m] >= n[m])
            break;
    }
    if (st >= 0) {
        float e = std::min(t, b);
        if (e - st > 1e-3f)
            AiVolumeAddIntersection(info, st, e);
    }
}
volume_sample {
    static const AtString den("density");
    if (channel != den)
        return false;
    const Grid &g = *(const Grid *)data->private_info;
    const AtVector &p = sg->Po;
    value->FLT() = g.tri(p.x, p.y, p.z);
    *type = AI_TYPE_FLOAT;
    return true;
}
volume_gradient {
    const Grid &g = *(const Grid *)data->private_info;
    const AtVector &p = sg->Po;
    float e = g.h;
    gradient->x = (g.tri(p.x + e, p.y, p.z) - g.tri(p.x - e, p.y, p.z)) / (2 * e);
    gradient->y = (g.tri(p.x, p.y + e, p.z) - g.tri(p.x, p.y - e, p.z)) / (2 * e);
    gradient->z = (g.tri(p.x, p.y, p.z + e) - g.tri(p.x, p.y, p.z - e)) / (2 * e);
    return true;
}
node_loader {
    if (i > 0)
        return false;
    node->methods = WtVolumeMtd;
    node->output_type = AI_TYPE_NONE;
    node->name = "wt_volume";
    node->node_type = AI_NODE_SHAPE_VOLUME;
    std::strcpy(node->version, AI_VERSION);
    return true;
}
