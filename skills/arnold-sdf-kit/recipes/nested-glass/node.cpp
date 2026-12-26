// nested-glass: a tumbler, the water in it, ice, and the air caught in both. Every part is a whole, closed shape,
// and overlaps what it touches by a fraction of a millimetre. The materials' dielectric_priority says which one is really there.
#include "../../lib/arnold_kit.h"
using namespace kit;

constexpr float kHeight = 9.5f, kWall = 0.22f, kFoot = 1.1f, kLevel = 7.3f;
static float outside(float y) { return mix(3.3f, 3.75f, sat(y / kHeight)); }      // the tumbler's radius at a height

static float tumbler(V3 p) {
    const float r = length(p.x, p.z);
    const float outer = round_inter(r - outside(p.y), std::max(-p.y, p.y - kHeight), 0.28f);
    const float hollow = round_inter(r - outside(p.y) + kWall, kFoot - p.y, 0.6f);
    return round_sub(outer, hollow, 0.09f);
}
static float water(V3 p) {       // wider than the hollow by half the wall, so that it reaches into the glass on every side
    const float r = length(p.x, p.z), wide = outside(p.y) - 0.5f * kWall;
    const float top = kLevel + 0.12f * std::exp((r - wide + 0.5f * kWall) * 7);      // it climbs where it meets the glass
    return 0.85f * round_inter(round_inter(r - wide, kFoot - 0.12f - p.y, 0.5f), p.y - top, 0.02f);
}
struct Cube { V3 at, x, y, z; };
static const std::vector<Cube>& cubes() {
    static const std::vector<Cube> all = [] {
        const V3 at[4] = {{-1.35f, 6.75f, 0.55f}, {1.45f, 6.35f, -0.35f}, {0.25f, 3.95f, 1.05f}, {-0.35f, 3.60f, -1.35f}};
        std::vector<Cube> c;
        for (int i = 0; i < 4; i++) {
            Rng R(5, i); const V3 y = normalize(V3(R(-0.35f, 0.35f), 1, R(-0.35f, 0.35f))), x = normalize(cross(y, V3(R(-1, 1), 0, R(-1, 1))));
            c.push_back({at[i], x, y, cross(x, y)});
        }
        return c;
    }();
    return all;
}
static float ice(V3 p) {
    float d = 1e9f;
    for (auto& c : cubes()) {
        const V3 q = p - c.at, u(dot(q, c.x), dot(q, c.y), dot(q, c.z));
        d = std::min(d, box(u, V3(1.12f), 0.32f) + 0.035f * noise3(u * 1.7f, 3));      // melted: soft edges, faces not quite flat
    }
    return d * 0.92f;
}
// A small ball of air, as quads. (Too small and too many for the mesher.)
static void bubble(Mesh& m, V3 at, float r) {
    const int round = 16, down = 8; const uint32_t first = uint32_t(m.P.size());
    for (int j = 0; j <= down; j++) for (int i = 0; i < round; i++) {
        const float t = kPi * j / down, a = kTau * i / round; const V3 n(std::sin(t) * std::cos(a), std::cos(t), std::sin(t) * std::sin(a));
        m.P.push_back(at + n * r); m.N.push_back(n); m.curvature.push_back(2 / r);
    }
    for (int j = 0; j < down; j++) for (int i = 0; i < round; i++) {
        const uint32_t a = first + j * round + i, b = first + j * round + (i + 1) % round;
        for (uint32_t v : {a, b, b + round, a + round}) m.quads.push_back(v);
    }
}
static Mesh air() {
    Mesh m; Rng R(11);
    for (auto& c : cubes()) for (int i = 0; i < 90; i++) {       // a cloud in the middle of each cube, where it froze last
        const V3 u = V3(R.n(), R.n(), R.n()) * 0.30f, p = c.at + c.x * u.x + c.y * u.y + c.z * u.z;
        if (ice(p) < -0.12f) bubble(m, p, 0.012f + 0.045f * std::pow(R(), 3.f));
    }
    for (int i = 0; i < 160; i++) {                               // and some in the water, clinging to the glass
        const float a = R(0, kTau), y = R(kFoot + 0.4f, kLevel - 0.3f), r = 0.02f + 0.04f * R(), w = outside(y) - kWall - 0.8f * r;
        const V3 p(w * std::cos(a), y, w * std::sin(a)); if (ice(p) > 0.05f) bubble(m, p, r);
    }
    return m;
}

AI_PROCEDURAL_NODE_EXPORT_METHODS(IcedWater);
node_parameters { KIT_PARALLEL AiParameterStr("part", "glass"); AiParameterFlt("cell", 0.03f); }
procedural_init {
    KIT_BEGIN
    const std::string part = str(node, "part"); const float cell = flt(node, "cell"); const V3 lo(-4, -0.2f, -4), hi(4, 9.8f, 4);
    if (part == "glass") add_part(kids, node, part, tumbler, lo, hi, cell, 1.05f);
    else if (part == "water") add_part(kids, node, part, water, lo, hi, cell, 1.3f);
    else if (part == "ice") add_part(kids, node, part, ice, lo, hi, cell, 1.05f);
    else if (part == "air") add_mesh(kids, node, part, air());
    else AiMsgError("[iced_water] no part is called '%s'", part.c_str());
    return 1;
}
KIT_METHODS

node_loader { return i == 0 && describe(node, IcedWater, "iced_water"); }
