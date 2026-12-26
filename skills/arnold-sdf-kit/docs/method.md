# How it works

    numbers in Python  ->  a short USD file  ->  Arnold loads it  ->  the plug-in makes the geometry  ->  the picture

A scene holds decisions, not triangles. "A ring 6 cm across with a groove for nine balls" is a few lines of text. The plug-in turns it into geometry as the picture is rendered, so a scene stays small, and every change shows up in a text diff.

Links below go to the exact lines. The code shown is copied from the source by [`tests/check_docs.py`](../../../tests/check_docs.py), so it is what runs.

## 1. A shape is a distance function

The full name is a **signed distance function**, or SDF. It takes a point and says how far that point is from the surface: below zero inside, above zero outside.

![A solid with a hole, sliced: lines of equal distance run round it, inside and out](figures/field.png)

*One slice through a block with a hole. The lines are equally spaced in distance.*

The simplest is a ball. A box is nearly as short:

<!-- code: ../lib/sdf.h box -->
```cpp
// b: half the size along each axis; r: the radius of its edges
inline float box(V3 p, V3 b, float r = 0) {
    const V3 q = vabs(p) - b + V3(r);
    return length(vmax(q, 0.f)) + std::min(std::max(q.x, std::max(q.y, q.z)), 0.f) - r;
}
```

`q` is how far the point is past the box's sides. Outside, the first term measures to the nearest edge or corner. Inside, the second measures to the nearest face. Taking `r` away at the end rounds the edges.

**Joining is arithmetic.** `min(a, b)` is both solids, `max(a, -b)` is one with the other cut out. The versions here add an edge of a radius you choose:

<!-- code: ../lib/sdf.h round_union -->
```cpp
inline float round_union(float a, float b, float r) {            // a weld: a fillet where the two meet
    const float x = std::max(r - a, 0.f), y = std::max(r - b, 0.f);
    return std::max(r, std::min(a, b)) - length(x, y);
}
```

Where only one surface is within `r`, this is an ordinary `min`. Where both are, the point lies in the corner between them, and the last line measures to a circle that fills it. That is a fillet.

This way of modelling suits a language model. A screw or a seam is one line, a fillet is a number, and nothing has to be picked by eye. [shaping](../recipes/shaping/README.md) shows each operation.

**Why mesh it at all?** Arnold can trace a distance function directly, with its `implicit` shape. Meshing first gives ordinary geometry: it takes subsurface scattering, user data on its vertices and instancing, and it renders at full speed however slow the function is.

## 2. The mesher turns it into quads

![Three panels: boxes that get smaller near the outline, one dot in each cell the outline crosses, and the dots joined up](figures/mesher.png)

*The same three steps, drawn in two dimensions.*

