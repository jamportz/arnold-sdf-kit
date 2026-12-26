// mesh.h -- turns a distance function into quads, with a normal and a curvature at every vertex.
//
//   1. find_bricks   searches the box from coarse to fine, so only space near the surface is looked at
//   2. fill_brick    puts one vertex in every cell the surface crosses, and moves it onto the surface
//   3. join          makes a quad round every grid edge the surface crosses
#pragma once
#include <cstdio>
#include <unordered_map>
#include "vec.h"
namespace kit {

struct Mesh {
    std::vector<V3> P, N;            // points and normals
    std::vector<float> curvature;    // 1/cm. Over 0 on an outside edge, under 0 in a hollow
    std::vector<uint32_t> quads;     // four indices each
};

// The direction in which f grows, from four samples at the corners of a tetrahedron
template <class F> V3 gradient(const F& f, V3 p, float e) {
    const V3 a(1, -1, -1), b(-1, -1, 1), c(-1, 1, -1), d(1, 1, 1);
    return (a * f(p + a * e) + b * f(p + b * e) + c * f(p + c * e) + d * f(p + d * e)) / (4 * e);
}

// How sharply the surface bends at p, judged over a distance e: 2/r on a ball of radius r, 0 on a flat face
template <class F> float curvature_at(const F& f, V3 p, float e) {
    float sum = -6 * f(p);
    for (int i = 0; i < 3; i++) { V3 d; d[i] = e; sum += f(p + d) + f(p - d); }
    return sum / (e * e);
}

// How far f overstates the way to the surface: 1 if no fault was found. It looks for proof: a point that says the surface
// is d away, and another point nearer than d on the other side of the surface. mesh() wants a lipschitz no less than this.
// An error smaller than a cell, h, does no harm, so it is let off
template <class F> float overstates(const F& f, V3 lo, V3 hi, float h, int samples = 200000) {
    std::vector<float> most(64, 1.f);
    parallel(64, [&](int c) {
        Rng R(17, c);
        for (int i = 0; i < samples / 64; i++) {
            const V3 p(R(lo.x, hi.x), R(lo.y, hi.y), R(lo.z, hi.z)); const float d = f(p), near_ = std::fabs(d) * R(0.2f, 1);
            if ((f(p + R.dir() * near_) < 0) != (d < 0)) most[c] = std::max(most[c], std::fabs(d) / (near_ + h));
        }
    });
    return *std::max_element(most.begin(), most.end());
}

constexpr int kB = 8;                // cells along one side of a brick

struct Brick {
    int x, y, z;                     // where it is, in bricks
    std::vector<V3> P, N; std::vector<float> K;
    int32_t vertex[kB * kB * kB];                              // the vertex of each cell, or -1
    uint8_t inside[(kB + 1) * (kB + 1) * (kB + 1)];            // whether each corner is inside the solid
    uint32_t first = 0;                                        // where its vertices begin in the whole mesh
    static int corner(int x, int y, int z) { return x + (kB + 1) * (y + (kB + 1) * z); }
    static int cell(int x, int y, int z) { return x + kB * (y + kB * z); }
};

// Step 1. Halve the box again and again, and keep only the boxes the surface may pass through
template <class F> std::vector<Brick> find_bricks(const F& f, V3 lo, const int n[3], float side, float h, float lipschitz) {
    struct Box { int x, y, z, s; };
    int top = 1; while (top < std::max(n[0], std::max(n[1], n[2]))) top *= 2;
    std::vector<Box> live{{0, 0, 0, top}};
    while (!live.empty() && live[0].s > 1) {
        std::vector<Box> kids(live.size() * 8); std::vector<char> keep(kids.size(), 0);
        parallel(int(live.size()), [&](int i) {
            for (int k = 0; k < 8; k++) {
                const int s = live[i].s / 2;
                const Box b{live[i].x + (k & 1) * s, live[i].y + (k >> 1 & 1) * s, live[i].z + (k >> 2) * s, s};
                kids[i * 8 + k] = b;
                if (b.x >= n[0] || b.y >= n[1] || b.z >= n[2]) continue;
                const V3 middle = lo + V3(b.x + s * 0.5f, b.y + s * 0.5f, b.z + s * 0.5f) * side;
                const float reach = 0.8661f * s * side + h;    // from the middle of the box to its corner
                keep[i * 8 + k] = std::fabs(f(middle)) <= lipschitz * reach;
            }
        });
        live.clear();
        for (size_t i = 0; i < kids.size(); i++) if (keep[i]) live.push_back(kids[i]);
    }
    std::vector<Brick> out(live.size());
    for (size_t i = 0; i < live.size(); i++) { out[i].x = live[i].x; out[i].y = live[i].y; out[i].z = live[i].z; }
    return out;
}

// Step 2. One vertex for each cell that has corners both inside and outside
template <class F> void fill_brick(const F& f, Brick& b, V3 start, float h, float feature) {
    static const int edge[12][2] = {{0, 1}, {2, 3}, {4, 5}, {6, 7}, {0, 2}, {1, 3}, {4, 6}, {5, 7}, {0, 4}, {1, 5}, {2, 6}, {3, 7}};
    float value[(kB + 1) * (kB + 1) * (kB + 1)];
    // Counted from the grid's start, not from the brick's, so that bricks which share a corner agree on it to the last bit
    auto at = [&](int x, int y, int z) { return start + V3(b.x * kB + x, b.y * kB + y, b.z * kB + z) * h; };
    for (int z = 0; z <= kB; z++) for (int y = 0; y <= kB; y++) for (int x = 0; x <= kB; x++) {
        const float d = f(at(x, y, z));
        value[Brick::corner(x, y, z)] = d; b.inside[Brick::corner(x, y, z)] = d < 0;
    }
    for (int z = 0; z < kB; z++) for (int y = 0; y < kB; y++) for (int x = 0; x < kB; x++) {
        int32_t& vertex = b.vertex[Brick::cell(x, y, z)]; vertex = -1;
        V3 sum; int crossings = 0;
        for (auto& e : edge) {       // where the surface cuts the cell's edges
            const V3 p(e[0] & 1, e[0] >> 1 & 1, e[0] >> 2), q(e[1] & 1, e[1] >> 1 & 1, e[1] >> 2);
            const float a = value[Brick::corner(x + int(p.x), y + int(p.y), z + int(p.z))], c = value[Brick::corner(x + int(q.x), y + int(q.y), z + int(q.z))];
            if ((a < 0) != (c < 0)) { sum += mix(p, q, a / (a - c)); crossings++; }
        }
        if (!crossings) continue;
        const V3 cell = at(x, y, z); V3 p = cell + sum * (h / crossings);
        for (int step = 0; step < 4; step++) {      // walk down the gradient, staying near the cell
            const V3 g = gradient(f, p, h * 0.2f); const float g2 = dot(g, g); if (g2 < 1e-6f) break;
            V3 move = g * (-f(p) / g2); const float l = length(move); if (l > 0.5f * h) move = move * (0.5f * h / l);
            p = vmax(vmin(p + move, cell + V3(1.35f * h)), cell - V3(0.35f * h)); if (l < 1e-3f * h) break;
        }
        vertex = int32_t(b.P.size()); b.P.push_back(p);
        b.N.push_back(normalize(gradient(f, p, std::max(h * 0.12f, 2e-4f))));
        b.K.push_back(curvature_at(f, p, feature));
    }
}

// Step 3. A grid edge with one end inside and one outside has four cells round it: their vertices make a quad
inline Mesh join(std::vector<Brick>& bricks) {
    auto key = [](int x, int y, int z) { return uint64_t(x) | uint64_t(y) << 21 | uint64_t(z) << 42; };
    std::unordered_map<uint64_t, uint32_t> where; uint32_t total = 0;
    for (size_t i = 0; i < bricks.size(); i++) { Brick& b = bricks[i]; where[key(b.x, b.y, b.z)] = uint32_t(i); b.first = total; total += uint32_t(b.P.size()); }
    auto vertex = [&](const Brick& b, int x, int y, int z) -> int64_t {      // of a cell that may lie in the brick before
        int bx = b.x, by = b.y, bz = b.z;
        if (x < 0) { bx--; x += kB; } if (y < 0) { by--; y += kB; } if (z < 0) { bz--; z += kB; }
        if (bx < 0 || by < 0 || bz < 0) return -1;
        const auto it = where.find(key(bx, by, bz)); if (it == where.end()) return -1;
        const Brick& o = bricks[it->second]; const int32_t v = o.vertex[Brick::cell(x, y, z)];
        return v < 0 ? -1 : int64_t(o.first) + v;
    };
    std::vector<std::vector<uint32_t>> part(bricks.size());
    parallel(int(bricks.size()), [&](int i) {
        const Brick& b = bricks[i];
        for (int z = 0; z < kB; z++) for (int y = 0; y < kB; y++) for (int x = 0; x < kB; x++) for (int axis = 0; axis < 3; axis++) {
            const bool a = b.inside[Brick::corner(x, y, z)], c = b.inside[Brick::corner(x + (axis == 0), y + (axis == 1), z + (axis == 2))];
            if (a == c) continue;
            int64_t v[4];
            if (axis == 0)      { v[0] = vertex(b, x, y - 1, z - 1); v[1] = vertex(b, x, y, z - 1); v[2] = vertex(b, x, y, z); v[3] = vertex(b, x, y - 1, z); }
            else if (axis == 1) { v[0] = vertex(b, x - 1, y, z - 1); v[1] = vertex(b, x - 1, y, z); v[2] = vertex(b, x, y, z); v[3] = vertex(b, x, y, z - 1); }
            else                { v[0] = vertex(b, x - 1, y - 1, z); v[1] = vertex(b, x, y - 1, z); v[2] = vertex(b, x, y, z); v[3] = vertex(b, x - 1, y, z); }
            if (v[0] < 0 || v[1] < 0 || v[2] < 0 || v[3] < 0) continue;
            for (int k = 0; k < 4; k++) part[i].push_back(uint32_t(v[a ? k : 3 - k]));      // wound so that it faces out
        }
    });
    Mesh m; m.P.reserve(total); m.N.reserve(total); m.curvature.reserve(total);
    for (size_t i = 0; i < bricks.size(); i++) {
        const Brick& b = bricks[i];
        m.P.insert(m.P.end(), b.P.begin(), b.P.end()); m.N.insert(m.N.end(), b.N.begin(), b.N.end());
        m.curvature.insert(m.curvature.end(), b.K.begin(), b.K.end()); m.quads.insert(m.quads.end(), part[i].begin(), part[i].end());
    }
    return m;
}

// The surface f = 0 inside the box lo..hi, in cells h wide.
// lipschitz: how far f may overstate, if at all (see overstates).  feature: the size of edge that curvature looks for
template <class F> Mesh mesh(const F& f, V3 lo, V3 hi, float h, float lipschitz = 1.f, float feature = 0.05f) {
    const float side = kB * h; const V3 span = hi - lo; int n[3];
    for (int i = 0; i < 3; i++) n[i] = std::max(1, int(std::ceil(span[i] / side)));
    // Shifted by an odd part of a cell: shapes are made of round numbers, and a grid point exactly on a surface is on neither side
    const V3 start = (lo + hi) * 0.5f - V3(n[0], n[1], n[2]) * (0.5f * side) + V3(0.1373f, 0.0791f, 0.1127f) * h;
    std::vector<Brick> bricks = find_bricks(f, start, n, side, h, lipschitz);
    parallel(int(bricks.size()), [&](int i) { fill_brick(f, bricks[i], start, h, feature); });
    return join(bricks);
}

// ---- finished meshes, kept on disk --------------------------------------------------------------------------------------
template <class T> bool put(FILE* f, const std::vector<T>& v) { const uint64_t n = v.size(); return fwrite(&n, 8, 1, f) == 1 && fwrite(v.data(), sizeof(T), n, f) == n; }
template <class T> bool get(FILE* f, std::vector<T>& v) { uint64_t n = 0; if (fread(&n, 8, 1, f) != 1 || n > (1ull << 33)) return false; v.resize(n); return fread(v.data(), sizeof(T), n, f) == n; }

// Reads the mesh called `key` from `dir`, or makes it and keeps it there. The key must name everything the mesh depends on.
// An empty dir means no cache. A file is written under another name and then renamed, so half a file is never read
template <class Make> Mesh cached(const std::string& dir, const std::string& key, const Make& make) {
    if (dir.empty()) return make();
    uint64_t id = 1469598103934665603ull; for (unsigned char c : key) id = (id ^ c) * 1099511628211ull;
    char name[32]; snprintf(name, sizeof name, "/%016llx.mesh", (unsigned long long)id); const std::string path = dir + name; Mesh m;
    if (FILE* f = fopen(path.c_str(), "rb")) { const bool ok = get(f, m.P) && get(f, m.N) && get(f, m.curvature) && get(f, m.quads); fclose(f); if (ok) return m; }
    m = make(); const std::string part = path + "." + std::to_string(hash(uint32_t(std::hash<std::thread::id>()(std::this_thread::get_id())), uint32_t(size_t(&m))));
    if (FILE* f = fopen(part.c_str(), "wb")) { const bool ok = put(f, m.P) && put(f, m.N) && put(f, m.curvature) && put(f, m.quads); if (fclose(f) == 0 && ok) rename(part.c_str(), path.c_str()); else remove(part.c_str()); }
    return m;
}
}  // namespace kit
