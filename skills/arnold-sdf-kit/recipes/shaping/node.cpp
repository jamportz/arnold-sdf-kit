// shaping: six tiles, each worked by one operation from sdf.h. A tile is 8 cm across and its face is at z = 0.
#include "../../lib/arnold_kit.h"
using namespace kit;

static float slab(V3 p) { return box(p + V3(0, 0, 0.6f), V3(4, 4, 0.6f), 0.18f); }

static float weld(V3 p) {        // round_union: a post grows out of the face with a fillet of 0.9
    const float post = cylinder_z(p - V3(0, 0, 1.0f), 1.3f, 1.6f, 0.15f);
    return round_union(slab(p), post, 0.9f);
}
static float cut(V3 p) {         // round_sub: a ball taken out, with an edge of 0.25
    return round_sub(slab(p), sphere(p - V3(0, 0, 2.4f), 3.4f), 0.25f);
}
static float blend(V3 p) {       // smin: three balls run together like dough, and into the face
    float d = smin(sphere(p - V3(-1.3f, -0.8f, 0.5f), 1.25f), sphere(p - V3(1.2f, -0.9f, 0.4f), 1.1f), 1.4f);
    d = smin(d, sphere(p - V3(0.1f, 1.3f, 0.4f), 1.2f), 1.4f);
    return smin(slab(p), d, 0.9f);
}
static float pocket(V3 p) {      // sink: a cross pressed 0.55 deep, with its own lip and floor
    const V2 q{std::fabs(p.x), std::fabs(p.y)};
    const float across = std::min(box(V3(q.x, q.y, 0), V3(2.5f, 0.75f, 1), 0.3f), box(V3(q.x, q.y, 0), V3(0.75f, 2.5f, 1), 0.3f));
    return sink(slab(p), p.z, across, 0.55f, 0.12f, 0.15f);
}
static float seam(V3 p) {        // line: a hatch. The panel is only a groove, 0.06 to each side
    const float hatch = box(V3(p.x, p.y, 0), V3(2.4f, 2.4f, 1), 0.7f);
    float d = line(slab(p), p.z, hatch, 0.06f, 0.25f, 0.06f);
    const V2 c{std::fabs(p.x) - 1.75f, std::fabs(p.y) - 1.75f};      // a screw in each corner, by mirroring
    d = sink(d, p.z, length(c) - 0.36f, 0.12f, 0.03f, 0.03f);
    return sink(d, p.z + 0.12f, box(V3(c.x + c.y, c.x - c.y, 0) * 0.7071f, V3(0.24f, 0.05f, 1), 0.02f), 0.12f, 0.01f, 0.01f);
}
static float ringed(V3 p) {      // around: one hole, repeated twelve times round a dial
    const Around a = around(p.x, p.y, 2.3f, 12);
    const float dial = cylinder_z(p - V3(0, 0, 0.1f), 3.1f, 0.5f, 0.12f);
    float d = round_union(slab(p), dial, 0.15f);
    d = sink(d, p.z - 0.6f, length(a.x, a.y) - (a.i % 3 == 0 ? 0.42f : 0.26f), 0.4f, 0.06f, 0.08f);
    return round_union(d, sphere(p - V3(0, 0, 0.5f), 0.9f), 0.12f);
}

AI_PROCEDURAL_NODE_EXPORT_METHODS(ShapingTile);
node_parameters { KIT_PARALLEL AiParameterStr("tile", "weld"); AiParameterFlt("cell", 0.03f); }
procedural_init {
    KIT_BEGIN
    static const struct { const char* name; float (*f)(V3); } tiles[] = {{"weld", weld}, {"cut", cut}, {"blend", blend}, {"pocket", pocket}, {"seam", seam}, {"ringed", ringed}};
    const std::string want = str(node, "tile");
    for (auto& t : tiles) if (want == t.name) { add_part(kids, node, want, t.f, V3(-4.3f, -4.3f, -1.5f), V3(4.3f, 4.3f, 3), flt(node, "cell"), 1.45f); return 1; }
    AiMsgError("[shaping_tile] no tile is called '%s'", want.c_str()); return 1;
}
KIT_METHODS

node_loader { return i == 0 && describe(node, ShapingTile, "shaping_tile"); }
