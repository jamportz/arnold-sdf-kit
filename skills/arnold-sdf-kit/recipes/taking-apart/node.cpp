// taking-apart: a ball bearing, 6 cm across, whose axis is x. The scene pulls it apart along that axis.
#include "../../lib/arnold_kit.h"
using namespace kit;

constexpr int kBalls = 9; constexpr float kPitch = 2.05f, kBall = 0.62f, kWide = 0.92f;      // the balls: how many, their circle, their radius; half the bearing's width

static float across(V3 p) { return length(p.y, p.z); }      // how far from the axis
static float groove(V3 p) { return length(across(p) - kPitch, p.x) - kBall * 1.03f; }
static float ring(V3 p, float in, float out) { const float r = across(p); return round_inter(std::max(r - out, in - r), std::fabs(p.x) - kWide, 0.09f); }

static float outer(V3 p) { float d = round_sub(ring(p, 2.45f, 3.0f), groove(p), 0.03f); return round_sub(d, box(V3(std::fabs(p.x) - 0.76f, across(p) - 2.45f, 0), V3(0.05f, 0.09f, 1), 0.01f), 0.01f); }
static float inner(V3 p) { return round_sub(ring(p, 1.15f, 1.65f), groove(p), 0.03f); }
static float ball(V3 p) { return sphere(p, kBall); }
static float cage(V3 p) {        // a ribbon of brass, with a pocket for each ball
    const Around a = around(p.z, p.y, kPitch, kBalls);
    const float r = across(p) - kPitch, cup = sphere(V3(a.x, a.y, p.x), kBall + 0.03f);
    float d = round_inter(std::fabs(r) - 0.10f, std::fabs(p.x) - 0.24f, 0.03f);                       // the ribbon between them
    d = round_union(d, round_inter(std::fabs(cup - 0.025f) - 0.03f, std::fabs(r) - 0.28f, 0.02f), 0.05f);      // the pockets, thin enough to clear the shields
    d = round_sub(d, cup, 0.02f);
    const Around m = around(p.z, p.y, kPitch, kBalls, kPi / kBalls);
    return round_union(d, pebble(V3(m.x, m.y, std::fabs(p.x) - 0.24f), V3(0.13f, 0.13f, 0.09f), 0.f), 0.02f) * 0.8f;      // a rivet between each two
}
static float shield(V3 p) {      // a pressed steel cover, dished outwards to clear the balls
    const float r = across(p), x = p.x - 0.10f * smooth(1.85f, 2.0f, r) * smooth(2.40f, 2.25f, r);
    return round_inter(std::fabs(x) - 0.035f, std::max(r - 2.50f, 1.72f - r), 0.02f) * 0.75f;
}

AI_PROCEDURAL_NODE_EXPORT_METHODS(BearingPart);
node_parameters { KIT_PARALLEL AiParameterStr("part", "outer"); AiParameterFlt("cell", 0.02f); }
procedural_init {
    KIT_BEGIN
    static const struct { const char* name; float (*f)(V3); float half, r; } parts[] = {{"outer", outer, 1.1f, 3.2f}, {"inner", inner, 1.1f, 1.9f}, {"ball", ball, 0.8f, 0.8f}, {"cage", cage, 0.9f, 2.6f}, {"shield", shield, 0.5f, 2.7f}};
    const std::string want = str(node, "part");
    for (auto& t : parts) if (want == t.name) { add_part(kids, node, want, t.f, V3(-t.half, -t.r, -t.r), V3(t.half, t.r, t.r), flt(node, "cell"), 1.5f); return 1; }
    AiMsgError("[bearing_part] no part is called '%s'", want.c_str()); return 1;
}
KIT_METHODS

node_loader { return i == 0 && describe(node, BearingPart, "bearing_part"); }
