// settled: one die, 1.6 cm across. Where each one lies comes from settle.py.
#include "../../lib/arnold_kit.h"
using namespace kit;

constexpr float kHalf = 0.8f;
// The distance to the nearest pip on the face p is nearest to, in the plane of that face
static float pips(V3 p) {
    const V3 a = vabs(p); float u, v; int n;
    if (a.x > a.y && a.x > a.z) { u = p.y; v = p.z; n = p.x > 0 ? 1 : 6; } else if (a.y > a.z) { u = p.x; v = p.z; n = p.y > 0 ? 2 : 5; } else { u = p.x; v = p.y; n = p.z > 0 ? 3 : 4; }      // opposite faces add up to seven
    const float s = 0.40f; float d = 9;
    if (n & 1) d = std::min(d, length(u, v));
    if (n > 1) d = std::min(d, std::min(length(u - s, v - s), length(u + s, v + s)));
    if (n > 3) d = std::min(d, std::min(length(u - s, v + s), length(u + s, v - s)));
    if (n == 6) d = std::min(d, std::min(length(u - s, v), length(u + s, v)));
    return d;
}
static float die(V3 p) {
    const V3 a = vabs(p); const float solid = round_inter(box(p, V3(kHalf), 0.06f), length(p) - 1.20f, 0.05f);
    const float up = std::max(a.x, std::max(a.y, a.z)) - kHalf, r = 0.36f, c = pips(p);      // each pip is a shallow bowl
    return round_sub(solid, (length(c, up - 0.30f) - r) * 0.9f, 0.02f);
}
static float pip_paint(V3 p) {      // a skin of paint in the bowls, that reaches a little into the solid
    const V3 a = vabs(p); const float up = std::max(a.x, std::max(a.y, a.z)) - kHalf, c = pips(p), bowl = length(c, up - 0.30f) - 0.36f;
    return round_inter(std::fabs(bowl) - 0.012f, up + 0.014f, 0.004f) * 0.7f;
}

AI_PROCEDURAL_NODE_EXPORT_METHODS(DiePart);
node_parameters { KIT_PARALLEL AiParameterStr("part", "die"); AiParameterFlt("cell", 0.02f); }
procedural_init {
    KIT_BEGIN
    const std::string part = str(node, "part"); const V3 b(0.9f);
    if (part == "die") add_part(kids, node, part, die, -b, b, flt(node, "cell"), 1.6f);
    else if (part == "pips") add_part(kids, node, part, pip_paint, -b, b, flt(node, "cell") * 0.6f, 2.3f);
    else AiMsgError("[die_part] no part is called '%s'", part.c_str());
    return 1;
}
KIT_METHODS

node_loader { return i == 0 && describe(node, DiePart, "die_part"); }
