// mesh_test.cpp -- needs no Arnold. Checks that the mesher leaves no holes, and that curvature and the overstatement test are right.
//   g++ -std=c++17 -O3 -march=x86-64-v3 -ffast-math tests/mesh_test.cpp -o /tmp/mesh_test -lpthread && /tmp/mesh_test
#include <map>
#include "../skills/arnold-sdf-kit/lib/mesh.h"
#include "../skills/arnold-sdf-kit/lib/sdf.h"
using namespace kit;
static int bad = 0;
static void check(const char* what, bool ok) { printf("%s  %s\n", ok ? "ok  " : "FAIL", what); bad += !ok; }

// In a closed mesh every edge is walked once each way
template <class F> size_t open_edges(const F& f, V3 lo, V3 hi, float h, float lipschitz) {
    const Mesh m = mesh(f, lo, hi, h, lipschitz); std::map<std::pair<uint32_t, uint32_t>, int> seen; size_t open = m.quads.empty();
    for (size_t i = 0; i < m.quads.size(); i += 4) for (int k = 0; k < 4; k++) seen[{m.quads[i + k], m.quads[i + (k + 1) % 4]}]++;
    for (auto& e : seen) open += !seen.count({e.first.second, e.first.first});
    return open;
}
int main() {
    auto ring = [](V3 p) { const float r = length(p.y, p.z); return round_inter(std::max(r - 3.f, 2.45f - r), std::fabs(p.x) - 0.8f, 0.09f); };      // round numbers, which land on grid points
    for (float h : {0.05f, 0.04f, 0.03f, 0.02f}) check("a ring has no holes", open_edges(ring, V3(-1, -3.2f, -3.2f), V3(1, 3.2f, 3.2f), h, 1.5f) == 0);
    check("a cube has no holes", open_edges([](V3 p) { return box(p, V3(1)); }, V3(-1.5f), V3(1.5f), 0.05f, 1) == 0);
    auto ball = [](V3 p) { return sphere(p, 2); };
    const Mesh m = mesh(ball, V3(-2.2f), V3(2.2f), 0.1f); float worst = 0, bend = 0;
    for (size_t i = 0; i < m.P.size(); i++) { worst = std::max(worst, std::fabs(length(m.P[i]) - 2)); bend += m.curvature[i] / m.P.size(); }
    check("the vertices of a ball lie on it, to a micron", worst < 1e-4f); check("its curvature is 2/r", std::fabs(bend - 1) < 0.02f);
    check("a true distance is not called overstated", overstates(ball, V3(-3), V3(3), 0.05f) == 1.f);
    const float o = overstates([&](V3 p) { return 1.5f * ball(p); }, V3(-3), V3(3), 0.05f); printf("      1.5 times too much was measured as %.2f\n", o); check("an overstated one is caught", o > 1.3f && o < 1.51f);
    auto make = [&] { return m; }; const std::string dir = std::getenv("TMPDIR") ? std::getenv("TMPDIR") : "/tmp";
    cached(dir, "mesh_test", make); const Mesh back = cached(dir, "mesh_test", [] { return Mesh(); }); check("a mesh comes back from the cache as it went in", back.quads == m.quads && back.curvature == m.curvature);
    return bad;
}
