# first-part

![A white pebble with a copper ring round a porthole](first-part.jpg)

The whole method in 27 lines of C++ and 20 of Python. Read this one first.

```bash
python3 make.py draft && bash ../../lib/build.sh first-part && bash ../../lib/render.sh first-part
```

## The shape

<!-- code: node.cpp body -->
```cpp
// A pebble with a porthole sunk into its front, and a shut line round its middle
static float body(V3 p) {
    const float skin = pebble(p, V3(7, 5, 6), 0.5f);
    float d = line(skin, skin, p.y + 1.6f, 0.03f, 0.10f, 0.04f);
    if (p.z > 0) d = round_sub(d, round_inter(length(p.x, p.y - 0.6f) - 2.4f, 5.0f - p.z, 0.15f), 0.25f);
    return d;
}
```

Line by line:

1. `pebble` is halfway between an ellipsoid and a box with round corners, 14 × 10 × 12 cm. It is kept as `skin`, because the seam needs to know the height above the surface before anything was cut.
2. `line` cuts a shut line where `p.y + 1.6` is zero: a groove 0.06 wide and 0.10 deep, all the way round.
3. `round_sub` takes a disc out of the front. `length(p.x, p.y - 0.6)` is the distance from the porthole's axis, so 2.4 is its radius. `0.25` rounds the lip.

The ring is a torus whose foot is inside the body. Parts overlap a little, and never just touch.

## The node

[`procedural_init`](node.cpp#L17-L24) reads two parameters from the scene and calls [`add_part`](../../lib/arnold_kit.h#L43-L52) with the function, a box that holds it, the cell size, and `1.6`: how far `pebble` may overstate. The [method](../../docs/method.md) page explains that number.

The macros around it are Arnold's. `node_parameters` declares what the scene may set, and `node_loader` tells Arnold the plug-in has one node, called `first_part`.

## The scene

```python
procedural(s, '/thing/body', 'first_part', '/looks/white', matrix((0, 5, 0)), part='body', cell=0.05)
```

Everything after the matrix is a parameter of the node. In the USD file it is an ordinary attribute, `arnold:part`, that a person can read and override.

The white is an `openpbr_surface`: a pale base, 60% subsurface so light goes a little way in, and a thin coat for the sharp highlight.

## Change it

- Another shape: add a function and a line in `procedural_init`, then a `procedural(...)` in `make.py`.
- A closer look: a smaller `cell`. Halving it makes four times the quads.

## In the Arnold docs

[Procedural API](https://help.autodesk.com/cloudhelp/ENU/Arnold-API-REF/arnold_ref/group__ai__procedurals.html) · [Node API](https://help.autodesk.com/cloudhelp/ENU/Arnold-API-REF/arnold_ref/group__ai__nodes.html) · [OpenPBR Surface](https://help.autodesk.com/cloudhelp/ENU/AR-Core/files/ac-shading/ac-surface-shaders/arnold_user_guide_ac_surface_shaders_ac_open_pbr_html.html) · [Arnold USD](https://help.autodesk.com/cloudhelp/ENU/AR-Core/files/arnold_user_guide_ac_intro_usd_html.html)
