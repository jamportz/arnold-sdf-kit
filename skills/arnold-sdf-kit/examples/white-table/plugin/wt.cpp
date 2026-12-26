// White-table tests: loads the binary meshes the Python side writes.
#include <ai.h>
#include <cstdio>
#include <cstring>
#include <cstdint>
#include <vector>
#include <string>
AI_PROCEDURAL_NODE_EXPORT_METHODS(WtMeshMtd);
namespace {
struct Data {
    std::vector<AtNode *> n;
};
void lights(const AtNode *from, AtNode *to) {
    AiNodeSetByte(
        to, AtString("visibility"),
        AiNodeGetByte(from, AtString("visibility"))); // which lights reach this shape, and which of them it shades
    const char *on[2] = {"use_light_group", "use_shadow_group"};
    const char *of[2] = {"light_group", "shadow_group"};
    for (int k = 0; k < 2; k++)
        if (AiNodeGetBool(from, AtString(on[k]))) {
            AiNodeSetBool(to, AtString(on[k]), true);
            if (AtArray *a = AiNodeGetArray(from, AtString(of[k])))
                AiNodeSetArray(to, AtString(of[k]), AiArrayCopy(a));
        }
}
} // namespace
node_parameters {
    AiParameterStr("filename", "");
    AiMetaDataSetBool(nentry, AtString(""), AtString("parallel_init"), true);
    AiParameterBool("smooth", true);
}
static bool rd(FILE *f, void *p, size_t n) { return std::fread(p, 1, n, f) == n; }
procedural_init {
    Data *D = new Data;
    *user_ptr = D;
    AtUniverse *U = AiNodeGetUniverse(node);
    const char *fn = AiNodeGetStr(node, AtString("filename")).c_str();
    FILE *f = std::fopen(fn, "rb");
    if (!f) {
        AiMsgError("wt_mesh: cannot open %s", fn);
        return false;
    }
    int32_t h[8]; // magic, verts, faces, corners per face, position keys, has normals, has uvs, extra arrays
    if (!rd(f, h, 32) || h[0] != 0x314d5457) {
        AiMsgError("wt_mesh: bad file %s", fn);
        std::fclose(f);
        return false;
    }
    const uint32_t nv = h[1], nf = h[2], c = h[3], nk = h[4];
    AtNode *m = AiNode(U, AtString("polymesh"), AtString("mesh"), node);
    AtArray *a = AiArrayAllocate(nf, 1, AI_TYPE_UINT);
    {
        uint32_t *p = (uint32_t *)AiArrayMap(a);
        for (uint32_t i = 0; i < nf; i++)
            p[i] = c;
        AiArrayUnmap(a);
    }
    AiNodeSetArray(m, AtString("nsides"), a);
    std::vector<uint32_t> ix((size_t)nf * c);
    rd(f, ix.data(), ix.size() * 4);
    AiNodeSetArray(m, AtString("vidxs"), AiArrayConvert(ix.size(), 1, AI_TYPE_UINT, ix.data()));
    std::vector<float> v((size_t)nv * 3 * nk);
    rd(f, v.data(), v.size() * 4);
    AiNodeSetArray(m, AtString("vlist"), AiArrayConvert(nv, nk, AI_TYPE_VECTOR, v.data()));
    if (h[5]) {
        rd(f, v.data(), v.size() * 4);
        AiNodeSetArray(m, AtString("nlist"), AiArrayConvert(nv, nk, AI_TYPE_VECTOR, v.data()));
        AiNodeSetArray(m, AtString("nidxs"), AiArrayConvert(ix.size(), 1, AI_TYPE_UINT, ix.data()));
    }
    if (h[6]) {
        std::vector<float> t((size_t)nv * 2);
        rd(f, t.data(), t.size() * 4);
        AiNodeSetArray(m, AtString("uvlist"), AiArrayConvert(nv, 1, AI_TYPE_VECTOR2, t.data()));
        AiNodeSetArray(m, AtString("uvidxs"), AiArrayConvert(ix.size(), 1, AI_TYPE_UINT, ix.data()));
    }
    for (int k = 0; k < h[7]; k++) {
        char nm[32];
        int32_t dim;
        rd(f, nm, 32);
        rd(f, &dim, 4);
        std::vector<float> t((size_t)nv * dim);
        rd(f, t.data(), t.size() * 4);
        const char *ty = dim == 1 ? "varying FLOAT" : dim == 2 ? "varying VECTOR2" : "varying RGB";
        AiNodeDeclare(m, AtString(nm), ty);
        AiNodeSetArray(m, AtString(nm),
                       AiArrayConvert(nv, 1,
                                      dim == 1   ? AI_TYPE_FLOAT
                                      : dim == 2 ? AI_TYPE_VECTOR2
                                                 : AI_TYPE_RGB,
                                      t.data()));
    }
    std::fclose(f);
    AiNodeSetBool(m, AtString("smoothing"), AiNodeGetBool(node, AtString("smooth")));
    AiNodeSetBool(m, AtString("opaque"), AiNodeGetBool(node, AtString("opaque")));
    AiNodeSetFlt(m, AtString("motion_start"), AiNodeGetFlt(node, AtString("motion_start")));
    AiNodeSetFlt(m, AtString("motion_end"), AiNodeGetFlt(node, AtString("motion_end")));
    if (AtArray *s = AiNodeGetArray(node, AtString("shader")))
        if (AiArrayGetNumElements(s))
            AiNodeSetArray(m, AtString("shader"), AiArrayCopy(s));
    lights(node, m);
    D->n.push_back(m);
    return true;
}
procedural_cleanup {
    delete (Data *)user_ptr;
    return true;
}
procedural_num_nodes { return (int)((Data *)user_ptr)->n.size(); }
procedural_get_node { return ((Data *)user_ptr)->n[i]; }

