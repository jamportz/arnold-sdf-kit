// worn-paint: a cast bracket. The mesher stores how sharply the surface bends at every vertex, and the material wears by it.
#include "../../lib/arnold_kit.h"
using namespace kit;

static float bracket(V3 p) {
    const V3 q(std::fabs(p.x), p.y, p.z);                                              // both sides alike
    float d = box(p - V3(0, 0.7f, 0), V3(6.0f, 0.7f, 3.2f), 0.10f);                    // foot
    const float cheek = round_inter(length(p.y - 6.2f, p.z) - 2.7f, q.x - 1.5f, 0.10f);
    const float web = box(p - V3(0, 3.6f, 0), V3(1.1f, 3.0f, 2.1f), 0.10f);
    d = round_union(d, round_union(cheek, web, 0.35f), 0.55f);
    const float rib = std::max(box(V3(p.x, p.y - 2.6f, p.z), V3(4.6f, 2.6f, 0.42f), 0.08f), (q.x * 0.80f + (p.y - 1.2f) * 0.60f - 3.4f));
    d = round_union(d, rib, 0.30f);
    d = round_sub(d, round_inter(length(p.y - 6.2f, p.z) - 1.65f, -9.f, 0.01f), 0.14f);  // the bore
    d = round_sub(d, cylinder_y(V3(q.x - 4.5f, p.y - 1.75f, std::fabs(p.z) - 2.0f), 0.78f, 0.55f, 0.05f), 0.05f);      // spot faces for the bolts
    d = round_sub(d, length(q.x - 4.5f, std::fabs(p.z) - 2.0f) - 0.42f, 0.05f);          // and their holes
    return d;
}
// A bolt, with a washer: at the origin, its head up
static float bolt(V3 p) {
    const Around a = around(p.x, p.z, 0, 6);
    float head = round_inter(a.x - 0.56f, std::fabs(p.y - 0.30f) - 0.24f, 0.04f);
    head = round_inter(head, length(V3(p.x, p.y + 0.35f, p.z)) - 1.03f, 0.03f);
    return std::min(head, cylinder_y(p - V3(0, 0.03f, 0), 0.72f, 0.05f, 0.02f));
}
static float bush(V3 p) { return round_sub(cylinder_z(V3(p.z, p.y - 6.2f, p.x), 1.68f, 1.62f, 0.05f), length(p.y - 6.2f, p.z) - 1.25f, 0.06f); }      // a bronze sleeve in the bore

AI_PROCEDURAL_NODE_EXPORT_METHODS(BracketPart);
node_parameters { KIT_PARALLEL AiParameterStr("part", "bracket"); AiParameterFlt("cell", 0.03f); }
procedural_init {
    KIT_BEGIN
    const std::string part = str(node, "part"); const float cell = flt(node, "cell");
    if (part == "bracket") add_part(kids, node, part, bracket, V3(-6.5f, -0.3f, -3.6f), V3(6.5f, 9.4f, 3.6f), cell, 1.45f);
    else if (part == "bolt") add_part(kids, node, part, bolt, V3(-0.9f, -0.2f, -0.9f), V3(0.9f, 0.9f, 0.9f), cell * 0.6f, 1.45f);
    else if (part == "bush") add_part(kids, node, part, bush, V3(-2, 4.2f, -2), V3(2, 8.2f, 2), cell, 1.45f);
    else AiMsgError("[bracket_part] no part is called '%s'", part.c_str());
    return 1;
}
KIT_METHODS

node_loader { return i == 0 && describe(node, BracketPart, "bracket_part"); }
