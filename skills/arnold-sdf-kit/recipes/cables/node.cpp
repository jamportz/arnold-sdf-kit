// cables: a hose from one named port to another, and the parts it plugs into.
#include "../../lib/arnold_kit.h"
using namespace kit;

// The middle of a hose. It leaves each port straight along the port's axis, and hangs by `slack` between them
static std::vector<V3> route(V3 a, V3 out_a, V3 b, V3 out_b, float straight, float slack, int n) {
    const V3 a1 = a + out_a * straight, b1 = b + out_b * straight; const float reach = 0.45f * length(b1 - a1) + slack;
    const V3 a2 = a1 + out_a * reach, b2 = b1 + out_b * reach; std::vector<V3> p{a - out_a * 0.3f, a};      // it begins inside the port
    for (int i = 0; i <= n; i++) {
        const float t = float(i) / n, s = 1 - t;
        p.push_back(a1 * (s * s * s) + a2 * (3 * s * s * t) + b2 * (3 * s * t * t) + b1 * (t * t * t) - V3(0, slack * 4 * s * t * s * t * 4, 0));
    }
    p.push_back(b); p.push_back(b - out_b * 0.3f); return p;
}

// A box with a lid, screw holes and rubber feet: 9 x 5 x 5 cm, its ports on the front
static float housing(V3 p) {
    const float skin = box(p, V3(4.5f, 2.5f, 2.5f), 0.22f);
    float d = line(skin, skin, p.y - 1.55f, 0.025f, 0.12f, 0.03f);
    const float z = p.z - 2.5f;
    for (int i = -1; i <= 1; i++) d = sink(d, z, length(p.x - 2.7f * i, p.y + 0.3f) - 0.92f, 0.14f, 0.04f, 0.04f);
    if (p.y > 0) d = sink(d, p.y - 2.5f, length(std::fabs(p.x) - 3.8f, std::fabs(p.z) - 1.8f) - 0.36f, 0.16f, 0.03f, 0.03f);
    return d;
}
// What a hose plugs into. It points along y from the face at 0; a nut, then a collar the hose goes into
static float port(V3 p) {
    const Around a = around(p.x, p.z, 0, 6);
    const float nut = round_inter(a.x - 0.70f, std::fabs(p.y - 0.25f) - 0.40f, 0.05f);
    float collar = cylinder_y(p - V3(0, 0.95f, 0), 0.52f - 0.02f * (std::fmod(std::fabs(p.y) * 5, 1.f) > 0.5f), 0.55f, 0.05f);
    return round_sub(std::min(nut, collar), std::max(length(p.x, p.z) - 0.36f, 1.2f - p.y), 0.04f);
}
// A socket screw, its head up
static float screw(V3 p) {
    const Around a = around(p.x, p.z, 0, 6);
    return round_sub(cylinder_y(p, 0.30f, 0.16f, 0.04f), std::max(a.x - 0.15f, 0.02f - p.y), 0.015f);
}

AI_PROCEDURAL_NODE_EXPORT_METHODS(CablePart);
node_parameters { KIT_PARALLEL AiParameterStr("part", "housing"); AiParameterFlt("cell", 0.03f); }
procedural_init {
    KIT_BEGIN
    const std::string part = str(node, "part"); const float cell = flt(node, "cell");
    if (part == "housing") add_part(kids, node, part, housing, V3(-5, -3, -3), V3(5, 3, 3), cell, 1.45f);
    else if (part == "port") add_part(kids, node, part, port, V3(-1, -0.4f, -1), V3(1, 1.7f, 1), cell * 0.6f, 1.6f);
    else if (part == "screw") add_part(kids, node, part, screw, V3(-0.4f, -0.3f, -0.4f), V3(0.4f, 0.3f, 0.4f), cell * 0.4f, 1.45f);
    else AiMsgError("[cable_part] no part is called '%s'", part.c_str());
    return 1;
}
KIT_METHODS

namespace hose {      // a second node in the same file wants a namespace of its own
AI_PROCEDURAL_NODE_EXPORT_METHODS(Hose);
node_parameters {
    KIT_PARALLEL AiParameterVec("from", 0, 0, 0); AiParameterVec("from_dir", 0, 0, 1); AiParameterVec("to", 10, 0, 0); AiParameterVec("to_dir", 0, 0, 1);
    AiParameterFlt("radius", 0.33f); AiParameterFlt("slack", 1.0f); AiParameterInt("braid", 0);
}
procedural_init {
    KIT_BEGIN
    const std::vector<V3> C = route(vec(node, "from"), normalize(vec(node, "from_dir")), vec(node, "to"), normalize(vec(node, "to_dir")), 1.2f, flt(node, "slack"), 160);
    const float r = flt(node, "radius"); const int braid = num(node, "braid"), n = int(C.size()); Strands s;
    s.begin(); for (V3 p : C) s.add(p, braid ? 0.93f * r : r);
    if (braid) {      // wires wound over it, half of them each way, that ride over and under one another
        std::vector<V3> T(n), U(n); std::vector<float> S(n, 0.f);
        for (int q = 0; q < n; q++) T[q] = normalize(C[std::min(q + 1, n - 1)] - C[std::max(q - 1, 0)]);
        U[0] = any_perp(T[0]); for (int q = 1; q < n; q++) { U[q] = normalize(U[q - 1] - T[q] * dot(U[q - 1], T[q])); S[q] = S[q - 1] + length(C[q] - C[q - 1]); }
        const int fine = 8; for (int w = 0; w < 2 * braid; w++) {
            const float way = w & 1 ? -1.f : 1.f; s.begin(1);
            for (int k = 0; k < (n - 1) * fine; k++) {
                const int q = k / fine; const float t = float(k % fine) / fine, a = way * kTau * mix(S[q], S[q + 1], t) / (r * 9) + kTau * (w / 2) / braid;
                const float over = way * std::cos(a * braid * 0.5f); const V3 c = mix(C[q], C[q + 1], t), u = normalize(mix(U[q], U[q + 1], t)), v = cross(mix(T[q], T[q + 1], t), u);
                s.add(c + (u * std::cos(a) + v * std::sin(a)) * (r + 0.012f * over), 0.028f);
            }
        }
    }
    add_strands(kids, node, "hose", s, "thick"); return 1;
}
KIT_METHODS
}  // namespace hose

node_loader { return i == 0 ? describe(node, CablePart, "cable_part") : i == 1 ? describe(node, hose::Hose, "hose") : false; }