namespace curv {
AI_PROCEDURAL_NODE_EXPORT_METHODS(WtCurvesMtd);
node_parameters {
    AiMetaDataSetBool(nentry, AtString(""), AtString("parallel_init"), true);
    AiParameterStr("filename", "");
    AiParameterStr("basis", "catmull-rom");
    AiParameterStr("shape", "thick");
    AiParameterFlt("min_pixel_width", 0.f);
}
procedural_init {
    Data *D = new Data;
    *user_ptr = D;
    AtUniverse *U = AiNodeGetUniverse(node);
    const char *fn = AiNodeGetStr(node, AtString("filename")).c_str();
    FILE *f = std::fopen(fn, "rb");
    if (!f) {
        AiMsgError("wt_curves: cannot open %s", fn);
        return false;
    }
    int32_t h[8]; // magic, curves, points in all, position keys, -, -, -, extra arrays (one value per curve)
    if (!rd(f, h, 32) || h[0] != 0x31435457) {
        AiMsgError("wt_curves: bad file %s", fn);
        std::fclose(f);
        return false;
    }
    const uint32_t nc = h[1], np = h[2], nk = h[3];
    std::vector<uint32_t> n(nc);
    rd(f, n.data(), nc * 4);
    std::vector<float> p((size_t)np * 3 * nk), r(np);
    rd(f, p.data(), p.size() * 4);
    rd(f, r.data(), r.size() * 4);
    AtNode *c = AiNode(U, AtString("curves"), AtString("curves"), node);
    AiNodeSetStr(c, AtString("basis"), AiNodeGetStr(node, AtString("basis")));
    AiNodeSetStr(c, AtString("mode"), AiNodeGetStr(node, AtString("shape")));
    AiNodeSetArray(c, AtString("num_points"), AiArrayConvert(nc, 1, AI_TYPE_UINT, n.data()));
    AiNodeSetArray(c, AtString("points"), AiArrayConvert(np, nk, AI_TYPE_VECTOR, p.data()));
    bool cat = !std::strcmp(AiNodeGetStr(node, AtString("basis")).c_str(), "catmull-rom");
    std::vector<float> q;
    size_t o = 0; // one radius per joint, none at the two phantom ends
    for (uint32_t i = 0; i < nc; i++) {
        for (uint32_t k = cat ? 1 : 0; k < n[i] - (cat ? 1 : 0); k++)
            q.push_back(r[o + k]);
        o += n[i];
    }
    AiNodeSetArray(c, AtString("radius"), AiArrayConvert(q.size(), 1, AI_TYPE_FLOAT, q.data()));
    AiNodeSetFlt(c, AtString("min_pixel_width"), AiNodeGetFlt(node, AtString("min_pixel_width")));
    for (int k = 0; k < h[7]; k++) {
        char nm[32];
        int32_t dim;
        rd(f, nm, 32);
        rd(f, &dim, 4);
        std::vector<float> t((size_t)nc * dim);
        rd(f, t.data(), t.size() * 4);
        AiNodeDeclare(c, AtString(nm), dim == 1 ? "uniform FLOAT" : "uniform RGB");
        AiNodeSetArray(c, AtString(nm), AiArrayConvert(nc, 1, dim == 1 ? AI_TYPE_FLOAT : AI_TYPE_RGB, t.data()));
    }
    std::fclose(f);
    AiNodeSetFlt(c, AtString("motion_start"), AiNodeGetFlt(node, AtString("motion_start")));
    AiNodeSetFlt(c, AtString("motion_end"), AiNodeGetFlt(node, AtString("motion_end")));
    if (AtArray *s = AiNodeGetArray(node, AtString("shader")))
        if (AiArrayGetNumElements(s))
            AiNodeSetArray(c, AtString("shader"), AiArrayCopy(s));
    lights(node, c);
    D->n.push_back(c);
    return true;
}
procedural_cleanup {
    delete (Data *)user_ptr;
    return true;
}
procedural_num_nodes { return (int)((Data *)user_ptr)->n.size(); }
procedural_get_node { return ((Data *)user_ptr)->n[i]; }
} // namespace curv
node_loader {
    if (i > 1)
        return false;
    node->methods = i ? curv::WtCurvesMtd : WtMeshMtd;
    node->output_type = AI_TYPE_NONE;
    node->name = i ? "wt_curves" : "wt_mesh";
    node->node_type = AI_NODE_SHAPE_PROCEDURAL;
    std::strcpy(node->version, AI_VERSION);
    return true;
}
