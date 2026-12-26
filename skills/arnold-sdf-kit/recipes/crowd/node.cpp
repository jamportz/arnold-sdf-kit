// crowd: a few ducks are really made, and `many` puts more of them everywhere as instances, which cost almost nothing.
#include "../../lib/arnold_kit.h"
using namespace kit;

// tip: how far this one's tail is up. bill: how long its bill is. So the ones that are really made are not quite alike
static float duck(V3 p, float tip) {
    float d = pebble(p - V3(0, 1.75f, -0.2f), V3(2.05f, 1.75f, 2.75f), 0.12f);
    const V3 t = p - V3(0, 2.55f + tip, -2.55f); d = smin(d, pebble(t, V3(0.95f, 0.42f, 1.0f), 0.f), 1.3f);
    d = smin(d, sphere(p - V3(0, 4.15f, 1.15f), 1.52f), 0.9f);
    const V3 w(std::fabs(p.x) - 1.85f, p.y - 2.05f, p.z + 0.35f); d = smin(d, pebble(w, V3(0.42f, 0.85f, 1.5f), 0.f), 0.35f);
    return std::max(d, 0.08f - p.y) * 0.85f;
}
static float bill(V3 p, float l) {
    const V3 q = p - V3(0, 3.85f, 2.55f);
    return round_sub(pebble(q, V3(0.72f, 0.30f, 0.62f + l), 0.f), std::fabs(q.y - 0.02f - 0.05f * q.x * q.x) - 0.015f, 0.03f) * 0.8f;
}
static float eyes(V3 p) { return sphere(V3(std::fabs(p.x) - 0.66f, p.y - 4.55f, p.z - 2.33f), 0.24f); }

AI_PROCEDURAL_NODE_EXPORT_METHODS(DuckPart);
node_parameters { KIT_PARALLEL AiParameterStr("part", "body"); AiParameterFlt("tip", 0); AiParameterFlt("bill", 0.35f); AiParameterFlt("cell", 0.06f); }
procedural_init {
    KIT_BEGIN
    const std::string part = str(node, "part"); const float cell = flt(node, "cell"), tip = flt(node, "tip"), l = flt(node, "bill"); const V3 lo(-3, -0.2f, -4.5f), hi(3, 6, 4);
    if (part == "body") add_part(kids, node, part + std::to_string(tip), [=](V3 p) { return duck(p, tip); }, lo, hi, cell, 1.5f);
    else if (part == "bill") add_part(kids, node, part + std::to_string(l), [=](V3 p) { return bill(p, l); }, V3(-1, 3, 1.5f), V3(1, 4.6f, 4), cell * 0.6f, 1.5f);
    else if (part == "eyes") add_part(kids, node, part, eyes, V3(-1.2f, 4, 1.8f), V3(1.2f, 5, 2.8f), cell * 0.5f);
    else AiMsgError("[duck_part] no part is called '%s'", part.c_str());
    return 1;
}
KIT_METHODS

// many: `of` are the paths of the ones that are really there, each standing at the origin of its own group; `parts` the names of their parts.
// Then for each new one: which it is like, where it stands, and how far it is turned, in degrees
namespace many {
AI_PROCEDURAL_NODE_EXPORT_METHODS(Many);
node_parameters {
    AiMetaDataSetBool(nentry, AtString(), AtString("parallel_init"), false);      // it looks for nodes that others make, so it goes by itself
    AiParameterArray("of", AiArray(0, 1, AI_TYPE_STRING)); AiParameterArray("parts", AiArray(0, 1, AI_TYPE_STRING));
    AiParameterArray("like", AiArray(0, 1, AI_TYPE_INT)); AiParameterArray("at", AiArray(0, 1, AI_TYPE_VECTOR)); AiParameterArray("turned", AiArray(0, 1, AI_TYPE_FLOAT));
}
procedural_init {
    KIT_BEGIN
    AtUniverse* U = AiNodeGetUniverse(node);
    AtArray *of = AiNodeGetArray(node, AtString("of")), *parts = AiNodeGetArray(node, AtString("parts")), *like = AiNodeGetArray(node, AtString("like")), *at = AiNodeGetArray(node, AtString("at")), *turned = AiNodeGetArray(node, AtString("turned"));
    const uint32_t ways = AiArrayGetNumElements(of), each = AiArrayGetNumElements(parts); std::vector<AtNode*> source; size_t missing = 0;
    for (uint32_t i = 0; i < ways; i++) for (uint32_t k = 0; k < each; k++) {
        const std::string path = std::string(AiArrayGetStr(of, i).c_str()) + "/" + AiArrayGetStr(parts, k).c_str();
        source.push_back(AiNodeLookUpByName(U, AtString(path.c_str()))); missing += !source.back();
    }
    for (uint32_t n = 0; n < AiArrayGetNumElements(at); n++) {
        const AtVector o = AiArrayGetVec(at, n); const float a = AiArrayGetFlt(turned, n) * kPi / 180, c = std::cos(a), s = std::sin(a);
        AtMatrix M = AiM4Identity(); M[0][0] = c; M[0][2] = -s; M[2][0] = s; M[2][2] = c; M[3][0] = o.x; M[3][1] = o.y; M[3][2] = o.z;      // rows are the axes; the last row is the place
        for (uint32_t k = 0; k < each; k++) if (AtNode* from = source[AiArrayGetInt(like, n) * each + k]) {
            AtNode* g = AiNode(U, AtString("ginstance"), AtString((std::string(AiNodeGetName(node)) + "/" + std::to_string(n) + "_" + std::to_string(k)).c_str()), node);
            AiNodeSetPtr(g, AtString("node"), from); AiNodeSetBool(g, AtString("inherit_xform"), false); AiNodeSetMatrix(g, AtString("matrix"), M); kids.n.push_back(g);
        }
    }
    if (missing) AiMsgWarning("[many] %s: %zu parts were not found", AiNodeGetName(node), missing);
    AiMsgInfo("[many] %s: %zu instances", AiNodeGetName(node), kids.n.size()); return 1;
}
KIT_METHODS
}  // namespace many

node_loader { return i == 0 ? describe(node, DuckPart, "duck_part") : i == 1 ? describe(node, many::Many, "many") : false; }
