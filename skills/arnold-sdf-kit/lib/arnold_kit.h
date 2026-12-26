// arnold_kit.h -- what every procedural here needs: make child nodes, fill their arrays, hand on the material.
#pragma once
#include <ai.h>
#include <cstdlib>
#include <cstring>
#include "mesh.h"
#include "sdf.h"
namespace kit {

struct Kids { std::vector<AtNode*> n; };       // the nodes one procedural has made

// ---- reading a procedural's own parameters ------------------------------------------------------------------------------
inline float flt(AtNode* n, const char* name) { return AiNodeGetFlt(n, AtString(name)); }
inline int num(AtNode* n, const char* name) { return AiNodeGetInt(n, AtString(name)); }
inline V3 vec(AtNode* n, const char* name) { const AtVector v = AiNodeGetVec(n, AtString(name)); return {v.x, v.y, v.z}; }
inline std::string str(AtNode* n, const char* name) { return AiNodeGetStr(n, AtString(name)).c_str(); }

// ---- making children ------------------------------------------------------------------------------------------------------
template <class T> AtArray* array(const std::vector<T>& v, uint8_t type) {
    AtArray* a = AiArrayAllocate(uint32_t(v.size()), 1, type);
    memcpy(AiArrayMap(a), v.data(), v.size() * sizeof(T)); AiArrayUnmap(a); return a;
}
template <class T> void set(AtNode* n, const char* name, const std::vector<T>& v, uint8_t type) { AiNodeSetArray(n, AtString(name), array(v, type)); }

// A child of the procedural, wearing the material that is bound to it in USD
inline AtNode* child(Kids& kids, AtNode* proc, const char* type, const std::string& name) {
    AtNode* c = AiNode(AiNodeGetUniverse(proc), AtString(type), AtString((std::string(AiNodeGetName(proc)) + "/" + name).c_str()), proc);
    if (AtArray* s = AiNodeGetArray(proc, AtString("shader"))) if (AiArrayGetNumElements(s)) AiNodeSetArray(c, AtString("shader"), AiArrayCopy(s));
    kids.n.push_back(c); return c;
}

// A mesh. Shaders can read `curvature` with a user_data_float node
inline AtNode* add_mesh(Kids& kids, AtNode* proc, const std::string& name, const Mesh& m) {
    if (m.quads.empty()) { AiMsgWarning("[kit] %s/%s is empty: is its box in the right place?", AiNodeGetName(proc), name.c_str()); return nullptr; }
    AtNode* c = child(kids, proc, "polymesh", name);
    set(c, "vlist", m.P, AI_TYPE_VECTOR); set(c, "nlist", m.N, AI_TYPE_VECTOR);
    set(c, "vidxs", m.quads, AI_TYPE_UINT); set(c, "nidxs", m.quads, AI_TYPE_UINT);
    set(c, "nsides", std::vector<uint32_t>(m.quads.size() / 4, 4), AI_TYPE_UINT); AiNodeSetBool(c, AtString("smoothing"), true);
    if (AiNodeDeclare(c, AtString("curvature"), "varying FLOAT")) set(c, "curvature", m.curvature, AI_TYPE_FLOAT);
    AiMsgInfo("[kit] %s/%s: %zu quads", AiNodeGetName(proc), name.c_str(), m.quads.size() / 4); return c;
}

// A part from its distance function. It is measured first, and the log says so if it could leave holes.
// If a parameter changes the shape, put its value in `name`: the cache goes by it
template <class F> AtNode* add_part(Kids& kids, AtNode* proc, const std::string& name, const F& f, V3 lo, V3 hi, float cell, float lipschitz = 1.f) {
    const float most = overstates(f, lo, hi, cell);
    if (most > lipschitz * 1.02f) AiMsgWarning("[kit] %s/%s says the surface is up to %.2f times as far as it is, so it may have holes. Give mesh() a lipschitz of %.2f", AiNodeGetName(proc), name.c_str(), most, most * 1.05f);
    const char* dir = getenv("KIT_CACHE");       // set it to a folder to keep finished meshes from one render to the next
    char size[160]; snprintf(size, sizeof size, " %g %g %g  %g %g %g  %g %g  " __DATE__ " " __TIME__, lo.x, lo.y, lo.z, hi.x, hi.y, hi.z, cell, lipschitz);
    const std::string key = std::string(AiNodeEntryGetName(AiNodeGetNodeEntry(proc))) + "/" + name + size;      // built again: made again
    return add_mesh(kids, proc, name, cached(dir ? dir : "", key, [&] { return mesh(f, lo, hi, cell, lipschitz); }));
}

struct Strands {                                 // curves, one after another
    std::vector<V3> P; std::vector<float> r;     // points, and a radius at each
    std::vector<uint32_t> count;                 // how many points in each strand
    std::vector<float> tint;                     // one number for a whole strand
    void begin(float t = 0) { count.push_back(0); tint.push_back(t); }
    void add(V3 p, float radius) { P.push_back(p); r.push_back(radius); count.back()++; }
    void append(const Strands& s) { P.insert(P.end(), s.P.begin(), s.P.end()); r.insert(r.end(), s.r.begin(), s.r.end()); count.insert(count.end(), s.count.begin(), s.count.end()); tint.insert(tint.end(), s.tint.begin(), s.tint.end()); }
};

// Curves. mode: "thick" for tubes, "ribbon" for hair and fibres
inline AtNode* add_strands(Kids& kids, AtNode* proc, const std::string& name, const Strands& s, const char* mode) {
    std::vector<V3> P; std::vector<uint32_t> count; size_t at = 0;
    for (uint32_t n : s.count) {                 // Catmull-Rom wants a point beyond each end, or the curve stops one short
        const V3* p = &s.P[at]; at += n;
        P.push_back(p[0] * 2 - p[1]); P.insert(P.end(), p, p + n); P.push_back(p[n - 1] * 2 - p[n - 2]); count.push_back(n + 2);
    }
    AtNode* c = child(kids, proc, "curves", name);
    AiNodeSetStr(c, AtString("basis"), AtString("catmull-rom")); AiNodeSetStr(c, AtString("mode"), AtString(mode));
    set(c, "num_points", count, AI_TYPE_UINT); set(c, "points", P, AI_TYPE_VECTOR); set(c, "radius", s.r, AI_TYPE_FLOAT);
    if (AiNodeDeclare(c, AtString("tint"), "uniform FLOAT")) set(c, "tint", s.tint, AI_TYPE_FLOAT);
    AiMsgInfo("[kit] %s/%s: %zu strands, %zu points", AiNodeGetName(proc), name.c_str(), s.count.size(), P.size()); return c;
}

inline bool describe(AtNodeLib* node, const AtNodeMethods* methods, const char* name) {      // for node_loader
    node->methods = methods; node->output_type = AI_TYPE_NONE; node->name = name; node->node_type = AI_NODE_SHAPE_PROCEDURAL; strcpy(node->version, AI_VERSION); return true;
}
}  // namespace kit

// The three methods that are the same in every procedural here. Write procedural_init yourself, and begin it with KIT_BEGIN
#define KIT_BEGIN kit::Kids& kids = *new kit::Kids; *user_ptr = &kids;
#define KIT_METHODS \
    procedural_cleanup { delete (kit::Kids*)user_ptr; return 1; } \
    procedural_num_nodes { return int(((kit::Kids*)user_ptr)->n.size()); } \
    procedural_get_node { return ((kit::Kids*)user_ptr)->n[i]; }
#define KIT_PARALLEL AiMetaDataSetBool(nentry, AtString(), AtString("parallel_init"), true);      // or Arnold opens procedurals one at a time
