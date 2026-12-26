// first-part: one procedural, `first_part`, that makes a part by name from its distance function.
#include "../../lib/arnold_kit.h"
using namespace kit;

// A pebble with a porthole sunk into its front, and a shut line round its middle
static float body(V3 p) {
    const float skin = pebble(p, V3(7, 5, 6), 0.5f);
    float d = line(skin, skin, p.y + 1.6f, 0.03f, 0.10f, 0.04f);
    if (p.z > 0) d = round_sub(d, round_inter(length(p.x, p.y - 0.6f) - 2.4f, 5.0f - p.z, 0.15f), 0.25f);
    return d;
}
// The ring round the porthole. Its foot is inside the body: parts overlap a little, never just touch
static float ring(V3 p) { return torus_z(p - V3(0, 0.6f, 5.15f), 2.2f, 0.24f); }

AI_PROCEDURAL_NODE_EXPORT_METHODS(FirstPart);
node_parameters { KIT_PARALLEL AiParameterStr("part", ""); AiParameterFlt("cell", 0.05f); }
procedural_init {
    KIT_BEGIN
    const std::string part = str(node, "part"); const float cell = flt(node, "cell");
    if (part == "body") add_part(kids, node, part, body, V3(-8, -6, -7), V3(8, 6, 7), cell, 1.6f);
    else if (part == "ring") add_part(kids, node, part, ring, V3(-3, -3, 4), V3(3, 4, 6), cell);
    else AiMsgError("[first_part] no part is called '%s'", part.c_str());
    return 1;
}
KIT_METHODS

node_loader { return i == 0 && describe(node, FirstPart, "first_part"); }
