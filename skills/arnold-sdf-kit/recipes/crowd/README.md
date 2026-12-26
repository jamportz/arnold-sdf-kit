# crowd

![Three thousand rubber ducks on a floor](crowd.jpg)

Four ducks are really made. The other 3,000 are instances of them.

```bash
python3 make.py draft && bash ../../lib/build.sh crowd && bash ../../lib/render.sh crowd
```

## Instances

![One gold duck, and an arrow to twelve copies](../../docs/figures/instances.png)

An instance is a pointer to a shape and a matrix. 3,000 cost almost nothing.

The node [`many`](node.cpp#L32-L62) takes the paths of the ducks that exist and, for each new one, which it is like, where it stands and how far it is turned. For every part of every duck it makes one node:

```cpp
AtNode* g = AiNode(U, AtString("ginstance"), name, node);
AiNodeSetPtr(g, AtString("node"), from);
AiNodeSetBool(g, AtString("inherit_xform"), false);
AiNodeSetMatrix(g, AtString("matrix"), M);
```

`inherit_xform` is off so that the matrix alone says where it goes. Arnold multiplies row vectors: the axes are the rows, and the last row is the position.

Why not a USD PointInstancer? One made of these procedurals crashed Arnold 7.5.4.3.

## Hide the repeats

- **Four kinds,** with other tails and bills, so that neighbours differ.
- **Small errors** in place and angle.
- **Colour by place.** Instances share a shape and a material, so the shader looks at where it stands:

<!-- code: make.py by_place -->
```c
shader by_place(output color out = 0) {
    float j = floor(P[2] / {STEP} + 0.5), i = floor(P[0] / {STEP} - 0.5 * mod(j, 2) + 0.5), h = cellnoise(i + 0.5, j + 0.5);
    color dye = h < 0.70 ? color(0.86, 0.50, 0.025) : h < 0.80 ? color(0.72, 0.09, 0.05) : h < 0.90 ? color(0.06, 0.28, 0.42) : color(0.78, 0.74, 0.68);
    out = dye * (0.90 + 0.2 * cellnoise(i + 9.5, j + 3.5));
}
```

It works out which square of the floor the point is in, and `cellnoise` turns that into a number. Every point of one duck gives the same one. The ducks must stay inside their squares for this to hold.

Then break the pattern once. One duck is looking at you.

## Change it

`COUNT` and `STEP` in `make.py`. Instances barely add memory, but each is still a node to make as the scene loads.

## In the Arnold docs

[Node API](https://help.autodesk.com/cloudhelp/ENU/Arnold-API-REF/arnold_ref/group__ai__nodes.html) · [OSL language](https://open-shading-language.readthedocs.io/)