[`mesh`](../lib/mesh.h#L151-L161) does it in three steps.

**Step 1: [`find_bricks`](../lib/mesh.h#L58-L82).** Halve the box again and again, and keep only the boxes the surface may pass through. The test is one line: the distance at the middle of a box, against the distance from there to its corner. For the pebble in [first-part](../recipes/first-part/README.md) that leaves a quarter of the space to look at with cells of 0.05 cm, and an eighth at 0.025.

**Step 2: [`fill_brick`](../lib/mesh.h#L84-L113).** Every small cell with corners both inside and outside gets one vertex. It starts at the average of the places where the surface cuts the cell's edges, then walks down the gradient until it is on the surface.

Its normal is the gradient of the function, not of the mesh, so shading stays smooth where the mesh is coarse.

**Step 3: [`join`](../lib/mesh.h#L115-L149).** Wherever a grid edge has one end inside and the other outside, the four cells round it are neighbours on the surface. Their vertices make a quad.

`cell`, the size of a quad in centimetres, is an ordinary attribute in the scene. 0.03 to 0.05 suits something the size of a hand, seen whole.

## 3. The rule that matters most

**A distance must never be overstated.**

![Left: the circle of the true distance touches the surface, and the box is kept. Right: the circle is too large, and the box is dropped](figures/overstated.png)

If a function claims the surface is further away than it is, step 1 throws away a box that had surface in it, and the mesh has a hole. Understating is safe, and only costs time.

Scaling space, `pebble`, and wrapping shapes round curves can all overstate. The toolkit looks for proof before it meshes:

<!-- code: ../lib/mesh.h overstates -->
```cpp
// How far f overstates the way to the surface: 1 if no fault was found. It looks for proof: a point that says the surface
// is d away, and another point nearer than d on the other side of the surface. mesh() wants a lipschitz no less than this.
// An error smaller than a cell, h, does no harm, so it is let off
template <class F> float overstates(const F& f, V3 lo, V3 hi, float h, int samples = 200000) {
    std::vector<float> most(64, 1.f);
    parallel(64, [&](int c) {
        Rng R(17, c);
        for (int i = 0; i < samples / 64; i++) {
            const V3 p(R(lo.x, hi.x), R(lo.y, hi.y), R(lo.z, hi.z)); const float d = f(p), near_ = std::fabs(d) * R(0.2f, 1);
            if ((f(p + R.dir() * near_) < 0) != (d < 0)) most[c] = std::max(most[c], std::fabs(d) / (near_ + h));
        }
    });
    return *std::max_element(most.begin(), most.end());
}
```

If it finds any, the log says `may have holes` and gives a number. Pass that to `mesh()` as `lipschitz`, or multiply the function by one over it. It samples at random, so it can miss a fault. It never invents one.

## 4. Curvature comes free

![A block with a round post: edges are red, the hollow round the post is blue, flat faces are plain](figures/curvature.png)

<!-- code: ../lib/mesh.h curvature_at -->
```cpp
// How sharply the surface bends at p, judged over a distance e: 2/r on a ball of radius r, 0 on a flat face
template <class F> float curvature_at(const F& f, V3 p, float e) {
    float sum = -6 * f(p);
    for (int i = 0; i < 3; i++) { V3 d; d[i] = e; sum += f(p + d) + f(p - d); }
    return sum / (e * e);
}
```

Six more samples round a vertex say how sharply the surface bends there. It is stored on the mesh as `curvature`, and a material can read it. See [worn-paint](../recipes/worn-paint/README.md).

## 5. The procedural hands it to Arnold

An Arnold procedural is a node that makes other nodes ([Procedural API](https://help.autodesk.com/cloudhelp/ENU/Arnold-API-REF/arnold_ref/group__ai__procedurals.html)). [first-part](../recipes/first-part/README.md) goes through one line by line. [`add_part`](../lib/arnold_kit.h#L43-L52) measures, meshes and wraps the result:

<!-- code: ../lib/arnold_kit.h add_mesh -->
```cpp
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
```

- [`child`](../lib/arnold_kit.h#L25-L30) makes the node and copies the material that USD bound to the procedural. Without that, the child has none.
- `AiNodeDeclare` adds `curvature` as user data, one number a vertex.

## 6. Meshes can be kept

Set `KIT_CACHE` to a folder and [`cached`](../lib/mesh.h#L167-L177) keeps finished meshes there, under a hash of the part's name, its box, its cell size and the time the plug-in was built. The next render reads them instead of making them. If a parameter changes a shape, put its value in the part's name, as `duck_part` does in [crowd](../recipes/crowd/README.md).

## What isn't a distance function

Wool, hair and wires are Arnold `curves` with a radius at every point, made by [`add_strands`](../lib/arnold_kit.h#L63-L75). Each strand can carry a number, `tint`, so one material serves a million slightly different fibres. See [knitting](../recipes/knitting/README.md).

The bubbles in [nested-glass](../recipes/nested-glass/README.md) are written as quads, because hundreds of tiny balls would each need a mesh of their own. Floors and walls are plain USD boxes.
